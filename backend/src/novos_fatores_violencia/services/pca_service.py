"""
Serviço da PCA temática: monta a matriz de um ano a partir da tabela fato, despacha o
ajuste ou a projeção ao pool de processos e lê os ajustes gravados.

A gravação de ajustes é feita só pela linha de comando (`etl/gerar_fatores.py`); a API
apenas lê. Substitui o antigo `modelagem_service.py`.
"""

import asyncio
from dataclasses import dataclass
from typing import Any

import numpy as np
import numpy.typing as npt
import polars as pl

from novos_fatores_violencia.core.erros_http import NaoEncontrado
from novos_fatores_violencia.core.process_pool import executar_no_pool
from novos_fatores_violencia.core.repository import FetchFromDB
from novos_fatores_violencia.machine_learning.temas_pca import (
    ESPECIFICACAO_TCC,
    INDICADOR_Y,
    TEMAS_PCA,
    cod_fator,
    obter_especificacao,
)
from novos_fatores_violencia.workers.pca_workers import (
    worker_ajustar_pca,
    worker_diagnostico_pca,
    worker_projetar_pca,
)

INDICADOR_POPULACAO = "pop_total_residente"


@dataclass(frozen=True, slots=True)
class AmostraPCA:
    """
    `dados`: um município por linha (`id_dim_municipio`, `cod_ibge`, `nome_municipio`,
    `uf`, as variáveis pedidas e `taxa_mvi`), só casos completos, ordenados por código
    IBGE. As contagens explicam quem ficou de fora.
    """

    dados: pl.DataFrame
    n_pop_minima: int
    n_sem_y: int
    n_x_incompleto: int


def selecionar_amostra(
    larga: pl.DataFrame,
    pop_minima: int,
    variaveis: list[str],
    coluna_y: str = INDICADOR_Y,
) -> AmostraPCA:
    """
    Regra da amostra do estudo: população ≥ `pop_minima`, Y do ano não nulo e todas as
    variáveis da PCA presentes. Em 2010 dá 283 → 282 (Moji das Cruzes não tem MVI).
    `larga` tem uma coluna por indicador (as ausentes contam como nulas).
    """
    faltantes = [c for c in [INDICADOR_POPULACAO, coluna_y, *variaveis] if c not in larga.columns]
    larga = larga.with_columns(pl.lit(None, dtype=pl.Float64).alias(c) for c in faltantes)

    grandes = larga.filter(pl.col(INDICADOR_POPULACAO) >= pop_minima)
    com_y = grandes.filter(pl.col(coluna_y).is_not_null() & pl.col(coluna_y).is_finite())
    completos = com_y.filter(
        pl.all_horizontal(pl.col(v).is_not_null() & pl.col(v).is_finite() for v in variaveis)
    )
    return AmostraPCA(
        dados=completos.sort("cod_ibge"),
        n_pop_minima=grandes.height,
        n_sem_y=grandes.height - com_y.height,
        n_x_incompleto=com_y.height - completos.height,
    )


def temas_como_listas(especificacao: str = ESPECIFICACAO_TCC) -> dict[str, list[str]]:
    return obter_especificacao(especificacao).temas_como_listas()


class PCAService(FetchFromDB):
    """Consultas e despacho da PCA. Métodos de leitura devolvem `pl.DataFrame`."""

    async def matriz_do_ano(
        self, ano: int, pop_minima: int, especificacao: str = ESPECIFICACAO_TCC
    ) -> AmostraPCA:
        """Amostra do ano para a PCA da especificação (ver `selecionar_amostra`)."""
        return await self.matriz_de_variaveis(
            ano, pop_minima, obter_especificacao(especificacao).variaveis()
        )

    async def matriz_de_variaveis(
        self, ano: int, pop_minima: int, variaveis: list[str]
    ) -> AmostraPCA:
        """
        Amostra do ano com as `variaveis` pedidas (códigos do catálogo, validados por
        quem chama), pela regra de `selecionar_amostra`. Além dos indicadores, traz
        `nome_municipio` e `uf` para os rótulos dos gráficos.
        """
        codigos = list(dict.fromkeys([INDICADOR_POPULACAO, INDICADOR_Y, *variaveis]))
        query = """
            WITH amostra AS (
                SELECT f.id_dim_municipio
                FROM fato_indicadores_brutos AS f
                JOIN dim_indicadores AS i ON i.id_dim_indicador = f.id_dim_indicador
                WHERE i.cod_indicador = :populacao
                    AND f.ano_referencia = :ano
                    AND f.valor_indicador >= :pop_minima
            )
            SELECT f.id_dim_municipio, m.cod_ibge, m.nome_municipio, m.uf, i.cod_indicador,
                   f.valor_indicador
            FROM fato_indicadores_brutos AS f
            JOIN dim_indicadores AS i ON i.id_dim_indicador = f.id_dim_indicador
            JOIN dim_municipios AS m ON m.id_dim_municipio = f.id_dim_municipio
            WHERE f.ano_referencia = :ano
                AND i.cod_indicador = ANY(:codigos)
                AND f.id_dim_municipio IN (SELECT id_dim_municipio FROM amostra)
        """
        longa = await self.fetch_as_polars(
            query_sql=query,
            params={
                "populacao": INDICADOR_POPULACAO,
                "ano": ano,
                "pop_minima": pop_minima,
                "codigos": codigos,
            },
        )
        if longa.is_empty():
            raise NaoEncontrado(f"Nenhum município com população ≥ {pop_minima} em {ano}.")

        def _montar(df: pl.DataFrame) -> AmostraPCA:
            larga = df.pivot(
                on="cod_indicador",
                index=["id_dim_municipio", "cod_ibge", "nome_municipio", "uf"],
                values="valor_indicador",
            )
            return selecionar_amostra(larga, pop_minima, variaveis)

        return await asyncio.to_thread(_montar, longa)

    async def ajustar(
        self, amostra: AmostraPCA, especificacao: str = ESPECIFICACAO_TCC
    ) -> dict[str, Any]:
        """PCA temática ajustada nos dados da amostra (no pool de processos)."""
        espec = obter_especificacao(especificacao)
        colunas = espec.variaveis()
        X = amostra.dados.select(colunas).to_numpy().astype(np.float64)
        return await executar_no_pool(
            worker_ajustar_pca, X, colunas, espec.temas_como_listas(), dict(espec.ancoras)
        )

    async def projetar(
        self,
        amostra: AmostraPCA,
        artefatos: dict[str, dict[str, list[float]]],
        especificacao: str = ESPECIFICACAO_TCC,
    ) -> npt.NDArray[np.float64]:
        """
        Escores da amostra nos artefatos de outro ajuste (no pool de processos). A
        especificação é a do ajuste de base (`especificacao_do_ajuste`).
        """
        espec = obter_especificacao(especificacao)
        colunas = espec.variaveis()
        X = amostra.dados.select(colunas).to_numpy().astype(np.float64)
        return await executar_no_pool(
            worker_projetar_pca, X, colunas, espec.temas_como_listas(), artefatos
        )

    async def especificacao_do_ajuste(self, cod_ajuste: str) -> str:
        """Nome da especificação gravada no ajuste (NaoEncontrado se o ajuste não existe)."""
        df = await self.fetch_as_polars(
            query_sql="SELECT especificacao FROM pca_ajuste WHERE cod_ajuste = :cod",
            params={"cod": cod_ajuste},
        )
        if df.is_empty():
            raise NaoEncontrado(f"Ajuste {cod_ajuste} não existe.")
        return str(df.item(0, 0))

    async def artefatos_do_ajuste(self, cod_ajuste: str) -> dict[str, dict[str, list[float]]]:
        """
        Coeficientes, médias e desvios gravados, por tema, na ordem das variáveis da
        especificação do ajuste.
        """
        espec = obter_especificacao(await self.especificacao_do_ajuste(cod_ajuste))
        query = """
            SELECT fp.cod_fator, i.cod_indicador, c.coeficiente, c.media, c.desvio
            FROM pca_carga AS c
            JOIN pca_ajuste AS a ON a.id_pca_ajuste = c.id_pca_ajuste
            JOIN dim_fatores_pca AS fp ON fp.id_dim_fator = c.id_dim_fator
            JOIN dim_indicadores AS i ON i.id_dim_indicador = c.id_dim_indicador
            WHERE a.cod_ajuste = :cod
        """
        df = await self.fetch_as_polars(query_sql=query, params={"cod": cod_ajuste})
        if df.is_empty():
            raise NaoEncontrado(f"O ajuste {cod_ajuste} não tem cargas gravadas.")

        artefatos: dict[str, dict[str, list[float]]] = {}
        for tema, variaveis in espec.temas.items():
            do_tema = df.filter(pl.col("cod_fator") == cod_fator(tema))
            por_variavel = {
                linha["cod_indicador"]: linha for linha in do_tema.iter_rows(named=True)
            }
            faltantes = [v for v in variaveis if v not in por_variavel]
            if faltantes:
                raise NaoEncontrado(f"O ajuste {cod_ajuste} não tem cargas de {faltantes}.")
            # Chaves no plural, como o worker espera
            artefatos[tema] = {
                f"{campo}s": [float(por_variavel[v][campo]) for v in variaveis]
                for campo in ("coeficiente", "media", "desvio")
            }
        return artefatos

    async def diagnostico_do_ajuste(self, cod_ajuste: str) -> dict[str, Any]:
        """
        VIF e correlações das variáveis brutas (18 no TCC) e dos 5 fatores do ajuste, nos
        municípios que têm escores gravados (no pool de processos). As variáveis vêm do
        ano, da população mínima e da especificação do próprio ajuste.
        """
        meta = await self.fetch_as_polars(
            query_sql=(
                "SELECT ano_dados, pop_minima, especificacao FROM pca_ajuste "
                "WHERE cod_ajuste = :cod"
            ),
            params={"cod": cod_ajuste},
        )
        if meta.is_empty():
            raise NaoEncontrado(f"Ajuste {cod_ajuste} não existe.")
        ano, pop_minima, especificacao = meta.row(0)

        # Identificadores vêm da constante TEMAS_PCA, não do pedido
        fatores = [cod_fator(t) for t in TEMAS_PCA]
        escores = await self.fetch_as_polars(
            query_sql=f"""
                SELECT c.id_dim_municipio, {", ".join(f"c.{f}" for f in fatores)}
                FROM consolidado_modelagem AS c
                JOIN pca_ajuste AS a ON a.id_pca_ajuste = c.id_pca_ajuste
                WHERE a.cod_ajuste = :cod
            """,
            params={"cod": cod_ajuste},
        )
        if escores.is_empty():
            raise NaoEncontrado(f"O ajuste {cod_ajuste} não tem escores gravados.")
        amostra = await self.matriz_do_ano(ano, pop_minima, especificacao)
        colunas = obter_especificacao(especificacao).variaveis()

        def _alinhar() -> tuple[npt.NDArray[np.float64], npt.NDArray[np.float64]]:
            juntos = amostra.dados.join(escores, on="id_dim_municipio", how="inner").drop_nulls(
                fatores
            )
            return (
                juntos.select(colunas).to_numpy().astype(np.float64),
                juntos.select(fatores).to_numpy().astype(np.float64),
            )

        X, F = await asyncio.to_thread(_alinhar)
        if X.shape[0] <= len(colunas) + 1:
            raise NaoEncontrado(f"Amostra do ajuste {cod_ajuste} pequena demais para o VIF.")
        return await executar_no_pool(worker_diagnostico_pca, X, colunas, F, fatores)

    async def listar_ajustes(self) -> pl.DataFrame:
        query = """
            SELECT a.cod_ajuste, a.ano_dados, a.origem, base.cod_ajuste AS ajuste_base,
                   a.especificacao, a.pop_minima, a.n_amostra, a.eh_padrao, a.versao_sklearn,
                   a.descricao, a.criado_em
            FROM pca_ajuste AS a
            LEFT JOIN pca_ajuste AS base ON base.id_pca_ajuste = a.id_ajuste_base
            ORDER BY a.ano_dados, a.cod_ajuste
        """
        return await self.fetch_as_polars(query_sql=query)

    async def fatores_do_ajuste(self, cod_ajuste: str) -> pl.DataFrame:
        """
        Variância por fator. Um ajuste projetado mostra a do ajuste de base (é dele que
        vêm os componentes); um legado não tem (o TCC não guardou os artefatos).
        """
        query = """
            SELECT fp.cod_fator, fp.nome_fator, fa.autovalor, fa.variancia_explicada,
                   fa.sinal_invertido
            FROM pca_ajuste AS a
            JOIN pca_fator_ajuste AS fa
                ON fa.id_pca_ajuste = COALESCE(a.id_ajuste_base, a.id_pca_ajuste)
            JOIN dim_fatores_pca AS fp ON fp.id_dim_fator = fa.id_dim_fator
            WHERE a.cod_ajuste = :cod
            ORDER BY fp.id_dim_fator
        """
        return await self.fetch_as_polars(query_sql=query, params={"cod": cod_ajuste})

    async def cargas_do_ajuste(self, cod_ajuste: str) -> pl.DataFrame:
        """Coeficiente, carga fatorial (coeficiente · √autovalor), média e desvio."""
        query = """
            SELECT fp.cod_fator, i.cod_indicador, i.nome_indicador, c.coeficiente,
                   c.coeficiente * sqrt(fa.autovalor) AS carga_fatorial, c.media, c.desvio
            FROM pca_ajuste AS a
            JOIN pca_carga AS c ON c.id_pca_ajuste = COALESCE(a.id_ajuste_base, a.id_pca_ajuste)
            JOIN pca_fator_ajuste AS fa
                ON fa.id_pca_ajuste = c.id_pca_ajuste AND fa.id_dim_fator = c.id_dim_fator
            JOIN dim_fatores_pca AS fp ON fp.id_dim_fator = c.id_dim_fator
            JOIN dim_indicadores AS i ON i.id_dim_indicador = c.id_dim_indicador
            WHERE a.cod_ajuste = :cod
            ORDER BY fp.id_dim_fator, abs(c.coeficiente) DESC
        """
        return await self.fetch_as_polars(query_sql=query, params={"cod": cod_ajuste})

    async def anos_disponiveis(self) -> pl.DataFrame:
        """
        Por ano: quantos indicadores têm dados, se há Y (`taxa_mvi`) e quais ajustes da PCA
        existem. É assim que o frontend descobre 2022 sem mudança de código.
        """
        query = """
            WITH indicadores AS (
                SELECT f.ano_referencia AS ano,
                       count(DISTINCT f.id_dim_indicador) AS n_indicadores,
                       bool_or(i.cod_indicador = :y) AS tem_y
                FROM fato_indicadores_brutos AS f
                JOIN dim_indicadores AS i ON i.id_dim_indicador = f.id_dim_indicador
                GROUP BY f.ano_referencia
            ),
            ajustes AS (
                SELECT ano_dados AS ano,
                       array_agg(cod_ajuste ORDER BY cod_ajuste) AS ajustes,
                       max(cod_ajuste) FILTER (WHERE eh_padrao) AS ajuste_padrao
                FROM pca_ajuste
                GROUP BY ano_dados
            )
            SELECT i.ano, i.n_indicadores, i.tem_y,
                   COALESCE(a.ajustes, ARRAY[]::varchar[]) AS ajustes, a.ajuste_padrao
            FROM indicadores AS i
            LEFT JOIN ajustes AS a ON a.ano = i.ano
            ORDER BY i.ano
        """
        return await self.fetch_as_polars(query_sql=query, params={"y": INDICADOR_Y})

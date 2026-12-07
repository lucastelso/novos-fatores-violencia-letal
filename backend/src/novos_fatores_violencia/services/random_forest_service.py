"""
Random Forest sobre os fatores de um ajuste da PCA (roadmap 4.5): coleta os escores, a
série da taxa de MVI dos mesmos municípios e os hiperparâmetros (do TCC, de uma
otimização gravada ou informados), e despacha a avaliação ao pool.
"""

import asyncio
from collections.abc import Mapping
from typing import Any, Literal

import numpy as np
import numpy.typing as npt
import polars as pl

from novos_fatores_violencia.core.erros_http import EntradaInvalida, NaoEncontrado
from novos_fatores_violencia.core.process_pool import executar_no_pool
from novos_fatores_violencia.core.repository import FetchFromDB
from novos_fatores_violencia.machine_learning.autocorrelacao_espacial import K_VIZINHOS_PADRAO
from novos_fatores_violencia.machine_learning.random_forest import HIPERPARAMETROS_TCC
from novos_fatores_violencia.machine_learning.temas_pca import (
    INDICADOR_Y,
    TEMAS_PCA,
    cod_fator,
)
from novos_fatores_violencia.services.consulta_indicadores import IndicadoresBase
from novos_fatores_violencia.services.linear_models_service import (
    coordenadas_municipios,
    rotulos_municipios,
)
from novos_fatores_violencia.services.otimizacao_rf_service import OtimizacaoRFService
from novos_fatores_violencia.workers.random_forest_workers import worker_random_forest

OrigemHiperparametros = Literal["tcc", "otimizado", "manual"]

# Ordem das colunas do TCC: com max_features < 5, a ordem muda o sorteio das variáveis
FATORES = [cod_fator(tema) for tema in TEMAS_PCA]


class RandomForestService(FetchFromDB):
    async def series_y(
        self, ids_municipios: list[int]
    ) -> dict[int, npt.NDArray[np.float64]]:
        """
        Taxa de MVI de cada ano disponível, alinhada à ordem de `ids_municipios` (NaN onde
        falta), para a validação temporal.
        """
        df = await self.fetch_as_polars(
            query_sql="""
                SELECT f.id_dim_municipio, f.ano_referencia, f.valor_indicador
                FROM fato_indicadores_brutos AS f
                JOIN dim_indicadores AS i ON i.id_dim_indicador = f.id_dim_indicador
                WHERE i.cod_indicador = :y AND f.id_dim_municipio = ANY(:ids)
            """,
            params={"y": INDICADOR_Y, "ids": ids_municipios},
        )

        def _alinhar() -> dict[int, npt.NDArray[np.float64]]:
            if df.is_empty():
                return {}
            ordem = pl.DataFrame({"id_dim_municipio": ids_municipios})
            series = {}
            for (ano,), do_ano in df.group_by("ano_referencia"):
                alinhado = ordem.join(do_ano, on="id_dim_municipio", how="left")
                series[int(ano)] = (
                    alinhado.get_column("valor_indicador")
                    .cast(pl.Float64)
                    .fill_null(np.nan)
                    .to_numpy()
                )
            return series

        return await asyncio.to_thread(_alinhar)

    async def fatores(self, ano: int, ajuste_pca: str | None) -> pl.DataFrame:
        """Escores do ajuste (padrão do ano se omitido), com nome, UF, código e centroide."""
        return await IndicadoresBase(self.session).get_fatores(
            ano_referencia=ano,
            get_nome_municipio=True,
            get_uf=True,
            ajuste_pca=ajuste_pca,
            get_coordenadas=True,
        )

    def otimizacoes(self) -> OtimizacaoRFService:
        return OtimizacaoRFService(self.session)

    async def especificacao_do_ajuste(self, cod_ajuste: str) -> str:
        df = await self.fetch_as_polars(
            query_sql="SELECT especificacao FROM pca_ajuste WHERE cod_ajuste = :cod",
            params={"cod": cod_ajuste},
        )
        return str(df.item(0, 0)) if not df.is_empty() else "tcc"

    async def hiperparametros(
        self,
        origem: OrigemHiperparametros,
        ano: int,
        especificacao: str,
        cod_otimizacao: str | None,
        manual: Mapping[str, Any] | None,
    ) -> tuple[dict[str, Any], str | None]:
        """Hiperparâmetros e o código da otimização de onde vieram (se vieram de uma)."""
        if origem == "tcc":
            return dict(HIPERPARAMETROS_TCC), None
        if origem == "manual":
            if manual is None:
                raise EntradaInvalida("Origem 'manual' exige os hiperparâmetros.")
            return dict(manual), None
        otimizacoes = self.otimizacoes()
        otimizacao = (
            await otimizacoes.obter(cod_otimizacao)
            if cod_otimizacao
            else await otimizacoes.padrao_do_ano(ano)
        )
        if otimizacao["especificacao"] != especificacao:
            raise EntradaInvalida(
                f"A otimização {otimizacao['cod_otimizacao']} é da especificação "
                f"{otimizacao['especificacao']}, e o ajuste da PCA, de {especificacao}."
            )
        return dict(otimizacao["melhores_hiperparametros"]), str(otimizacao["cod_otimizacao"])

    async def avaliar(
        self,
        ano: int,
        ajuste_pca: str | None,
        origem: OrigemHiperparametros,
        cod_otimizacao: str | None = None,
        manual: Mapping[str, Any] | None = None,
        k_vizinhos: int = K_VIZINHOS_PADRAO,
    ) -> dict[str, Any]:
        df = (await self.fatores(ano, ajuste_pca)).drop_nulls([*FATORES, "taxa_violencia"])
        df = df.sort("cod_ibge")
        if df.is_empty():
            alvo = f"o ajuste {ajuste_pca}" if ajuste_pca else "o ajuste padrão"
            raise NaoEncontrado(f"Nenhum dado de modelagem para {alvo} no ano {ano}.")
        cod_ajuste = str(df.get_column("ajuste_pca")[0])
        especificacao = await self.especificacao_do_ajuste(cod_ajuste)
        hiper, cod_usado = await self.hiperparametros(
            origem, ano, especificacao, cod_otimizacao, manual
        )
        ids = df.get_column("id_dim_municipio").cast(pl.Int64).to_list()
        series = await self.series_y(ids)

        def _matrizes() -> tuple[
            npt.NDArray[np.float64],
            npt.NDArray[np.float64],
            list[int],
            list[str],
            tuple[npt.NDArray[np.float64], npt.NDArray[np.float64]] | None,
        ]:
            return (
                df.select(FATORES).to_numpy().astype(np.float64),
                df.get_column("taxa_violencia").to_numpy().astype(np.float64),
                df.get_column("cod_ibge").cast(pl.Int64).to_list(),
                rotulos_municipios(df),
                coordenadas_municipios(df),
            )

        F, y, codigos, rotulos, coordenadas = await asyncio.to_thread(_matrizes)
        resultado: dict[str, Any] = await executar_no_pool(
            worker_random_forest,
            F,
            y,
            FATORES,
            hiper,
            series,
            codigos,
            rotulos,
            coordenadas,
            k_vizinhos,
        )
        resultado["metadados"] = {
            "ano": ano,
            "ajuste_pca": cod_ajuste,
            "especificacao": especificacao,
            "n": int(y.size),
            "origem_hiperparametros": origem,
            "cod_otimizacao": cod_usado,
            "hiperparametros": hiper,
            "versao_sklearn": resultado.pop("versao_sklearn"),
        }
        return resultado

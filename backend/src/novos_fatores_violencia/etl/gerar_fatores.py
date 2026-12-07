"""
Gera os fatores da PCA temática de um ano e grava o ajuste.

    # PCA recalculada sobre os dados do ano (ajuste pca_<ano>)
    uv run python -m novos_fatores_violencia.etl.gerar_fatores --ano 2010

    # Dados do ano projetados nos componentes de outro ajuste (pca_<ano>_proj<ano_base>)
    uv run python -m novos_fatores_violencia.etl.gerar_fatores --ano 2022 --projetar-com pca_2010

    # Variante do fator Emprego com a taxa de atividade (pca_<ano>_taxa_pea; roadmap 3.10)
    uv run python -m novos_fatores_violencia.etl.gerar_fatores --ano 2010 --especificacao taxa_pea

Opções: `--cod` (nome do ajuste), `--especificacao` (composição dos temas, padrão `tcc`;
a projeção herda a do ajuste de base), `--pop-minima` (padrão 100 mil), `--padrao` (vira
o ajuste padrão do ano, usado quando a API não pede outro) e `--substituir` (apaga o
ajuste de mesmo nome, com os seus escores, antes de gravar).

A amostra segue a regra do estudo (`services/pca_service.selecionar_amostra`). Tudo é
gravado numa transação: ajuste, variância por fator, coeficientes, médias e desvios por
indicador (só no recalculado; o projetado usa os do ajuste de base) e os escores, com a
taxa de MVI do ano, em `consolidado_modelagem`. Pressupõe o catálogo e as fontes do ano
carregados (`etl.carregar`). Depois, reinicie o backend (cache).
"""

import argparse
import asyncio
import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
import numpy.typing as npt
import polars as pl
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from novos_fatores_violencia.core.database import AsyncSessionLocal, engine
from novos_fatores_violencia.core.erros_http import NaoEncontrado
from novos_fatores_violencia.core.logger import logger
from novos_fatores_violencia.core.process_pool import encerrar_pool, iniciar_pool
from novos_fatores_violencia.etl.carregar import ErroDeCarga, iniciar_carga
from novos_fatores_violencia.etl.copia import copiar_para_temporaria
from novos_fatores_violencia.machine_learning.temas_pca import (
    ESPECIFICACAO_TCC,
    ESPECIFICACOES,
    INDICADOR_Y,
    POP_MINIMA_PADRAO,
    TEMAS_PCA,
    cod_fator,
    obter_especificacao,
)
from novos_fatores_violencia.services.pca_service import AmostraPCA, PCAService

PADRAO_COD = re.compile(r"[a-z0-9_]{1,50}")
RANDOM_STATE = 42
COLUNAS_FATORES = [cod_fator(tema) for tema in TEMAS_PCA]

TIPOS_ESCORES = {
    "id_dim_municipio": "integer",
    "taxa_violencia": "double precision",
    **{coluna: "double precision" for coluna in COLUNAS_FATORES},
}

_lista = ", ".join(COLUNAS_FATORES)
# Colunas vêm de TEMAS_PCA (código), não de entrada externa
SQL_ESCORES = f"""
    INSERT INTO consolidado_modelagem
        (id_pca_ajuste, id_dim_municipio, ano_referencia, taxa_violencia, {_lista})
    SELECT :id_ajuste, id_dim_municipio, :ano, taxa_violencia, {_lista}
    FROM _carga_escores
"""

SQL_AJUSTE = """
    INSERT INTO pca_ajuste
        (cod_ajuste, ano_dados, origem, id_ajuste_base, especificacao, pop_minima,
         n_amostra, random_state, versao_sklearn, eh_padrao, descricao)
    VALUES (
        :cod, :ano, :origem,
        (SELECT id_pca_ajuste FROM pca_ajuste WHERE cod_ajuste = :base),
        :especificacao, :pop_minima, :n_amostra, :random_state, :versao_sklearn, :padrao,
        :descricao
    )
    RETURNING id_pca_ajuste
"""

SQL_FATOR = """
    INSERT INTO pca_fator_ajuste
        (id_pca_ajuste, id_dim_fator, autovalor, variancia_explicada, sinal_invertido)
    SELECT :id_ajuste, id_dim_fator, :autovalor, :variancia_explicada, :sinal_invertido
    FROM dim_fatores_pca
    WHERE cod_fator = :cod_fator
"""

SQL_CARGA = """
    INSERT INTO pca_carga
        (id_pca_ajuste, id_dim_indicador, id_dim_fator, coeficiente, media, desvio)
    SELECT :id_ajuste, i.id_dim_indicador, f.id_dim_fator, :coeficiente, :media, :desvio
    FROM dim_indicadores AS i, dim_fatores_pca AS f
    WHERE i.cod_indicador = :cod_indicador AND f.cod_fator = :cod_fator
"""


@dataclass(frozen=True, slots=True)
class Pedido:
    ano: int
    cod: str
    pop_minima: int
    projetar_com: str | None
    padrao: bool
    substituir: bool
    especificacao: str = ESPECIFICACAO_TCC


def cod_padrao(ano: int, ano_base: int | None, especificacao: str = ESPECIFICACAO_TCC) -> str:
    """
    `pca_<ano>` no recalculado; `pca_<ano>_proj<ano_base>` no projetado. Fora da
    especificação do TCC, o nome dela vem depois do ano (`pca_2010_taxa_pea`).
    """
    cod = f"pca_{ano}"
    if especificacao != ESPECIFICACAO_TCC:
        cod += f"_{especificacao}"
    return cod if ano_base is None else f"{cod}_proj{ano_base}"


def tabela_escores(amostra: AmostraPCA, escores: npt.NDArray[np.float64]) -> pl.DataFrame:
    """Linhas de consolidado_modelagem: município, MVI do ano e os 5 escores."""
    return amostra.dados.select(
        pl.col("id_dim_municipio").cast(pl.Int32),
        pl.col(INDICADOR_Y).alias("taxa_violencia"),
    ).with_columns(
        pl.Series(coluna, escores[:, j]) for j, coluna in enumerate(COLUNAS_FATORES)
    )


async def _base_do_ajuste(sessao: AsyncSession, cod: str) -> tuple[int, str]:
    """Ano dos dados e especificação do ajuste de base de uma projeção."""
    linha = (
        await sessao.execute(
            text("SELECT ano_dados, especificacao FROM pca_ajuste WHERE cod_ajuste = :cod"),
            {"cod": cod},
        )
    ).one_or_none()
    if linha is None:
        raise ErroDeCarga(f"Ajuste de base {cod} não existe.")
    return int(linha[0]), str(linha[1])


async def _preparar_cod(sessao: AsyncSession, pedido: Pedido) -> None:
    existe = (
        await sessao.execute(
            text("SELECT 1 FROM pca_ajuste WHERE cod_ajuste = :cod"), {"cod": pedido.cod}
        )
    ).scalar_one_or_none()
    if existe and not pedido.substituir:
        raise ErroDeCarga(f"O ajuste {pedido.cod} já existe. Use --substituir para refazê-lo.")
    if existe:
        dependentes = (
            await sessao.execute(
                text(
                    "SELECT p.cod_ajuste FROM pca_ajuste AS p "
                    "JOIN pca_ajuste AS b ON b.id_pca_ajuste = p.id_ajuste_base "
                    "WHERE b.cod_ajuste = :cod ORDER BY 1"
                ),
                {"cod": pedido.cod},
            )
        ).scalars().all()
        if dependentes:
            raise ErroDeCarga(
                f"O ajuste {pedido.cod} é a base de {list(dependentes)}: refazê-lo mudaria "
                "os componentes dessas projeções. Refaça-as com outro nome ou apague-as antes."
            )
        # CASCADE leva variância, cargas e escores do ajuste
        await sessao.execute(
            text("DELETE FROM pca_ajuste WHERE cod_ajuste = :cod"), {"cod": pedido.cod}
        )
    if pedido.padrao:
        await sessao.execute(
            text("UPDATE pca_ajuste SET eh_padrao = false WHERE ano_dados = :ano AND eh_padrao"),
            {"ano": pedido.ano},
        )


async def _gravar_artefatos(
    sessao: AsyncSession, id_ajuste: int, temas: list[dict[str, Any]]
) -> None:
    for tema in temas:
        fator = cod_fator(tema["tema"])
        inserido = await sessao.execute(
            text(SQL_FATOR),
            {
                "id_ajuste": id_ajuste,
                "cod_fator": fator,
                "autovalor": tema["autovalor"],
                "variancia_explicada": tema["variancia_explicada"],
                "sinal_invertido": tema["sinal_invertido"],
            },
        )
        if getattr(inserido, "rowcount", 0) != 1:
            raise ErroDeCarga(f"Fator {fator} fora de dim_fatores_pca. Rode --catalogo.")
        for variavel, coeficiente, media, desvio in zip(
            tema["variaveis"], tema["coeficientes"], tema["medias"], tema["desvios"], strict=True
        ):
            inserido = await sessao.execute(
                text(SQL_CARGA),
                {
                    "id_ajuste": id_ajuste,
                    "cod_indicador": variavel,
                    "cod_fator": fator,
                    "coeficiente": coeficiente,
                    "media": media,
                    "desvio": desvio,
                },
            )
            if getattr(inserido, "rowcount", 0) != 1:
                raise ErroDeCarga(f"Indicador {variavel} fora de dim_indicadores.")


async def gerar(pedido: Pedido) -> None:
    async with AsyncSessionLocal() as sessao:
        await iniciar_carga(sessao)
        servico = PCAService(sessao)
        amostra = await servico.matriz_do_ano(
            pedido.ano, pedido.pop_minima, pedido.especificacao
        )
        logger.info(
            "Amostra de %d: %d municípios com população ≥ %d; %d sem MVI; %d com X "
            "incompleto; n = %d.",
            pedido.ano,
            amostra.n_pop_minima,
            pedido.pop_minima,
            amostra.n_sem_y,
            amostra.n_x_incompleto,
            amostra.dados.height,
        )
        if amostra.dados.height < 3:
            raise ErroDeCarga("Amostra pequena demais para a PCA.")

        temas: list[dict[str, Any]] = []
        versao_sklearn: str | None = None
        if pedido.projetar_com:
            artefatos = await servico.artefatos_do_ajuste(pedido.projetar_com)
            escores = await servico.projetar(amostra, artefatos, pedido.especificacao)
            descricao = (
                f"Dados de {pedido.ano} projetados nos componentes e na padronização de "
                f"{pedido.projetar_com}."
            )
        else:
            resultado = await servico.ajustar(amostra, pedido.especificacao)
            escores = resultado["escores"]
            temas = resultado["temas"]
            versao_sklearn = resultado["versao_sklearn"]
            n_variaveis = len(obter_especificacao(pedido.especificacao).variaveis())
            descricao = (
                f"PCA temática recalculada sobre os dados de {pedido.ano}, especificação "
                f"{pedido.especificacao} (população ≥ {pedido.pop_minima}, MVI do ano e as "
                f"{n_variaveis} variáveis presentes)."
            )

        await _preparar_cod(sessao, pedido)
        id_ajuste = (
            await sessao.execute(
                text(SQL_AJUSTE),
                {
                    "cod": pedido.cod,
                    "ano": pedido.ano,
                    "origem": "projetado" if pedido.projetar_com else "recalculado",
                    "base": pedido.projetar_com,
                    "especificacao": pedido.especificacao,
                    "pop_minima": pedido.pop_minima,
                    "n_amostra": amostra.dados.height,
                    "random_state": None if pedido.projetar_com else RANDOM_STATE,
                    "versao_sklearn": versao_sklearn,
                    "padrao": pedido.padrao,
                    "descricao": descricao,
                },
            )
        ).scalar_one()
        await _gravar_artefatos(sessao, id_ajuste, temas)

        linhas = await asyncio.to_thread(tabela_escores, amostra, escores)
        await copiar_para_temporaria(sessao, linhas, "_carga_escores", TIPOS_ESCORES)
        await sessao.execute(text(SQL_ESCORES), {"id_ajuste": id_ajuste, "ano": pedido.ano})
        await sessao.commit()

    logger.info(
        "Ajuste %s gravado (%s, especificação %s%s): %d escores.",
        pedido.cod,
        "projetado" if pedido.projetar_com else "recalculado",
        pedido.especificacao,
        ", padrão do ano" if pedido.padrao else "",
        linhas.height,
    )
    for tema in temas:
        logger.info(
            "  %-28s variância explicada %6.2f%%  autovalor %.4f%s",
            cod_fator(tema["tema"]),
            tema["variancia_explicada"] * 100,
            tema["autovalor"],
            "  (sinal invertido pela âncora)" if tema["sinal_invertido"] else "",
        )


async def main(argv: Sequence[str] | None = None) -> None:
    args = _argumentos(argv)
    iniciar_pool()
    try:
        ano_base = None
        especificacao = args.especificacao or ESPECIFICACAO_TCC
        if args.projetar_com:
            async with AsyncSessionLocal() as sessao:
                ano_base, especificacao_base = await _base_do_ajuste(sessao, args.projetar_com)
            # A projeção usa os componentes da base: a composição dos temas é a dela
            if args.especificacao not in (None, especificacao_base):
                raise ErroDeCarga(
                    f"{args.projetar_com} é da especificação {especificacao_base}; a "
                    f"projeção não pode usar {args.especificacao}."
                )
            especificacao = especificacao_base
        await gerar(
            Pedido(
                ano=args.ano,
                cod=args.cod or cod_padrao(args.ano, ano_base, especificacao),
                pop_minima=args.pop_minima,
                projetar_com=args.projetar_com,
                padrao=args.padrao,
                substituir=args.substituir,
                especificacao=especificacao,
            )
        )
    finally:
        encerrar_pool()
        await engine.dispose()


def _cod(valor: str) -> str:
    if not PADRAO_COD.fullmatch(valor):
        raise argparse.ArgumentTypeError("use só minúsculas, dígitos e _ (até 50)")
    return valor


def _argumentos(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="python -m novos_fatores_violencia.etl.gerar_fatores",
        description="Gera e grava os fatores da PCA temática de um ano.",
    )
    parser.add_argument("--ano", type=int, required=True, help="ano dos dados")
    parser.add_argument("--cod", type=_cod, help="nome do ajuste (padrão: pca_<ano>...)")
    parser.add_argument(
        "--pop-minima",
        type=int,
        default=POP_MINIMA_PADRAO,
        help=f"população mínima da amostra (padrão: {POP_MINIMA_PADRAO})",
    )
    parser.add_argument(
        "--projetar-com",
        type=_cod,
        metavar="AJUSTE",
        help="projeta nos componentes deste ajuste em vez de recalcular a PCA",
    )
    parser.add_argument(
        "--especificacao",
        choices=sorted(ESPECIFICACOES),
        help=f"composição dos temas (padrão: {ESPECIFICACAO_TCC}; a projeção herda a da base)",
    )
    parser.add_argument("--padrao", action="store_true", help="vira o ajuste padrão do ano")
    parser.add_argument(
        "--substituir", action="store_true", help="refaz um ajuste de mesmo nome"
    )
    return parser.parse_args(argv)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (ErroDeCarga, NaoEncontrado) as erro:
        raise SystemExit(f"Geração interrompida: {erro}") from None

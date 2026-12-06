"""
Carrega os escores da PCA do TCC como o ajuste `legado_2010`.

    uv run python -m novos_fatores_violencia.etl.carga_fatores_legado

Lê `dados_legado/fatores_pca.parquet` (os 282 municípios da amostra, os 5 fatores e a
taxa de MVI de 2010, a mesma da série `taxa_mvi`) e grava em `consolidado_modelagem`.
O ajuste é criado se não existir e vira o padrão de 2010 se nenhum outro for. Não há
cargas nem variância para gravar: o TCC não guardou esses artefatos; o pipeline da PCA
(`etl/gerar_fatores.py`) recalcula tudo e os compara com estes escores.

Pressupõe a fonte `censo_2010` carregada (municípios). Idempotente, como `etl.carregar`.
"""

import asyncio

import polars as pl
from sqlalchemy import text

from novos_fatores_violencia.core.database import AsyncSessionLocal, engine
from novos_fatores_violencia.core.logger import logger
from novos_fatores_violencia.etl.carregar import ErroDeCarga, iniciar_carga
from novos_fatores_violencia.etl.copia import copiar_para_temporaria
from novos_fatores_violencia.etl.fontes import DADOS_LEGADO
from novos_fatores_violencia.machine_learning.temas_pca import (
    POP_MINIMA_PADRAO,
    TEMAS_PCA,
    cod_fator,
)

COD_AJUSTE = "legado_2010"
ANO = 2010
ARQUIVO = DADOS_LEGADO / "fatores_pca.parquet"
DESCRICAO = "Escores da PCA temática do TCC (dados_legado/fatores_pca.parquet)."
COLUNAS_FATORES = [cod_fator(tema) for tema in TEMAS_PCA]

TIPOS_ESCORES = {
    "cod_ibge": "integer",
    "taxa_violencia": "double precision",
    **{coluna: "double precision" for coluna in COLUNAS_FATORES},
}

SQL_AJUSTE = """
    INSERT INTO pca_ajuste
        (cod_ajuste, ano_dados, origem, pop_minima, n_amostra, eh_padrao, descricao)
    VALUES (
        :cod, :ano, 'legado', :pop_minima, :n_amostra,
        NOT EXISTS (SELECT 1 FROM pca_ajuste WHERE ano_dados = :ano AND eh_padrao),
        :descricao
    )
    ON CONFLICT (cod_ajuste) DO UPDATE SET n_amostra = EXCLUDED.n_amostra
    RETURNING id_pca_ajuste
"""

SQL_MUNICIPIOS_AUSENTES = """
    SELECT count(*)
    FROM _carga_escores AS t
    LEFT JOIN dim_municipios AS m ON m.cod_ibge = t.cod_ibge
    WHERE m.id_dim_municipio IS NULL
"""

_lista = ", ".join(COLUNAS_FATORES)
_atualiza = ", ".join(f"{c} = EXCLUDED.{c}" for c in ["taxa_violencia", *COLUNAS_FATORES])
_antes = ", ".join(f"consolidado_modelagem.{c}" for c in ["taxa_violencia", *COLUNAS_FATORES])
_depois = ", ".join(f"EXCLUDED.{c}" for c in ["taxa_violencia", *COLUNAS_FATORES])
# Colunas vêm de TEMAS_PCA (código), não de entrada externa
SQL_ESCORES = f"""
    INSERT INTO consolidado_modelagem
        (id_pca_ajuste, id_dim_municipio, ano_referencia, taxa_violencia, {_lista})
    SELECT :id_ajuste, m.id_dim_municipio, :ano, t.taxa_violencia, {_lista}
    FROM _carga_escores AS t
    JOIN dim_municipios AS m ON m.cod_ibge = t.cod_ibge
    ON CONFLICT (id_pca_ajuste, ano_referencia, id_dim_municipio) DO UPDATE SET {_atualiza}
    WHERE ({_antes}) IS DISTINCT FROM ({_depois})
"""


def ler_escores_legado() -> pl.DataFrame:
    """Os 282 municípios do TCC: código IBGE, taxa de MVI de 2010 e os 5 fatores (f64)."""
    return (
        pl.scan_parquet(ARQUIVO)
        .rename(str.lower)
        .select(
            pl.col("cod").cast(pl.Int32).alias("cod_ibge"),
            pl.col("taxa_violencia").cast(pl.Float64),
            *(pl.col(coluna).cast(pl.Float64) for coluna in COLUNAS_FATORES),
        )
        .collect()
    )


async def carregar_fatores_legado() -> None:
    escores = await asyncio.to_thread(ler_escores_legado)
    async with AsyncSessionLocal() as sessao:
        await iniciar_carga(sessao)
        id_ajuste = (
            await sessao.execute(
                text(SQL_AJUSTE),
                {
                    "cod": COD_AJUSTE,
                    "ano": ANO,
                    "pop_minima": POP_MINIMA_PADRAO,
                    "n_amostra": escores.height,
                    "descricao": DESCRICAO,
                },
            )
        ).scalar_one()

        await copiar_para_temporaria(sessao, escores, "_carga_escores", TIPOS_ESCORES)
        ausentes = (await sessao.execute(text(SQL_MUNICIPIOS_AUSENTES))).scalar_one()
        if ausentes:
            raise ErroDeCarga(
                f"{ausentes} municípios dos escores não estão em dim_municipios. "
                "Rode antes: python -m novos_fatores_violencia.etl.carregar --fonte censo_2010"
            )
        resultado = await sessao.execute(text(SQL_ESCORES), {"id_ajuste": id_ajuste, "ano": ANO})
        n_escores = int(getattr(resultado, "rowcount", 0) or 0)
        await sessao.commit()

    logger.info(
        "Ajuste %s: %d municípios (%d inseridos ou alterados).",
        COD_AJUSTE,
        escores.height,
        n_escores,
    )


async def main() -> None:
    try:
        await carregar_fatores_legado()
    finally:
        await engine.dispose()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except ErroDeCarga as erro:
        raise SystemExit(f"Carga interrompida: {erro}") from None

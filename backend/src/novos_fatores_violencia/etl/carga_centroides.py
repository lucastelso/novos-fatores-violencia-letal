"""
Grava o centroide de cada município em `dim_municipios` (latitude e longitude).

    uv run python -m novos_fatores_violencia.etl.carga_centroides

Lê `dados_legado/centroides_municipios_ibge.parquet` (centroides da malha municipal do
IBGE, baixados uma vez por `backend/scripts/baixar_centroides_ibge_manual.py`) e
atualiza os municípios já cadastrados; não cria município novo (isso é papel das fontes
de `etl.carregar`). Códigos do banco sem malha vigente ficam sem coordenada, e o I de
Moran não é calculado para amostras que os contenham.

Pressupõe a migração `0007` e os municípios carregados. Idempotente: só regrava o que
mudou.
"""

import asyncio
from typing import Final

import polars as pl
from sqlalchemy import text

from novos_fatores_violencia.core.database import AsyncSessionLocal, engine
from novos_fatores_violencia.core.logger import logger
from novos_fatores_violencia.etl.carregar import ErroDeCarga, iniciar_carga
from novos_fatores_violencia.etl.copia import copiar_para_temporaria
from novos_fatores_violencia.etl.fontes import DADOS_LEGADO

ARQUIVO: Final = DADOS_LEGADO / "centroides_municipios_ibge.parquet"

TIPOS_CENTROIDES: Final = {
    "cod_ibge": "integer",
    "latitude": "double precision",
    "longitude": "double precision",
}

SQL_ATUALIZA = """
    UPDATE dim_municipios AS m
    SET latitude = t.latitude, longitude = t.longitude
    FROM _carga_centroides AS t
    WHERE m.cod_ibge = t.cod_ibge
        AND (m.latitude, m.longitude) IS DISTINCT FROM (t.latitude, t.longitude)
"""

SQL_RESUMO = """
    SELECT
        (SELECT count(*) FROM dim_municipios) AS municipios,
        (SELECT count(*) FROM dim_municipios WHERE latitude IS NULL) AS sem_centroide,
        (SELECT count(*)
         FROM _carga_centroides AS t
         LEFT JOIN dim_municipios AS m ON m.cod_ibge = t.cod_ibge
         WHERE m.id_dim_municipio IS NULL) AS centroides_sem_municipio
"""


def ler_centroides() -> pl.DataFrame:
    return (
        pl.scan_parquet(ARQUIVO)
        .select(
            pl.col("cod_ibge").cast(pl.Int32),
            pl.col("latitude").cast(pl.Float64),
            pl.col("longitude").cast(pl.Float64),
        )
        .collect()
    )


async def carregar_centroides() -> None:
    centroides = await asyncio.to_thread(ler_centroides)
    async with AsyncSessionLocal() as sessao:
        await iniciar_carga(sessao)
        await copiar_para_temporaria(sessao, centroides, "_carga_centroides", TIPOS_CENTROIDES)
        resultado = await sessao.execute(text(SQL_ATUALIZA))
        n_alterados = int(getattr(resultado, "rowcount", 0) or 0)
        resumo = (await sessao.execute(text(SQL_RESUMO))).one()
        if resumo.municipios == 0:
            raise ErroDeCarga(
                "dim_municipios está vazia. Rode antes: "
                "python -m novos_fatores_violencia.etl.carregar --fonte censo_2010"
            )
        await sessao.commit()

    logger.info(
        "Centroides: %d no arquivo, %d municípios alterados; %d de %d municípios do banco "
        "sem centroide; %d centroides sem município no banco.",
        centroides.height,
        n_alterados,
        resumo.sem_centroide,
        resumo.municipios,
        resumo.centroides_sem_municipio,
    )


async def main() -> None:
    try:
        await carregar_centroides()
    finally:
        await engine.dispose()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except ErroDeCarga as erro:
        raise SystemExit(f"Carga interrompida: {erro}") from None

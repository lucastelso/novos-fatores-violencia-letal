import asyncio
import polars as pl
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from pathlib import Path

from novos_fatores_violencia.core.logger import logger
from novos_fatores_violencia.core.database import engine, AsyncSessionLocal
from novos_fatores_violencia.database.indicadores import (
    ConsolidadoModelagem, DimensaoMunicipios
)

renames = {
    'TAXA_VIOLENCIA': 'taxa_violencia',
    'FATOR_POPULACAO': 'fator_populacao',
    "FATOR_INFRAESTRUTURA": 'fator_infraestrutura',
    "FATOR_EDUCACAO": 'fator_educacao',
    "FATOR_POBREZA_DESIGUALDADE": "fator_pobreza_desigualdade",
    "FATOR_EMPREGO": "fator_emprego",
    "REGIAO": 'regiao',
    'UF': 'uf',
    'COD': 'cod_municipio'
}

def tratar_tabela(df_sujo: pl.DataFrame, renames_dict: dict) -> pl.DataFrame:
    """
    Síncrona: Aplica conversões do Polars na CPU.
    Injeta o ano_referencia e alinha a tipagem da FK.
    """
    return (
        df_sujo
        .rename(renames_dict)
        .with_columns([
            pl.lit(2010).cast(pl.Int16).alias('ano_referencia'),
            pl.col('cod_municipio').cast(pl.Int32)
        ])
    )

async def consolidar_tabela(df_limpo: pl.DataFrame) -> pl.DataFrame:
    """
    Assíncrona: Busca as chaves estrangeiras no banco e cruza (Inner Join).
    """
    async with AsyncSessionLocal() as session:
        query_mun = await session.execute(
            select(DimensaoMunicipios.id_dim_municipio, DimensaoMunicipios.cod_ibge)
        )
        map_mun = pl.DataFrame(
            query_mun.fetchall(), 
            schema=["id_dim_municipio", "cod_municipio"],
            orient="row"
        ).with_columns(pl.col("cod_municipio").cast(pl.Int32))

    return df_limpo.join(map_mun, on='cod_municipio', how='inner').drop(
        ['uf', 'regiao', 'cod_municipio']
    )

async def inserir_dados(df_consolidado: pl.DataFrame):
    """
    Insere os dados convertendo o Polars para lista de dicionários.
    """
    stmt = pg_insert(ConsolidadoModelagem).on_conflict_do_nothing(
        index_elements=['ano_referencia', 'id_dim_municipio']
    )
    
    logger.info(f"Gravando {len(df_consolidado)} registros na ConsolidadoModelagem via loteamento...")
    
    dados_dict = df_consolidado.to_dicts()
    
    chunk_size = 1000
    for i in range(0, len(dados_dict), chunk_size):
        lote = dados_dict[i : i + chunk_size]
        
        async with AsyncSessionLocal() as session:
            await session.execute(stmt, lote)
            await session.commit()
            
        logger.debug(f"Lote processado ({(i + len(lote))} / {len(dados_dict)}).")
            
    logger.info("Carga concluída com absoluto sucesso.")

async def main():
    # Garante que as tabelas existem antes de qualquer ação
    async with engine.begin() as conn:
        await conn.run_sync(ConsolidadoModelagem.metadata.create_all)

    caminho_parquet = Path(__file__).resolve().parent.parent / "dados_legado" / "fatores_pca.parquet"
    
    if not caminho_parquet.exists():
        logger.error(f"Arquivo não localizado no disco: {caminho_parquet}")
        return

    df_raw = pl.read_parquet(source=caminho_parquet)
    
    # Manipulação em Memória (Rápida, dispensa delegar para nova thread)
    df_tratado = tratar_tabela(df_raw, renames)
    
    # I/O com o Banco (Assíncrono no loop principal)
    df_consolidado = await consolidar_tabela(df_tratado)
    
    # Escrita
    await inserir_dados(df_consolidado)

if __name__ == '__main__':
    asyncio.run(main())
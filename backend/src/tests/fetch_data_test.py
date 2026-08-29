from novos_fatores_violencia.services.consulta_indicadores import IndicadoresBase
from novos_fatores_violencia.core.database import AsyncSessionLocal
import polars as pl
import asyncio


async def main():
    async with AsyncSessionLocal() as session:
        repo = IndicadoresBase(session)
        df = await repo.agregar_indicador(
            unidade_agrupamento='municipio',
            pop_minima=0
            )
        return print(df)

if __name__ == '__main__':
    asyncio.run(main())

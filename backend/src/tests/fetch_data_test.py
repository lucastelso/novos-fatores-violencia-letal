from novos_fatores_violencia.services.consulta_indicadores import IndicadoresBase
from novos_fatores_violencia.core.database import AsyncSessionLocal
import polars as pl
import asyncio


async def main():
    async with AsyncSessionLocal() as session:
        repo = IndicadoresBase(session)
        df = await repo.listar_dim_indicadores()
        return print(pl.DataFrame(df.get('dados')))

if __name__ == '__main__':
    asyncio.run(main())

from novos_fatores_violencia.services.consulta_indicadores import IndicadoresBase
from novos_fatores_violencia.core.database import AsyncSessionLocal
import polars as pl
import asyncio


async def main():
    async with AsyncSessionLocal() as session:
        repo = IndicadoresBase(session)
        df = await repo.comparar_indicadores(
            indicador_1='Taxa de Violência Letal Urbana',
            indicador_2='Ensino Médio Completo (25+ anos)',
            unidade_agrupamento='municipio'
        )
        return print(df)

if __name__ == '__main__':
    asyncio.run(main())

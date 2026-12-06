"""
Caches das rotas da API (core/cache_async_lru.py).

Os dados só mudam por ETL, que roda por CLI: depois de uma carga, reinicie o backend.
O TTL é só uma rede de segurança. As chaves são montadas na rota, com todos os
parâmetros que mudam o resultado, e nunca incluem o repositório (que vive uma requisição).
"""

import polars as pl

from novos_fatores_violencia.core.cache_async_lru import AsyncLRUCache

SEIS_HORAS_S = 6 * 3600.0


def _tamanho_dataframe(df: pl.DataFrame) -> int:
    return int(df.estimated_size())


# DataFrames das consultas do dashboard (o maior, agregar-indicador por município, tem
# cerca de 12 mil linhas)
CACHE_DASHBOARD = AsyncLRUCache(
    maxsize=256, ttl=SEIS_HORAS_S, max_bytes=64 * 1024 * 1024, medir=_tamanho_dataframe
)

# Resultados dos modelos (dicts de algumas dezenas de kB, determinísticos por payload)
CACHE_MODELOS = AsyncLRUCache(maxsize=64, ttl=SEIS_HORAS_S)

CACHES = (CACHE_DASHBOARD, CACHE_MODELOS)

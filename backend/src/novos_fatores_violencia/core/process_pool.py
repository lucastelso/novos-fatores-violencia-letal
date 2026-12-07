"""
Pool de processos único da aplicação, para trabalho CPU-bound (regressões, PCA, random
forest).

O lifespan do main.py cria e encerra o pool; quem precisa dele chama obter_pool()
a cada uso, porque o pool é recriado se um worker morrer (por exemplo, uma biblioteca
nativa derrubando o processo ou o OOM-killer).
NUNCA guarde a referência do pool em outro módulo: ela ficaria velha após a recriação.

Os workers nascem do forkserver, e não de um fork() do processo da API: o fork
copia o processo com as threads de bibliotecas nativas no estado em que estavam
(OpenMP do scikit-learn, Polars), e um worker criado depois de o processo principal
usar o OpenMP trava no primeiro uso. O forkserver é um processo limpo, e as
funções despachadas são importadas pelo nome do módulo (funções puras dos workers).
Cada worker roda limitar_threads_blas ao nascer (uma thread de BLAS por worker).

Exceção planejada (Fase 4 do roadmap): o MixedModels.jl terá um pool próprio de 1 worker,
também definido neste módulo.
"""

import asyncio
import multiprocessing
import os
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool

from novos_fatores_violencia.core.config import settings
from novos_fatores_violencia.core.logger import logger
from novos_fatores_violencia.workers import limitar_threads_blas

# Teto do dimensionamento automático (sem MAX_WORKERS_ML no .env)
LIMITE_PADRAO_WORKERS = 4


def calcular_workers_ml(configurado: int | None, cpus_disponiveis: int) -> int:
    """
    MAX_WORKERS_ML, se configurado. Senão, as CPUs disponíveis menos uma (reservada
    ao event loop), entre 1 e LIMITE_PADRAO_WORKERS.
    """
    if configurado is not None:
        return configurado
    return max(1, min(cpus_disponiveis - 1, LIMITE_PADRAO_WORKERS))


# sched_getaffinity respeita o cpuset do container, mas não a cota (--cpus): em
# produção, defina MAX_WORKERS_ML de acordo com a cota
MAX_WORKERS = calcular_workers_ml(settings.MAX_WORKERS_ML, len(os.sched_getaffinity(0)))

_CONTEXTO = multiprocessing.get_context("forkserver")
# Importados uma vez no forkserver (só import, sem rodar nada): cada worker já nasce
# com eles. Todo módulo de workers deve constar aqui. "__main__" é o padrão do Python.
MODULOS_DOS_WORKERS = [
    "novos_fatores_violencia.workers.regressao_workers",
    "novos_fatores_violencia.workers.pca_workers",
    "novos_fatores_violencia.workers.validacao_workers",
    "novos_fatores_violencia.workers.random_forest_workers",
    "novos_fatores_violencia.workers.selecao_workers",
]
_CONTEXTO.set_forkserver_preload(["__main__", *MODULOS_DOS_WORKERS])

_pool: ProcessPoolExecutor | None = None


def _novo_pool() -> ProcessPoolExecutor:
    return ProcessPoolExecutor(
        max_workers=MAX_WORKERS, mp_context=_CONTEXTO, initializer=limitar_threads_blas
    )


def iniciar_pool() -> ProcessPoolExecutor:
    global _pool
    _pool = _novo_pool()
    return _pool


def obter_pool() -> ProcessPoolExecutor:
    if _pool is None:
        raise RuntimeError("Pool de processos não iniciado (lifespan).")
    return _pool


def encerrar_pool() -> None:
    global _pool
    if _pool is not None:
        # Descarta o que ainda está na fila; espera só o que já roda
        _pool.shutdown(wait=True, cancel_futures=True)
        _pool = None


def reiniciar_pool_quebrado(pool_quebrado: ProcessPoolExecutor) -> None:
    """Troca o pool por um novo, se ninguém o trocou depois que este quebrou."""
    global _pool
    if _pool is pool_quebrado:
        logger.critical("Pool de processos quebrado (um worker morreu). Recriando.")
        _pool = _novo_pool()
        pool_quebrado.shutdown(wait=False, cancel_futures=True)


async def executar_no_pool[T](funcao: Callable[..., T], *args: object) -> T:
    """Executa uma função pura num worker; se o pool quebrar, recria e relança."""
    pool = obter_pool()
    loop = asyncio.get_running_loop()
    try:
        return await loop.run_in_executor(pool, funcao, *args)
    except BrokenProcessPool:
        reiniciar_pool_quebrado(pool)
        raise

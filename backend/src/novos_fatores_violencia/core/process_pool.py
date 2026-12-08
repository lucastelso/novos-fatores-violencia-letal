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

Exceção (única) ao pool único: o MixedModels.jl roda num pool próprio de 1 worker (fim
deste módulo). O Julia não pode entrar no pool comum: ele é carregado uma vez por processo
(o initializer leva ~15 s e o worker fica com algumas centenas de MB), não convive com
outras threads chamando o juliacall e precisa de um semáforo próprio, de uma vaga.
"""

import asyncio
import multiprocessing
import os
from collections.abc import Callable
from concurrent.futures import Future, ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool

from novos_fatores_violencia.core.config import settings
from novos_fatores_violencia.core.logger import logger
from novos_fatores_violencia.workers import limitar_threads_blas
from novos_fatores_violencia.workers.multinivel_workers import (
    inicializar_worker_julia,
    worker_aquecer_julia,
)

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
    # Só Python no import (o Julia é carregado pelo initializer do pool Julia)
    "novos_fatores_violencia.workers.multinivel_workers",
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


# ==============================================================================
# POOL JULIA (exceção documentada no topo): 1 worker, Julia carregado no initializer
# ==============================================================================

MAX_WORKERS_JULIA = 1

_pool_julia: ProcessPoolExecutor | None = None


def _novo_pool_julia() -> ProcessPoolExecutor:
    # Mesmo forkserver do pool comum: o Julia só é carregado depois do fork, no initializer
    return ProcessPoolExecutor(
        max_workers=MAX_WORKERS_JULIA, mp_context=_CONTEXTO, initializer=inicializar_worker_julia
    )


def iniciar_pool_julia(aquecer: bool = True) -> ProcessPoolExecutor:
    """
    Cria o pool Julia. Com `aquecer`, despacha uma tarefa vazia para o worker nascer e
    rodar o initializer (carga do Julia e compilação) já na subida da API, e não na
    primeira requisição; sem Julia no ambiente, só registra o erro.
    """
    global _pool_julia
    _pool_julia = _novo_pool_julia()
    if aquecer:
        _pool_julia.submit(worker_aquecer_julia).add_done_callback(_registrar_aquecimento)
    return _pool_julia


def _registrar_aquecimento(tarefa: "Future[dict[str, str]]") -> None:
    if tarefa.cancelled():
        return
    erro = tarefa.exception()
    if erro is None:
        logger.info(f"Worker Julia pronto: {tarefa.result()}.")
    else:
        logger.error(f"Worker Julia indisponível ({type(erro).__name__}).")


def obter_pool_julia() -> ProcessPoolExecutor:
    if _pool_julia is None:
        raise RuntimeError("Pool Julia não iniciado (lifespan).")
    return _pool_julia


def encerrar_pool_julia() -> None:
    global _pool_julia
    if _pool_julia is not None:
        _pool_julia.shutdown(wait=True, cancel_futures=True)
        _pool_julia = None


def reiniciar_pool_julia_quebrado(pool_quebrado: ProcessPoolExecutor) -> None:
    """Troca o pool Julia por um novo (sem aquecer), se ninguém o trocou antes."""
    global _pool_julia
    if _pool_julia is pool_quebrado:
        logger.critical("Pool Julia quebrado (o worker morreu ou o Julia não carregou).")
        _pool_julia = _novo_pool_julia()
        pool_quebrado.shutdown(wait=False, cancel_futures=True)


async def executar_no_pool_julia[T](funcao: Callable[..., T], *args: object) -> T:
    """Como executar_no_pool, no worker Julia; se o pool quebrar, recria e relança."""
    pool = obter_pool_julia()
    loop = asyncio.get_running_loop()
    try:
        return await loop.run_in_executor(pool, funcao, *args)
    except BrokenProcessPool:
        reiniciar_pool_julia_quebrado(pool)
        raise

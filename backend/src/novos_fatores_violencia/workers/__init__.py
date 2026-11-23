"""
Workers CPU-bound: rodam em processo isolado (pool de core/process_pool.py).

CONTRATO de um worker (não negociável):
- função PURA: sem async, sem acesso ao BD, sem I/O de rede, sem estado global;
- argumentos e retorno picklable e enxutos (numpy, listas, dicts, floats), porque cruzam
  o IPC; não passar pl.DataFrame;
- não importar core/database, core/repository nem services;
- memória é escassa: evitar cópias desnecessárias de matrizes/listas grandes;
- o módulo precisa constar em MODULOS_DOS_WORKERS (core/process_pool.py).

Despacho (no service, nunca no router):
    resultado = await executar_no_pool(funcao, *args)
A rota que despacha trabalho pesado depende de `check_thread_capacity`.
"""

import os

from threadpoolctl import threadpool_limits


def limitar_threads_blas() -> None:
    """
    Initializer do pool: uma thread de BLAS/OpenMP por worker, para que N workers não
    disputem N × CPUs threads de álgebra linear (o paralelismo é do pool). As variáveis
    de ambiente valem para bibliotecas carregadas depois; threadpool_limits, para as já
    carregadas (numpy e scipy, pré-importados no forkserver).

    Fica aqui, e não em core/, para o worker não precisar importar core.config.
    """
    for variavel in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[variavel] = "1"
    threadpool_limits(limits=1)

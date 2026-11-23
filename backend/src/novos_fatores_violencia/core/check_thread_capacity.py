import asyncio
from collections.abc import AsyncGenerator

from fastapi import HTTPException, Request, status

from novos_fatores_violencia.core.logger import logger


async def check_thread_capacity(request: Request) -> AsyncGenerator[None, None]:
    """
    Controla a concorrência do trabalho pesado (CPU-bound, no pool de processos):
    segura uma vaga do semáforo `app.state.ml_semaphore` durante a requisição. Sem
    vaga em 0,5 s, responde 429 em vez de empilhar requisições.

    Não injeta o pool: o despacho é por executar_no_pool, que pega o pool atual a
    cada uso (ele é recriado se um worker morrer).

    O semáforo é criado no lifespan do main.py, com uma vaga por worker do pool.
    Uso na rota: `_vaga: None = Depends(check_thread_capacity)`.
    """
    semaphore: asyncio.Semaphore = request.app.state.ml_semaphore

    try:
        await asyncio.wait_for(semaphore.acquire(), timeout=0.5)
        logger.debug("Vaga de processamento adquirida com sucesso.")
    except TimeoutError:
        logger.warning(
            "Capacidade máxima atingida. Timeout de 0.5s estourado. "
            "Rejeitando requisição (HTTP 429)."
        )
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="O motor estatístico está na capacidade máxima. Tente novamente em instantes.",
        ) from None

    try:
        yield
    finally:
        semaphore.release()
        logger.debug("Vaga de processamento liberada pelo semáforo.")

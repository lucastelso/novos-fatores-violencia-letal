import asyncio
from collections.abc import AsyncGenerator, AsyncIterator
from contextlib import asynccontextmanager

from fastapi import HTTPException, Request, status

from novos_fatores_violencia.core.logger import logger


@asynccontextmanager
async def segurar_vaga(semaphore: asyncio.Semaphore, nome: str) -> AsyncIterator[None]:
    """
    Segura uma vaga do semáforo durante o bloco; sem vaga em 0,5 s, 429. As dependências
    abaixo a usam; uma rota que só às vezes precisa do pool Julia a usa direto (ex.: a
    comparação de modelos com o multinível).
    """
    try:
        await asyncio.wait_for(semaphore.acquire(), timeout=0.5)
        logger.debug(f"Vaga de processamento ({nome}) adquirida com sucesso.")
    except TimeoutError:
        logger.warning(
            f"Capacidade máxima atingida ({nome}). Timeout de 0.5s estourado. "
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
        logger.debug(f"Vaga de processamento ({nome}) liberada pelo semáforo.")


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
    async with segurar_vaga(request.app.state.ml_semaphore, "pool comum"):
        yield


async def check_julia_capacity(request: Request) -> AsyncGenerator[None, None]:
    """
    Como check_thread_capacity, para as rotas que despacham ao pool Julia
    (executar_no_pool_julia): semáforo `app.state.julia_semaphore`, de uma vaga.
    """
    async with segurar_vaga(request.app.state.julia_semaphore, "Julia"):
        yield

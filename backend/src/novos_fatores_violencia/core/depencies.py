import asyncio
from typing import AsyncGenerator
from concurrent.futures import ProcessPoolExecutor
from fastapi import Request, status, HTTPException
from novos_fatores_violencia.core.logger import logger

async def check_ml_capacity(request: Request) -> AsyncGenerator[None, None]:
    """
    Controla o fluxo. Serve tanto para o ProcessPool (OLS) 
    quanto para o ThreadPool (Julia). Não devolve nada, apenas libera a catraca.
    """
    semaphore = request.app.state.ml_semaphore

    try:
        await asyncio.wait_for(semaphore.acquire(), timeout=2.0) 
        logger.debug("Vaga de processamento físico (ML) adquirida no semáforo.")
        
    except asyncio.TimeoutError:
        logger.warning(
            "Capacidade máxima de ML atingida. Timeout do semáforo estourado. "
            "Rejeitando novas requisições."
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="O motor estatístico está processando matrizes sob carga máxima. Tente novamente em instantes."
        )
    
    try:
        
        yield 
        
    finally:
        semaphore.release()
        logger.debug("Vaga de processamento físico liberada e devolvida ao Pool.")


def get_process_pool(request: Request) -> ProcessPoolExecutor:
    """
    Apenas coleta o ProcessPool do estado da aplicação e o entrega para a rota.
    """
    return request.app.state.process_pool
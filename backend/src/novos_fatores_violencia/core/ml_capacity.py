import asyncio
from typing import AsyncGenerator
from concurrent.futures import ProcessPoolExecutor
from fastapi import Request, status, HTTPException
from novos_fatores_violencia.core.logger import logger

async def check_ml_capacity(request: Request) -> AsyncGenerator[ProcessPoolExecutor, None]:
    """
    Controlador de tráfego (Dependency Injector) para endpoints de Machine Learning.
    Implementa o padrão Fail-Fast na porta da API para evitar OOM e gargalos de IPC.
    """
    semaphore = request.app.state.ml_semaphore
    pool = request.app.state.process_pool

    try:
        await asyncio.wait_for(semaphore.acquire(), timeout=2.0) # mais de dois segundo: 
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
        # Injeta a referência isolada do Pool na rota HTTP
        yield pool
        
    finally:
        # Cláusula finally garante que a vaga volte para o semáforo mesmo se 
        # a função de Machine Learning falhar e levantar uma Exceção de domínio.
        semaphore.release()
        logger.debug("Vaga de processamento físico liberada e devolvida ao Pool.")
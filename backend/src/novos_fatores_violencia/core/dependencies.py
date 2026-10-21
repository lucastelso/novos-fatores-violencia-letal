import asyncio
from collections.abc import AsyncGenerator
from concurrent.futures import ProcessPoolExecutor
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from novos_fatores_violencia.core.database import get_db
from novos_fatores_violencia.core.logger import logger
from novos_fatores_violencia.services.consulta_indicadores import IndicadoresBase


async def check_ml_capacity(request: Request) -> AsyncGenerator[None, None]:
    """
    Controla o fluxo das rotas de ML: cada requisição ocupa uma vaga enquanto
    sua tarefa roda no ProcessPool. Não devolve nada, apenas libera a catraca.
    """
    semaphore = request.app.state.ml_semaphore

    try:
        await asyncio.wait_for(semaphore.acquire(), timeout=2.0) 
        logger.debug("Vaga de processamento físico (ML) adquirida no semáforo.")
        
    except TimeoutError:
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
    pool: ProcessPoolExecutor = request.app.state.process_pool
    return pool


def get_indicadores_repo(session: Annotated[AsyncSession, Depends(get_db)]) -> IndicadoresBase:
    """
    Entrega o repositório de indicadores ligado à sessão da requisição.
    """
    return IndicadoresBase(session)


ProcessPoolDep = Annotated[ProcessPoolExecutor, Depends(get_process_pool)]
IndicadoresRepoDep = Annotated[IndicadoresBase, Depends(get_indicadores_repo)]
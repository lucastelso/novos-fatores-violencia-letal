from typing import Any, Dict
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from novos_fatores_violencia.core.ml_capacity import check_ml_capacity  
from novos_fatores_violencia.services.consulta_indicadores import IndicadoresBase
from novos_fatores_violencia.core.database import get_db 

router = APIRouter(
    prefix='/dashboard', 
    tags=['Dashboard']
    )

@router.get("/lista-indicadores", summary="Lista os indicadores disponíveis para consulta no dashboard")
async def get_lista_indicadores(
    session: AsyncSession = Depends(get_db)
):
    """
    Endpoint para listar os indicadores disponíveis para consulta no dashboard.
    """
    try:
        repo = IndicadoresBase(session)

        df = await repo.listar_dim_indicadores()

        return {
            "status": "sucesso",
            "dados": df.to_dicts()
            } 
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao listar indicadores: {str(e)}"
        )
    
@router.get("/agregar_indicador", summary="Coleta todos os indicadores segundo uma unidade de agrupamento")
async def get_agregar_indicador(
    unidade_agrupamento: str = Query("municipio", description="Unidade de agrupamento (ex: UF, Região, etc.)"),
    pop_minima: int = Query(100_000, description="População mínima para inclusão no resultado"),
    ano: int = Query(2010, description="Ano de referência para os indicadores"),
    session: AsyncSession = Depends(get_db)
):
    """
    Endpoint para agregar os indicadores segundo uma 
    unidade de agrupamento (ex: UF, Região, etc.).
    """
    try:
        repo = IndicadoresBase(session)

        df = await repo.agregar_indicador(unidade_agrupamento, pop_minima, ano)

        return {
            "status": "sucesso",
            "dados": df.to_dicts()
            } 
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao agregar indicador: {str(e)}"
        )
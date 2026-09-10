from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from novos_fatores_violencia.core.ml_capacity import check_ml_capacity  
from novos_fatores_violencia.services.consulta_indicadores import IndicadoresBase
from novos_fatores_violencia.core.database import get_db 

router = APIRouter(
    prefix='/dashboard', 
    tags=['Dashboard']
    )


@router.get("/lista-indicadores", summary="Lista os indicadores disponíveis para consulta no dashboard")
async def lista_indicadores(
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

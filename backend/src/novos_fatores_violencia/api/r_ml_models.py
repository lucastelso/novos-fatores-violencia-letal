from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Literal
from concurrent.futures import ProcessPoolExecutor

from novos_fatores_violencia.core.database import get_db
from novos_fatores_violencia.core.dependencies import check_ml_capacity, get_process_pool
from novos_fatores_violencia.services.linear_models_service import LinearModelService
from novos_fatores_violencia.services.consulta_indicadores import IndicadoresBase

router = APIRouter(prefix="/ml", tags=["Estatística Avançada"])

# Schema de Entrada 
class OLSPayloadRequest(BaseModel):
    ano_referencia: int = 2010
    features_x: List[str] = [
        "fator_educacao", 
        "fator_infraestrutura", 
        "fator_pobreza_desigualdade", 
        "fator_emprego", 
        "fator_populacao"
    ]
    transformation: Literal['boxcox', 'log10', 'ln', 'nenhuma'] = 'boxcox'
    cov_type: Literal['nonrobust', 'HC0', 'HC1', 'HC2', 'HC3'] = 'HC3'
    test_norm: Literal['shapiro-wilk', 'shapiro-francia', 'nenhum'] = 'shapiro-francia'


# A "catraca" (check_ml_capacity) entra aqui no decorator da rota:
@router.post("/regressao-linear", dependencies=[Depends(check_ml_capacity)])
async def rodar_regressao_linear(
    payload: OLSPayloadRequest,
    session: AsyncSession = Depends(get_db),
    process_pool: ProcessPoolExecutor = Depends(get_process_pool) 
):
    """
    Roda um modelo de regressão linear OLS robusto utilizando 
    processamento em background multi-core via ProcessPool.
    """
    db_repo = IndicadoresBase(session)
    servico = LinearModelService(db_repo=db_repo, process_pool=process_pool)
    
    dados = await servico.get_resultado_regressao(
        ano_referencia=payload.ano_referencia,
        features_x=payload.features_x,
        transformacao=payload.transformation,
        cov_type=payload.cov_type,
        test_norm=payload.test_norm
    )
    
    return {
        "status": "sucesso",
        "dados": dados
    }
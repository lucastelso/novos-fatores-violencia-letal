from typing import Any

from fastapi import APIRouter, Depends

from novos_fatores_violencia.core.dependencies import (
    IndicadoresRepoDep,
    ProcessPoolDep,
    check_ml_capacity,
)
from novos_fatores_violencia.schemas.schema_ml import OLSPayloadRequest
from novos_fatores_violencia.services.linear_models_service import LinearModelService

router = APIRouter(prefix="/ml", tags=["Estatística Avançada"])


@router.post("/regressao-linear", dependencies=[Depends(check_ml_capacity)])
async def rodar_regressao_linear(
    payload: OLSPayloadRequest,
    repo: IndicadoresRepoDep,
    process_pool: ProcessPoolDep,
) -> dict[str, Any]:
    servico = LinearModelService(db_repo=repo, process_pool=process_pool)
    dados = await servico.get_resultado_regressao(
        ano_referencia=payload.ano_referencia,
        features_x=payload.features_x,
        transformacao=payload.transformation,
        cov_type=payload.cov_type,
        test_norm=payload.test_norm,
    )
    return {"status": "sucesso", "dados": dados}

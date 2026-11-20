from typing import Any, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from novos_fatores_violencia.core.check_thread_capacity import check_thread_capacity
from novos_fatores_violencia.core.database import get_db
from novos_fatores_violencia.core.erros_http import com_erros_http
from novos_fatores_violencia.services.consulta_indicadores import IndicadoresBase
from novos_fatores_violencia.services.linear_models_service import LinearModelService

router = APIRouter(prefix="/ml", tags=["Estatística Avançada"])


# Schema de Entrada
class OLSPayloadRequest(BaseModel):
    ano_referencia: int = 2010
    features_x: list[str] = [
        "fator_educacao",
        "fator_infraestrutura",
        "fator_pobreza_desigualdade",
        "fator_emprego",
        "fator_populacao",
    ]
    transformation: Literal["boxcox", "log10", "ln", "nenhuma"] = "boxcox"
    cov_type: Literal["nonrobust", "HC0", "HC1", "HC2", "HC3"] = "HC3"
    test_norm: Literal["shapiro-wilk", "shapiro-francia", "nenhum"] = "shapiro-francia"


@router.post("/regressao-linear")
async def rodar_regressao_linear(
    payload: OLSPayloadRequest,
    session: AsyncSession = Depends(get_db),
    _vaga: None = Depends(check_thread_capacity),
) -> dict[str, Any]:
    """
    Roda um modelo de regressão linear OLS robusto num worker do pool de processos.
    """
    servico = LinearModelService(db_repo=IndicadoresBase(session))

    dados = await com_erros_http(
        servico.get_resultado_regressao(
            ano_referencia=payload.ano_referencia,
            features_x=payload.features_x,
            transformacao=payload.transformation,
            cov_type=payload.cov_type,
            test_norm=payload.test_norm,
        )
    )

    return {"status": "sucesso", "dados": dados}

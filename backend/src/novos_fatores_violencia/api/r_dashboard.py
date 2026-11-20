from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from novos_fatores_violencia.core.database import get_db
from novos_fatores_violencia.core.erros_http import com_erros_http
from novos_fatores_violencia.schemas.schema_dashboard import (
    AgregarIndicador,
    APIResponse,
    CompararIndicadores,
    EstatisticasIndicador,
    ListaIndicadores,
)
from novos_fatores_violencia.services.consulta_indicadores import IndicadoresBase

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get(
    "/lista-indicadores",
    summary="Lista os indicadores disponíveis para consulta no dashboard",
    response_model=APIResponse[ListaIndicadores],
)
async def get_lista_indicadores(
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Lista os indicadores disponíveis para consulta no dashboard."""
    repo = IndicadoresBase(session)
    return await com_erros_http(repo.listar_dim_indicadores())


@router.get(
    "/agregar-indicador",
    summary="Coleta todos os indicadores segundo uma unidade de agrupamento",
    response_model=APIResponse[AgregarIndicador],
)
async def get_agregar_indicador(
    unidade_agrupamento: IndicadoresBase.UNIDADES_AGRUPAMENTO = Query(
        "municipio", description="Unidade de agrupamento (ex: UF, Região, etc.)"
    ),
    pop_minima: int = Query(100_000, description="População mínima para inclusão no resultado"),
    ano: int = Query(2010, description="Ano de referência para os indicadores"),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Agrega os indicadores segundo uma unidade de agrupamento (UF, Região etc.)."""
    repo = IndicadoresBase(session)
    return await com_erros_http(repo.agregar_indicador(unidade_agrupamento, pop_minima, ano))


@router.get(
    "/comparar-indicadores",
    summary="Compara dois indicadores segundo uma unidade de agrupamento",
    response_model=APIResponse[CompararIndicadores],
)
async def get_comparar_indicadores(
    indicador1: str = Query(..., description="Código do primeiro indicador"),
    indicador2: str = Query(..., description="Código do segundo indicador"),
    unidade_agrupamento: IndicadoresBase.UNIDADES_AGRUPAMENTO = Query(
        "municipio", description="Unidade de agrupamento (ex: UF, Região, etc.)"
    ),
    ano: int = Query(2010, description="Ano de referência para os indicadores"),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Compara dois indicadores segundo uma unidade de agrupamento (UF, Região etc.)."""
    repo = IndicadoresBase(session)
    return await com_erros_http(
        repo.comparar_indicadores(indicador1, indicador2, unidade_agrupamento, ano)
    )


@router.get(
    "/estatisticas-indicador",
    summary="Estatisticas gerais dos indicadores segundo unidade de agrupamento",
    response_model=APIResponse[EstatisticasIndicador],
)
async def get_estatisticas_indicador(
    indicador: str = Query(
        "taxa_violencia_letal", description="Código do indicador para estatísticas"
    ),
    unidade_agrupamento: str = Query(
        "uf", description="Unidade de agrupamento (ex: UF, Região, etc.)"
    ),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Estatísticas descritivas de um indicador por unidade de agrupamento."""
    repo = IndicadoresBase(session)
    return await com_erros_http(repo.estatisticas_indicador(indicador, unidade_agrupamento))

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Query

from novos_fatores_violencia.core.dependencies import IndicadoresRepoDep
from novos_fatores_violencia.schemas.schema_dashboard import (
    AgregarIndicador,
    APIResponse,
    CompararIndicadores,
    EstatisticasIndicador,
    ListaIndicadores,
)
from novos_fatores_violencia.services.consulta_indicadores import UnidadeAgrupamento

router = APIRouter(
    prefix='/dashboard',
    tags=['Dashboard']
)

# Parâmetros compartilhados entre as rotas
Ano = Annotated[int, Query(ge=2000, le=2030, description="Ano de referência para os indicadores")]
Unidade = Annotated[
    UnidadeAgrupamento, Query(description="Unidade de agrupamento: municipio, uf ou regiao")
]


@router.get("/lista-indicadores",
        summary="Lista os indicadores disponíveis para consulta no dashboard",
        response_model=APIResponse[ListaIndicadores]
        )
async def get_lista_indicadores(repo: IndicadoresRepoDep) -> dict[str, Any]:
    """
    Endpoint para listar os indicadores disponíveis para consulta no dashboard.
    """
    df = await repo.listar_dim_indicadores()
    return {"status": "sucesso", "dados": df.to_dicts()}

@router.get("/agregar-indicador",
        summary="Coleta todos os indicadores segundo uma unidade de agrupamento",
        response_model=APIResponse[AgregarIndicador]
        )
async def get_agregar_indicador(
    repo: IndicadoresRepoDep,
    unidade_agrupamento: Unidade = "municipio",
    pop_minima: Annotated[
        int, Query(ge=0, description="População mínima para inclusão no resultado")
    ] = 100_000,
    ano: Ano = 2010,
) -> dict[str, Any]:
    """
    Endpoint para agregar os indicadores segundo uma
    unidade de agrupamento (ex: UF, Região, etc.).
    """
    df = await repo.agregar_indicador(
        unidade_agrupamento=unidade_agrupamento, pop_minima=pop_minima, ano=ano
    )
    return {"status": "sucesso", "dados": df.to_dicts()}

@router.get("/comparar-indicadores",
        summary="Compara dois indicadores segundo uma unidade de agrupamento",
        response_model=APIResponse[CompararIndicadores]
        )
async def get_comparar_indicadores(
    repo: IndicadoresRepoDep,
    indicador1: Annotated[str, Query(description="Código do primeiro indicador")],
    indicador2: Annotated[str, Query(description="Código do segundo indicador")],
    unidade_agrupamento: Unidade = "municipio",
    ano: Ano = 2010,
) -> dict[str, Any]:
    """
    Endpoint para comparar dois indicadores segundo uma
    unidade de agrupamento (ex: UF, Região, etc.).
    """
    df = await repo.comparar_indicadores(
        indicador_1=indicador1,
        indicador_2=indicador2,
        unidade_agrupamento=unidade_agrupamento,
        ano=ano,
    )
    return {"status": "sucesso", "dados": df.to_dicts()}

@router.get("/estatisticas-indicador",
            summary="Estatisticas gerais dos indicadores segundo unidade de agrupamento",
            response_model=APIResponse[EstatisticasIndicador]
            )
async def get_estatisticas_indicador(
    repo: IndicadoresRepoDep,
    indicador: Annotated[
        str, Query(description="Código do indicador para estatísticas")
    ] = "taxa_violencia",
    unidade_agrupamento: Annotated[
        Literal["uf", "regiao"], Query(description="Unidade de agrupamento: uf ou regiao")
    ] = "uf",
    ano: Ano = 2010,
) -> dict[str, Any]:
    """
    Endpoint para obter estatísticas gerais dos indicadores segundo uma
    unidade de agrupamento (ex: UF, Região, etc.).
    """
    df = await repo.estatisticas_indicador(
        indicador=indicador, unidade_agrupamento=unidade_agrupamento, ano=ano
    )
    return {"status": "sucesso", "dados": df.to_dicts()}

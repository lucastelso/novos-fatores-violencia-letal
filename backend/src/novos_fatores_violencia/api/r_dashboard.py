from typing import Annotated, Any, Literal

from fastapi import APIRouter, Query

from novos_fatores_violencia.api.cache_respostas import CACHE_DASHBOARD
from novos_fatores_violencia.api.dependencias import IndicadoresRepoDep
from novos_fatores_violencia.core.erros_http import com_erros_http
from novos_fatores_violencia.schemas.schema_dashboard import (
    AgregarIndicador,
    APIResponse,
    CompararIndicadores,
    EstatisticasIndicador,
    ListaIndicadores,
    ValorMunicipio,
)
from novos_fatores_violencia.services.consulta_indicadores import UnidadeAgrupamento

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

# Parâmetros compartilhados entre as rotas
Ano = Annotated[int, Query(ge=2000, le=2030, description="Ano de referência para os indicadores")]
Unidade = Annotated[
    UnidadeAgrupamento, Query(description="Unidade de agrupamento: municipio, uf ou regiao")
]
PopMinima = Annotated[
    int, Query(ge=0, description="População mínima para inclusão no resultado")
]


@router.get(
    "/lista-indicadores",
    summary="Lista os indicadores disponíveis para consulta no dashboard",
    response_model=APIResponse[ListaIndicadores],
)
async def get_lista_indicadores(repo: IndicadoresRepoDep) -> dict[str, Any]:
    """Lista os indicadores disponíveis para consulta no dashboard."""
    df = await com_erros_http(
        CACHE_DASHBOARD.obter(("lista_indicadores",), repo.listar_dim_indicadores)
    )
    return {"status": "sucesso", "dados": df.to_dicts()}


@router.get(
    "/agregar-indicador",
    summary="Coleta todos os indicadores segundo uma unidade de agrupamento",
    response_model=APIResponse[AgregarIndicador],
)
async def get_agregar_indicador(
    repo: IndicadoresRepoDep,
    unidade_agrupamento: Unidade = "municipio",
    pop_minima: PopMinima = 100_000,
    ano: Ano = 2010,
) -> dict[str, Any]:
    """Agrega os indicadores segundo uma unidade de agrupamento (município, UF ou região)."""
    df = await com_erros_http(
        CACHE_DASHBOARD.obter(
            ("agregar", unidade_agrupamento, pop_minima, ano),
            lambda: repo.agregar_indicador(
                unidade_agrupamento=unidade_agrupamento, pop_minima=pop_minima, ano=ano
            ),
        )
    )
    return {"status": "sucesso", "dados": df.to_dicts()}


@router.get(
    "/mapa-indicador",
    summary="Valor de um indicador em cada município (mapa coroplético)",
    response_model=APIResponse[ValorMunicipio],
)
async def get_mapa_indicador(
    repo: IndicadoresRepoDep,
    indicador: Annotated[str, Query(max_length=50, description="Código do indicador")] = "taxa_mvi",
    ano: Ano = 2010,
) -> dict[str, Any]:
    """
    Um indicador em todos os municípios com o dado no ano (código IBGE, valor e população
    do mesmo ano, se houver). Indicador fora de dim_indicadores responde 422.
    """
    df = await com_erros_http(
        CACHE_DASHBOARD.obter(
            ("mapa", indicador, ano),
            lambda: repo.mapa_indicador(indicador=indicador, ano=ano),
        )
    )
    return {"status": "sucesso", "dados": df.to_dicts()}


@router.get(
    "/comparar-indicadores",
    summary="Compara dois indicadores segundo uma unidade de agrupamento",
    response_model=APIResponse[CompararIndicadores],
)
async def get_comparar_indicadores(
    repo: IndicadoresRepoDep,
    indicador1: Annotated[
        str, Query(max_length=50, description="Código do primeiro indicador")
    ],
    indicador2: Annotated[
        str, Query(max_length=50, description="Código do segundo indicador")
    ],
    unidade_agrupamento: Unidade = "municipio",
    ano: Ano = 2010,
    pop_minima: PopMinima = 100_000,
    normalizacao: Annotated[
        Literal["nenhuma", "log", "zscore"],
        Query(description="Transformação dos dois indicadores: nenhuma, ln(x+1) ou escore z"),
    ] = "nenhuma",
) -> dict[str, Any]:
    """
    Compara dois indicadores segundo uma unidade de agrupamento (município, UF ou região).
    Indicador fora de dim_indicadores responde 422.
    """
    df = await com_erros_http(
        CACHE_DASHBOARD.obter(
            ("comparar", indicador1, indicador2, unidade_agrupamento, ano, pop_minima,
             normalizacao),
            lambda: repo.comparar_indicadores(
                indicador_1=indicador1,
                indicador_2=indicador2,
                unidade_agrupamento=unidade_agrupamento,
                ano=ano,
                pop_minima=pop_minima,
                normalizacao=normalizacao,
            ),
        )
    )
    return {"status": "sucesso", "dados": df.to_dicts()}


@router.get(
    "/estatisticas-indicador",
    summary="Estatisticas gerais dos indicadores segundo unidade de agrupamento",
    response_model=APIResponse[EstatisticasIndicador],
)
async def get_estatisticas_indicador(
    repo: IndicadoresRepoDep,
    indicador: Annotated[
        str, Query(description="Código do indicador para estatísticas")
    ] = "taxa_mvi",
    unidade_agrupamento: Annotated[
        Literal["uf", "regiao"], Query(description="Unidade de agrupamento: uf ou regiao")
    ] = "uf",
    ano: Ano = 2010,
) -> dict[str, Any]:
    """Estatísticas descritivas de um indicador por UF ou região (base dos boxplots)."""
    df = await com_erros_http(
        CACHE_DASHBOARD.obter(
            ("estatisticas", indicador, unidade_agrupamento, ano),
            lambda: repo.estatisticas_indicador(
                indicador=indicador, unidade_agrupamento=unidade_agrupamento, ano=ano
            ),
        )
    )
    return {"status": "sucesso", "dados": df.to_dicts()}

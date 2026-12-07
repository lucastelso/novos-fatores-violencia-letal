"""
Random Forest sobre os fatores da PCA e leitura das otimizações gravadas. A otimização
em si roda só pela linha de comando (`etl/otimizar_random_forest.py`).
"""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Path

from novos_fatores_violencia.api.cache_respostas import CACHE_MODELOS
from novos_fatores_violencia.api.dependencias import OtimizacaoRFRepoDep, RFRepoDep
from novos_fatores_violencia.core.check_thread_capacity import check_thread_capacity
from novos_fatores_violencia.core.erros_http import com_erros_http
from novos_fatores_violencia.schemas.schema_dashboard import APIResponse
from novos_fatores_violencia.schemas.schema_rf import (
    OtimizacaoRF,
    RespostaDetalheOtimizacaoRF,
    RespostaRF,
    RFPayloadRequest,
)

router = APIRouter(prefix="/ml/random-forest", tags=["Random Forest"])

CodOtimizacao = Annotated[
    str, Path(pattern=r"^[a-z0-9_]{1,50}$", description="cod_otimizacao")
]


@router.post("", response_model=RespostaRF, dependencies=[Depends(check_thread_capacity)])
async def rodar_random_forest(payload: RFPayloadRequest, repo: RFRepoDep) -> dict[str, Any]:
    """
    RF sobre os fatores de um ajuste: partição 94/6 do TCC, desempenho dentro e fora da
    amostra (partições 5×3), importâncias (impureza e permutação), PDP, validação
    temporal e I de Moran dos resíduos fora da amostra. Hiperparâmetros do TCC por padrão.
    """
    manual = payload.manual.model_dump() if payload.manual else None
    chave = (
        "random_forest",
        payload.ano_referencia,
        payload.ajuste_pca,
        payload.hiperparametros,
        payload.cod_otimizacao,
        tuple(sorted(manual.items())) if manual else None,
        payload.k_vizinhos,
    )
    dados = await com_erros_http(
        CACHE_MODELOS.obter(
            chave,
            lambda: repo.avaliar(
                ano=payload.ano_referencia,
                ajuste_pca=payload.ajuste_pca,
                origem=payload.hiperparametros,
                cod_otimizacao=payload.cod_otimizacao,
                manual=manual,
                k_vizinhos=payload.k_vizinhos,
            ),
        )
    )
    return {"status": "sucesso", "dados": dados}


@router.get("/otimizacoes", response_model=APIResponse[OtimizacaoRF])
async def listar_otimizacoes(repo: OtimizacaoRFRepoDep) -> dict[str, Any]:
    """Otimizações gravadas pela CLI, com os hiperparâmetros escolhidos e o desempenho."""
    dados = await com_erros_http(repo.listar())
    return {"status": "sucesso", "dados": dados}


@router.get("/otimizacoes/{cod_otimizacao}", response_model=RespostaDetalheOtimizacaoRF)
async def detalhar_otimizacao(
    cod_otimizacao: CodOtimizacao, repo: OtimizacaoRFRepoDep
) -> dict[str, Any]:
    """Uma otimização com o espaço de busca, a escolha de cada fold externo e o ranking."""
    dados = await com_erros_http(repo.obter(cod_otimizacao))
    return {"status": "sucesso", "dados": dados}

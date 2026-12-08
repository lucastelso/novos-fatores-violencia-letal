from typing import Any

from fastapi import APIRouter, Depends

from novos_fatores_violencia.api.cache_respostas import CACHE_MODELOS
from novos_fatores_violencia.api.dependencias import (
    IndicadoresRepoDep,
    PCARepoDep,
    SelecaoRepoDep,
)
from novos_fatores_violencia.core.check_thread_capacity import (
    check_julia_capacity,
    check_thread_capacity,
)
from novos_fatores_violencia.core.erros_http import com_erros_http
from novos_fatores_violencia.schemas.schema_ml import (
    ComparacaoPayloadRequest,
    OLSPayloadRequest,
    RespostaComparacao,
    RespostaOLS,
)
from novos_fatores_violencia.schemas.schema_multinivel import (
    MultinivelPayloadRequest,
    RespostaMultinivel,
)
from novos_fatores_violencia.schemas.schema_selecao import RespostaSelecao, SelecaoPayloadRequest
from novos_fatores_violencia.services.comparacao_service import ComparacaoModelosService
from novos_fatores_violencia.services.linear_models_service import LinearModelService
from novos_fatores_violencia.services.multinivel_service import MultinivelService

router = APIRouter(prefix="/ml", tags=["Estatística Avançada"])


@router.post(
    "/regressao-linear",
    response_model=RespostaOLS,
    # Uma vaga do semáforo durante a requisição; sem vaga em 0,5 s, 429
    dependencies=[Depends(check_thread_capacity)],
)
async def rodar_regressao_linear(
    payload: OLSPayloadRequest,
    repo: IndicadoresRepoDep,
) -> dict[str, Any]:
    """
    Regressão linear OLS sobre os fatores da PCA, ajustada num worker do pool, com os
    diagnósticos dos resíduos (normalidade, heterocedasticidade, VIF e I de Moran).
    """
    servico = LinearModelService(db_repo=repo)
    chave = (
        "ols",
        payload.ano_referencia,
        tuple(payload.features_x),
        payload.transformation,
        payload.cov_type,
        payload.test_norm,
        payload.ajuste_pca,
        payload.k_vizinhos,
    )
    dados = await com_erros_http(
        CACHE_MODELOS.obter(
            chave,
            lambda: servico.get_resultado_regressao(
                ano_referencia=payload.ano_referencia,
                features_x=payload.features_x,
                transformacao=payload.transformation,
                cov_type=payload.cov_type,
                test_norm=payload.test_norm,
                ajuste_pca=payload.ajuste_pca,
                k_vizinhos=payload.k_vizinhos,
            ),
        )
    )
    return {"status": "sucesso", "dados": dados}


@router.post(
    "/regressao-multinivel",
    response_model=RespostaMultinivel,
    # Pool Julia dedicado (1 worker): semáforo próprio, de uma vaga
    dependencies=[Depends(check_julia_capacity)],
)
async def rodar_regressao_multinivel(
    payload: MultinivelPayloadRequest,
    repo: IndicadoresRepoDep,
) -> dict[str, Any]:
    """
    Modelo linear misto (MixedModels.jl, REML) sobre os fatores da PCA, com municípios
    agrupados por UF: efeitos fixos, componentes de variância, BLUPs por grupo, ICC do
    modelo nulo e do final, R² de Nakagawa, AME na escala da taxa, diagnósticos de nível 1
    e 2, I de Moran dos resíduos e validação cruzada nas partições comuns (5×3).
    O padrão é o RLMM-BC do TCC (intercepto e inclinação do fator Emprego aleatórios).
    """
    servico = MultinivelService(db_repo=repo)
    chave = (
        "multinivel",
        payload.ano_referencia,
        tuple(payload.features_x),
        tuple(payload.efeitos_aleatorios),
        payload.grupo,
        payload.transformation,
        payload.reml,
        payload.test_norm,
        payload.ajuste_pca,
        payload.k_vizinhos,
    )
    dados = await com_erros_http(
        CACHE_MODELOS.obter(
            chave,
            lambda: servico.ajustar(
                ano_referencia=payload.ano_referencia,
                features_x=payload.features_x,
                efeitos_aleatorios=payload.efeitos_aleatorios,
                grupo=payload.grupo,
                transformacao=payload.transformation,
                reml=payload.reml,
                test_norm=payload.test_norm,
                ajuste_pca=payload.ajuste_pca,
                k_vizinhos=payload.k_vizinhos,
            ),
        )
    )
    return {"status": "sucesso", "dados": dados}


@router.post(
    "/comparacao-modelos",
    response_model=RespostaComparacao,
    dependencies=[Depends(check_thread_capacity)],
)
async def comparar_modelos(payload: ComparacaoPayloadRequest, repo: PCARepoDep) -> dict[str, Any]:
    """
    RLM, Log-RLM, RLM-BC e o Random Forest do TCC nas mesmas partições (RepeatedKFold
    5×3, semente 42), com PCA, padronização e λ da Box-Cox ajustados só no treino de cada
    fold. Métricas na escala da taxa, dentro e fora da amostra, e y × ŷ fora da amostra.
    """
    servico = ComparacaoModelosService(repo)
    chave = (
        "comparacao",
        payload.ano_referencia,
        payload.pop_minima,
        tuple(payload.especificacoes),
        tuple(payload.modelos),
    )
    dados = await com_erros_http(
        CACHE_MODELOS.obter(
            chave,
            lambda: servico.comparar(
                ano=payload.ano_referencia,
                pop_minima=payload.pop_minima,
                especificacoes=payload.especificacoes,
                modelos=payload.modelos,
            ),
        )
    )
    return {"status": "sucesso", "dados": dados}


@router.post(
    "/selecao-variaveis",
    response_model=RespostaSelecao,
    dependencies=[Depends(check_thread_capacity)],
)
async def selecionar_variaveis(
    payload: SelecaoPayloadRequest, repo: SelecaoRepoDep
) -> dict[str, Any]:
    """
    Seleção de `n_variaveis` entre as candidatas (indicadores do ano, exceto o desfecho)
    com VIF ≤ `vif_maximo`: busca exaustiva, forward, backward (poda por VIF e depois
    pelo critério) ou substituição. Ranking pelo critério (padrão: RMSE fora da amostra),
    OLS completo da melhor combinação e, se pedida, a avaliação aninhada do procedimento.
    """
    parametros = payload.model_dump(exclude={"candidatas"})
    chave = ("selecao", *parametros.values(), tuple(payload.candidatas))
    dados = await com_erros_http(
        CACHE_MODELOS.obter(
            chave,
            lambda: repo.selecionar(
                ano=payload.ano_referencia,
                pop_minima=payload.pop_minima,
                candidatas=payload.candidatas,
                k=payload.n_variaveis,
                vif_maximo=payload.vif_maximo,
                metodo=payload.metodo,
                criterio=payload.criterio,
                transformacao=payload.transformation,
                top=payload.top,
                aninhada=payload.avaliacao_aninhada,
            ),
        )
    )
    return {"status": "sucesso", "dados": dados}

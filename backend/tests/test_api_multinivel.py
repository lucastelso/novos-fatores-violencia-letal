"""
POST /api/ml/regressao-multinivel: contrato, validação da entrada, erros e pool Julia.

As rotas rodam com o ajuste do statsmodels no lugar do Julia (o despacho ao pool Julia é
trocado por uma execução inline), para testar o contrato sem depender do Julia. O pool
Julia de verdade tem um teste próprio, marcado `julia`.
"""

import asyncio
import os
from collections.abc import Callable, Iterator
from concurrent.futures.process import BrokenProcessPool
from typing import Any

import polars as pl
import pytest
from auxiliares import ajustar_misto_statsmodels
from fastapi.testclient import TestClient

from novos_fatores_violencia.api.dependencias import get_indicadores_repo
from novos_fatores_violencia.core import process_pool
from novos_fatores_violencia.main import app
from novos_fatores_violencia.services import multinivel_service
from novos_fatores_violencia.workers import multinivel_workers

ROTA = "/api/ml/regressao-multinivel"


class RepoFatores:
    """Os fatores de 2010 versionados no lugar de consolidado_modelagem."""

    def __init__(self, fatores: pl.DataFrame) -> None:
        self.fatores = fatores.with_columns(
            pl.lit("legado_2010").alias("ajuste_pca"), pl.col("cod").alias("cod_ibge")
        )

    async def get_fatores(
        self,
        ano_referencia: int,
        get_nome_municipio: bool = False,
        get_uf: bool = False,
        get_regiao: bool = False,
        ajuste_pca: str | None = None,
        get_coordenadas: bool = False,
    ) -> pl.DataFrame:
        encontrado = ano_referencia == 2010 and ajuste_pca in (None, "legado_2010")
        return self.fatores if encontrado else self.fatores.clear()


async def _inline(funcao: Callable[..., Any], *args: object) -> Any:
    return funcao(*args)


@pytest.fixture
def cliente(
    fatores_2010_com_centroides: pl.DataFrame, monkeypatch: pytest.MonkeyPatch
) -> Iterator[TestClient]:
    monkeypatch.setattr(multinivel_service, "executar_no_pool_julia", _inline)
    monkeypatch.setattr(multinivel_workers, "ajustar_julia", ajustar_misto_statsmodels)
    monkeypatch.setattr(multinivel_workers, "versoes", lambda: {"julia": "-", "mixedmodels": "-"})
    app.dependency_overrides[get_indicadores_repo] = lambda: RepoFatores(
        fatores_2010_com_centroides
    )
    # Com `with`: o lifespan cria os semáforos (o pool Julia nasce sem aquecer nos testes)
    with TestClient(app) as cliente:
        yield cliente
    app.dependency_overrides.clear()


def test_padrao_e_o_rlmm_bc_do_tcc(cliente: TestClient) -> None:
    resposta = cliente.post(ROTA, json={})

    assert resposta.status_code == 200
    dados = resposta.json()["dados"]
    metadados = dados["metadados"]
    assert metadados["ajuste_pca"] == "legado_2010"
    assert metadados["grupo"] == "uf"
    assert metadados["metodo"] == "REML"
    assert metadados["efeitos_aleatorios"] == ["Intercepto", "fator_emprego"]
    assert metadados["n_observacoes"] == 282
    assert metadados["n_grupos"] == 27
    # Notebook legado, célula 17 (com o MixedLM do statsmodels no lugar do Julia)
    assert dados["parametros"]["coeficientes"]["fator_emprego"] == pytest.approx(-0.928, abs=1e-3)
    assert dados["qualidade_ajuste"]["escala_taxa"]["condicional"]["corr_quadrado"] == (
        pytest.approx(0.6173, abs=1e-4)
    )
    # I de Moran nos resíduos condicionais e marginais (centroides do IBGE)
    espacial = dados["diagnosticos"]["autocorrelacao_espacial"]
    assert espacial["pesos"]["k"] == 5
    assert espacial["residuos"]["inferencia"] == "permutacao"
    assert espacial["residuos_marginais"]["estatistica_i"] > espacial["residuos"]["estatistica_i"]
    assert len(dados["vetores_plot"]["observado_previsto"]) == 282
    assert dados["fora_amostra"]["particoes"] == {
        "n": 282, "n_folds": 5, "n_repeticoes": 3, "semente": 42
    }
    assert any("ICC" in r for r in dados["ressalvas"])


def test_so_intercepto_aleatorio_por_regiao(cliente: TestClient) -> None:
    resposta = cliente.post(ROTA, json={"efeitos_aleatorios": [], "grupo": "regiao"})

    assert resposta.status_code == 200
    dados = resposta.json()["dados"]
    assert dados["metadados"]["n_grupos"] == 5
    assert dados["metadados"]["efeitos_aleatorios"] == ["Intercepto"]
    assert {g["grupo"] for g in dados["efeitos_grupo"]} == {
        "Centro-Oeste", "Nordeste", "Norte", "Sudeste", "Sul"
    }


@pytest.mark.parametrize(
    "payload",
    [
        {"features_x": ["fator_populacao"], "efeitos_aleatorios": ["fator_emprego"]},
        {"grupo": "municipio"},
        {"efeitos_aleatorios": ["fator_x"]},
        {"ajuste_pca": "x'; DROP"},
        {"k_vizinhos": 1},
        {"campo_desconhecido": 1},
    ],
)
def test_entrada_invalida_responde_422(cliente: TestClient, payload: dict[str, Any]) -> None:
    assert cliente.post(ROTA, json=payload).status_code == 422


def test_ano_sem_dados_responde_404(cliente: TestClient) -> None:
    assert cliente.post(ROTA, json={"ano_referencia": 2022}).status_code == 404


def test_julia_indisponivel_responde_503(
    cliente: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def _quebrado(*_: object) -> Any:
        raise BrokenProcessPool("initializer falhou")

    monkeypatch.setattr(multinivel_service, "executar_no_pool_julia", _quebrado)

    resposta = cliente.post(ROTA, json={})

    assert resposta.status_code == 503
    assert "Julia" in resposta.json()["detail"]
    assert "initializer" not in resposta.json()["detail"]


def test_sem_vaga_no_semaforo_julia_responde_429(cliente: TestClient) -> None:
    semaforo: asyncio.Semaphore = app.state.julia_semaphore
    asyncio.run(_ocupar(semaforo))
    try:
        assert cliente.post(ROTA, json={}).status_code == 429
    finally:
        semaforo.release()


async def _ocupar(semaforo: asyncio.Semaphore) -> None:
    await semaforo.acquire()


def test_resultado_e_cacheado_pelo_payload(
    cliente: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    chamadas: list[int] = []

    async def _contando(funcao: Callable[..., Any], *args: object) -> Any:
        chamadas.append(1)
        return funcao(*args)

    monkeypatch.setattr(multinivel_service, "executar_no_pool_julia", _contando)

    for _ in range(2):
        assert cliente.post(ROTA, json={"reml": False}).status_code == 200

    assert len(chamadas) == 1


# ==============================================================================
# Pool Julia de verdade (exige o Julia)
# ==============================================================================


@pytest.mark.julia
@pytest.mark.asyncio
async def test_pool_julia_roda_em_outro_processo_com_um_worker() -> None:
    from novos_fatores_violencia.workers.multinivel_workers import JuliaIndisponivel

    try:
        multinivel_workers._configurar_ambiente()
    except JuliaIndisponivel as erro:
        pytest.skip(f"Julia indisponível: {erro}")

    pool = process_pool.iniciar_pool_julia(aquecer=False)
    try:
        assert pool._max_workers == 1
        versoes = await process_pool.executar_no_pool_julia(
            multinivel_workers.worker_aquecer_julia
        )
        pid = await process_pool.executar_no_pool_julia(os.getpid)
    finally:
        process_pool.encerrar_pool_julia()

    assert versoes["mixedmodels"]
    assert pid != os.getpid()

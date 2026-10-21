from collections.abc import Iterator

import polars as pl
import pytest
from fastapi.testclient import TestClient

from novos_fatores_violencia.core.dependencies import get_indicadores_repo
from novos_fatores_violencia.main import app


class RepoFatores:
    """Entrega os fatores de 2010 versionados no lugar de consolidado_modelagem."""

    def __init__(self, fatores: pl.DataFrame) -> None:
        self.fatores = fatores

    async def get_fatores(
        self, ano_referencia: int, get_nome_municipio: bool = False
    ) -> pl.DataFrame:
        return self.fatores if ano_referencia == 2010 else self.fatores.clear()


@pytest.fixture(scope="module")
def cliente(fatores_2010: pl.DataFrame) -> Iterator[TestClient]:
    app.dependency_overrides[get_indicadores_repo] = lambda: RepoFatores(fatores_2010)
    # Com `with`: o lifespan cria o ProcessPool (spawn) e o semáforo de verdade
    with TestClient(app) as cliente:
        yield cliente
    app.dependency_overrides.clear()


def test_ols_no_pool_reproduz_a_rlm_de_2010(cliente: TestClient) -> None:
    resposta = cliente.post(
        "/api/ml/regressao-linear",
        json={"transformation": "nenhuma", "cov_type": "nonrobust"},
    )

    assert resposta.status_code == 200
    dados = resposta.json()["dados"]
    assert dados["metadados"]["n_observacoes"] == 282
    # Valores do notebook legado (modelos_parametricos.ipynb, célula 9)
    coeficientes = dados["parametros"]["coeficientes"]
    assert coeficientes["Intercepto"] == pytest.approx(31.6083, abs=1e-4)
    assert coeficientes["fator_emprego"] == pytest.approx(-10.8367, abs=1e-4)
    assert coeficientes["fator_populacao"] == pytest.approx(6.0415, abs=1e-4)
    assert dados["qualidade_ajuste"]["r_quadrado"] == pytest.approx(0.2118, abs=1e-4)


def test_ano_sem_dados_responde_404(cliente: TestClient) -> None:
    resposta = cliente.post("/api/ml/regressao-linear", json={"ano_referencia": 2022})

    assert resposta.status_code == 404


def test_fator_desconhecido_responde_422(cliente: TestClient) -> None:
    resposta = cliente.post(
        "/api/ml/regressao-linear", json={"features_x": ["fator_inexistente"]}
    )

    assert resposta.status_code == 422

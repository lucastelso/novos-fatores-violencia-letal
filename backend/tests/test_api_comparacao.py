"""Rota POST /ml/comparacao-modelos com o serviço da PCA trocado por um falso (sem banco)."""

from collections.abc import Iterator
from typing import Any, get_args

import pytest
from fastapi.testclient import TestClient

from novos_fatores_violencia.api.dependencias import get_pca_repo
from novos_fatores_violencia.machine_learning.temas_pca import ESPECIFICACOES, POP_MINIMA_PADRAO
from novos_fatores_violencia.main import app
from novos_fatores_violencia.schemas.schema_ml import EspecificacaoPCA
from novos_fatores_violencia.services.pca_service import AmostraPCA


def test_literal_das_especificacoes_espelha_o_catalogo() -> None:
    assert set(get_args(EspecificacaoPCA)) == set(ESPECIFICACOES)


class RepoPCAAmostra:
    def __init__(self, amostra: AmostraPCA) -> None:
        self.amostra = amostra

    async def matriz_de_variaveis(self, ano: int, pop_minima: int, variaveis: list[str]) -> Any:
        if ano != 2010:
            return AmostraPCA(self.amostra.dados.clear(), 0, 0, 0)
        if pop_minima > POP_MINIMA_PADRAO:
            return AmostraPCA(self.amostra.dados.head(20), 20, 0, 0)
        return self.amostra


@pytest.fixture(scope="module")
def cliente(amostra_bruta_2010: AmostraPCA) -> Iterator[TestClient]:
    app.dependency_overrides[get_pca_repo] = lambda: RepoPCAAmostra(amostra_bruta_2010)
    with TestClient(app) as cliente:
        yield cliente
    app.dependency_overrides.clear()


def test_rota_compara_nas_mesmas_particoes(cliente: TestClient) -> None:
    resposta = cliente.post(
        "/api/ml/comparacao-modelos",
        json={"especificacoes": ["tcc", "taxa_pea"], "modelos": ["rlm", "rlm_bc"]},
    )

    assert resposta.status_code == 200
    dados = resposta.json()["dados"]
    assert dados["amostra"]["n"] == 282
    assert dados["particoes"] == {"n": 282, "n_folds": 5, "n_repeticoes": 3, "semente": 42}
    assert [(r["especificacao"], r["modelo"]) for r in dados["resultados"]] == [
        ("tcc", "rlm"), ("tcc", "rlm_bc"), ("taxa_pea", "rlm"), ("taxa_pea", "rlm_bc"),
    ]
    ponto = dados["resultados"][0]["observado_previsto"][0]
    assert ponto["unidade"].endswith(" - " + ponto["unidade"][-2:])
    assert dados["ressalvas"]


@pytest.mark.parametrize(
    ("payload", "status"),
    [
        ({"ano_referencia": 2022, "modelos": ["rlm"]}, 404),
        ({"pop_minima": 500_000, "modelos": ["rlm"]}, 422),  # amostra < 50
        ({"especificacoes": ["inexistente"]}, 422),
        ({"modelos": ["svm"]}, 422),
    ],
)
def test_rota_recusa_pedidos_invalidos(
    cliente: TestClient, payload: dict[str, Any], status: int
) -> None:
    assert cliente.post("/api/ml/comparacao-modelos", json=payload).status_code == status

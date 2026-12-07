"""Rota POST /ml/selecao-variaveis com as leituras do banco trocadas por falsos."""

from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from novos_fatores_violencia.api.dependencias import get_selecao_repo
from novos_fatores_violencia.core.erros_http import EntradaInvalida
from novos_fatores_violencia.main import app
from novos_fatores_violencia.services.pca_service import AmostraPCA
from novos_fatores_violencia.services.selecao_service import SelecaoVariaveisService


class SelecaoFalsa(SelecaoVariaveisService):
    def __init__(self, amostra: AmostraPCA) -> None:
        self._amostra = amostra

    async def candidatas_no_catalogo(self, candidatas: Any) -> None:
        desconhecidas = sorted(set(candidatas) - set(self._amostra.dados.columns))
        if desconhecidas:
            raise EntradaInvalida(f"Indicadores desconhecidos: {desconhecidas}.")

    async def amostra(self, ano: int, pop_minima: int, candidatas: list[str]) -> AmostraPCA:
        if ano != 2010:
            return AmostraPCA(self._amostra.dados.clear(), 0, 0, 0)
        return self._amostra


@pytest.fixture(scope="module")
def cliente(amostra_bruta_2010: AmostraPCA) -> Iterator[TestClient]:
    app.dependency_overrides[get_selecao_repo] = lambda: SelecaoFalsa(amostra_bruta_2010)
    with TestClient(app) as cliente:
        yield cliente
    app.dependency_overrides.clear()


def test_selecao_devolve_ranking_e_ols_da_melhor(cliente: TestClient) -> None:
    resposta = cliente.post("/api/ml/selecao-variaveis", json={"n_variaveis": 3, "top": 5})

    assert resposta.status_code == 200
    dados = resposta.json()["dados"]
    assert dados["n_candidatas"] == 18
    assert len(dados["ranking"]) == 5
    assert all(c["vif_max"] <= 10 for c in dados["ranking"])
    ols = dados["ols_melhor"]
    assert list(ols["parametros"]["coeficientes"])[1:] == dados["ranking"][0]["variaveis"]
    assert ols["metadados"]["ajuste_pca"] is None
    assert len(ols["vetores_plot"]["observado_previsto"]) == 282
    assert dados["amostra"]["n"] == 282
    assert dados["aninhada"] is None
    assert any("pós-seleção" in r for r in dados["ressalvas"])


def test_forward_com_avaliacao_aninhada(cliente: TestClient) -> None:
    resposta = cliente.post(
        "/api/ml/selecao-variaveis",
        json={"metodo": "forward", "n_variaveis": 4, "avaliacao_aninhada": True},
    )

    assert resposta.status_code == 200
    dados = resposta.json()["dados"]
    assert [p["acao"] for p in dados["caminho"]] == ["entra"] * 4
    assert len(dados["aninhada"]["por_fold"]) == 5


@pytest.mark.parametrize(
    ("payload", "status"),
    [
        ({"candidatas": ["gini", "taxa_mvi"]}, 422),  # o desfecho
        ({"candidatas": ["gini", "homicidios_datasus"]}, 422),
        ({"candidatas": ["gini", "indicador_inexistente"], "n_variaveis": 1}, 422),
        ({"candidatas": ["gini", "theil"], "n_variaveis": 3}, 422),  # k > candidatas
        ({"n_variaveis": 6, "avaliacao_aninhada": True}, 422),  # C(18, 6) > 5.000
        ({"n_variaveis": 11}, 422),
        ({"vif_maximo": 0.5}, 422),
        ({"metodo": "lasso"}, 422),
        ({"ano_referencia": 2022, "n_variaveis": 2}, 404),
    ],
)
def test_selecao_recusa_pedidos_invalidos(
    cliente: TestClient, payload: dict[str, Any], status: int
) -> None:
    assert cliente.post("/api/ml/selecao-variaveis", json=payload).status_code == status


def test_exaustivo_acima_do_limite_sugere_os_gulosos(
    cliente: TestClient, amostra_bruta_2010: AmostraPCA
) -> None:
    candidatas = [
        c for c in amostra_bruta_2010.dados.columns
        if c not in {"cod_ibge", "nome_municipio", "uf", "taxa_mvi", "taxa_homicidios_datasus"}
        and not c.startswith("homicidios")
    ]
    resposta = cliente.post(
        "/api/ml/selecao-variaveis", json={"candidatas": candidatas, "n_variaveis": 6}
    )

    assert resposta.status_code == 422
    assert "forward" in resposta.json()["detail"]

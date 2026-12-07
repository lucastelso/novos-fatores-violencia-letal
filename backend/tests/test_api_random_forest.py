"""
Rotas do Random Forest e das otimizações gravadas, com as leituras do banco trocadas por
falsos (subclasses dos serviços). O pool forkserver é o de verdade.
"""

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import numpy as np
import polars as pl
import pytest
from fastapi.testclient import TestClient

from novos_fatores_violencia.api.dependencias import get_otimizacao_rf_repo, get_rf_repo
from novos_fatores_violencia.core.erros_http import NaoEncontrado
from novos_fatores_violencia.main import app
from novos_fatores_violencia.services.otimizacao_rf_service import OtimizacaoRFService
from novos_fatores_violencia.services.random_forest_service import RandomForestService

OTIMIZACAO = {
    "cod_otimizacao": "rf_2010_n200",
    "ano_dados": 2010,
    "especificacao": "tcc",
    "pop_minima": 100_000,
    "n_amostra": 282,
    "n_iter": 200,
    "semente": 42,
    "melhores_hiperparametros": {
        "n_estimators": 12, "max_depth": 4, "max_features": 2, "min_samples_split": 4,
        "min_samples_leaf": 3, "ccp_alpha": 0.1, "bootstrap": True,
    },
    "r2_cv_completo": 0.25,
    "rmse_cv_completo": 19.4,
    "r2_externo_media": 0.22,
    "r2_externo_dp": 0.04,
    "rmse_externo_media": 19.7,
    "versao_sklearn": "1.9.0",
    "duracao_s": 480.0,
    "eh_padrao": True,
    "criado_em": datetime(2026, 12, 6, tzinfo=UTC),
}
DETALHE = {**OTIMIZACAO, "espaco_busca": {}, "resultado": {"ranking": []}}


class OtimizacoesFalsas(OtimizacaoRFService):
    def __init__(self, padrao: bool = True) -> None:
        self.padrao = padrao

    async def listar(self) -> list[dict[str, Any]]:
        return [OTIMIZACAO]

    async def obter(self, cod_otimizacao: str) -> dict[str, Any]:
        if cod_otimizacao != OTIMIZACAO["cod_otimizacao"]:
            raise NaoEncontrado(f"Otimização {cod_otimizacao} não existe.")
        return DETALHE

    async def padrao_do_ano(self, ano: int) -> dict[str, Any]:
        if not self.padrao or ano != 2010:
            raise NaoEncontrado("Nenhuma otimização padrão.")
        return DETALHE


class RFFalso(RandomForestService):
    """Leituras do banco trocadas pelos parquets versionados."""

    def __init__(self, fatores: pl.DataFrame, especificacao: str = "tcc") -> None:
        self._fatores = fatores.with_columns(
            pl.lit("legado_2010").alias("ajuste_pca"),
            pl.col("cod").alias("cod_ibge"),
            pl.int_range(pl.len()).alias("id_dim_municipio"),
        )
        self._especificacao = especificacao

    async def fatores(self, ano: int, ajuste_pca: str | None) -> pl.DataFrame:
        return self._fatores if ano == 2010 else self._fatores.clear()

    async def especificacao_do_ajuste(self, cod_ajuste: str) -> str:
        return self._especificacao

    async def series_y(self, ids_municipios: list[int]) -> dict[int, np.ndarray]:
        y = self._fatores["taxa_violencia"].to_numpy()
        return {2010: y, 2011: y * 0.9}

    def otimizacoes(self) -> OtimizacaoRFService:
        return OtimizacoesFalsas()


@pytest.fixture(scope="module")
def cliente(fatores_2010_com_centroides: pl.DataFrame) -> Iterator[TestClient]:
    app.dependency_overrides[get_rf_repo] = lambda: RFFalso(fatores_2010_com_centroides)
    app.dependency_overrides[get_otimizacao_rf_repo] = lambda: OtimizacoesFalsas()
    with TestClient(app) as cliente:
        yield cliente
    app.dependency_overrides.clear()


MANUAL_RAPIDO = {
    "n_estimators": 10, "max_depth": 4, "max_features": 2, "min_samples_split": 4,
    "min_samples_leaf": 3, "ccp_alpha": 0.0, "bootstrap": True,
}


def test_rf_manual_devolve_o_contrato_completo(cliente: TestClient) -> None:
    resposta = cliente.post(
        "/api/ml/random-forest", json={"hiperparametros": "manual", "manual": MANUAL_RAPIDO}
    )

    assert resposta.status_code == 200
    dados = resposta.json()["dados"]
    assert dados["metadados"]["hiperparametros"] == MANUAL_RAPIDO
    assert dados["metadados"]["n"] == 282
    particao = dados["particao_tcc"]
    assert (particao["n_treino"], particao["n_teste"]) == (265, 17)
    assert sum(p["conjunto"] == "teste" for p in particao["observado_previsto"]) == 17
    assert len(dados["fora_amostra"]["observado_previsto"]) == 282
    assert [t["ano"] for t in dados["validacao_temporal"]] == [2010, 2011]
    assert len(dados["importancias"]) == 5
    assert dados["ressalvas"]
    espacial = dados["fora_amostra"]["autocorrelacao_espacial"]
    assert espacial["pesos"]["n"] == 282
    assert espacial["residuos"]["inferencia"] == "permutacao"
    assert espacial["residuos"]["variancia"] is None
    assert 0 < espacial["residuos"]["p_valor_permutacao"] <= 1


def test_rf_otimizado_usa_a_otimizacao_padrao(cliente: TestClient) -> None:
    resposta = cliente.post("/api/ml/random-forest", json={"hiperparametros": "otimizado"})

    assert resposta.status_code == 200
    metadados = resposta.json()["dados"]["metadados"]
    assert metadados["cod_otimizacao"] == "rf_2010_n200"
    assert metadados["hiperparametros"] == OTIMIZACAO["melhores_hiperparametros"]


@pytest.mark.parametrize(
    ("payload", "status"),
    [
        ({"hiperparametros": "manual"}, 422),  # manual sem os valores
        ({"manual": MANUAL_RAPIDO}, 422),  # valores sem a origem manual
        ({"cod_otimizacao": "rf_2010_n200"}, 422),  # código sem a origem otimizado
        ({"hiperparametros": "manual", "manual": {**MANUAL_RAPIDO, "n_estimators": 5000}}, 422),
        ({"hiperparametros": "otimizado", "cod_otimizacao": "rf_1999"}, 404),
        ({"hiperparametros": "otimizado", "ano_referencia": 2022}, 404),
    ],
)
def test_rf_recusa_pedidos_invalidos(
    cliente: TestClient, payload: dict[str, Any], status: int
) -> None:
    assert cliente.post("/api/ml/random-forest", json=payload).status_code == status


def test_otimizacao_de_outra_especificacao_e_recusada(
    cliente: TestClient, fatores_2010: pl.DataFrame, monkeypatch: pytest.MonkeyPatch
) -> None:
    # O ajuste é da especificação taxa_pea; a otimização padrão, da tcc
    falso = RFFalso(fatores_2010, "taxa_pea")
    monkeypatch.setitem(app.dependency_overrides, get_rf_repo, lambda: falso)

    resposta = cliente.post("/api/ml/random-forest", json={"hiperparametros": "otimizado"})

    assert resposta.status_code == 422


def test_rf_sem_centroides_nao_calcula_o_moran(
    cliente: TestClient, fatores_2010: pl.DataFrame, monkeypatch: pytest.MonkeyPatch
) -> None:
    falso = RFFalso(fatores_2010)  # sem latitude e longitude
    monkeypatch.setitem(app.dependency_overrides, get_rf_repo, lambda: falso)

    resposta = cliente.post(
        "/api/ml/random-forest", json={"hiperparametros": "manual", "manual": MANUAL_RAPIDO}
    )

    assert resposta.status_code == 200
    assert resposta.json()["dados"]["fora_amostra"]["autocorrelacao_espacial"] is None


def test_lista_e_detalha_otimizacoes(cliente: TestClient) -> None:
    lista = cliente.get("/api/ml/random-forest/otimizacoes")
    assert lista.status_code == 200
    assert lista.json()["dados"][0]["cod_otimizacao"] == "rf_2010_n200"

    assert cliente.get("/api/ml/random-forest/otimizacoes/rf_2010_n200").status_code == 200
    assert cliente.get("/api/ml/random-forest/otimizacoes/rf_1999").status_code == 404
    assert cliente.get("/api/ml/random-forest/otimizacoes/RF-X").status_code == 422

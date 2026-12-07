from collections.abc import Iterator

import polars as pl
import pytest
from fastapi.testclient import TestClient

from novos_fatores_violencia.api.dependencias import get_indicadores_repo
from novos_fatores_violencia.main import app


class RepoFatores:
    """Entrega os fatores de 2010 versionados no lugar de consolidado_modelagem."""

    def __init__(self, fatores: pl.DataFrame) -> None:
        self.fatores = fatores.with_columns(
            pl.lit("legado_2010").alias("ajuste_pca"), pl.col("cod").alias("cod_ibge")
        )

    async def get_fatores(
        self,
        ano_referencia: int,
        get_nome_municipio: bool = False,
        get_uf: bool = False,
        ajuste_pca: str | None = None,
        get_coordenadas: bool = False,
    ) -> pl.DataFrame:
        encontrado = ano_referencia == 2010 and ajuste_pca in (None, "legado_2010")
        df = self.fatores if get_coordenadas else self.fatores.drop("latitude", "longitude")
        return df if encontrado else df.clear()


@pytest.fixture(scope="module")
def cliente(fatores_2010_com_centroides: pl.DataFrame) -> Iterator[TestClient]:
    app.dependency_overrides[get_indicadores_repo] = lambda: RepoFatores(
        fatores_2010_com_centroides
    )
    # Com `with`: o lifespan cria o pool (forkserver) e o semáforo de verdade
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
    assert dados["metadados"]["ajuste_pca"] == "legado_2010"
    # Valores do notebook legado (modelos_parametricos.ipynb, célula 9)
    coeficientes = dados["parametros"]["coeficientes"]
    assert coeficientes["Intercepto"] == pytest.approx(31.6083, abs=1e-4)
    assert coeficientes["fator_emprego"] == pytest.approx(-10.8367, abs=1e-4)
    assert coeficientes["fator_populacao"] == pytest.approx(6.0415, abs=1e-4)
    assert dados["qualidade_ajuste"]["r_quadrado"] == pytest.approx(0.2118, abs=1e-4)


def test_ano_sem_dados_responde_404(cliente: TestClient) -> None:
    resposta = cliente.post("/api/ml/regressao-linear", json={"ano_referencia": 2022})

    assert resposta.status_code == 404


def test_ajuste_inexistente_responde_404(cliente: TestClient) -> None:
    resposta = cliente.post("/api/ml/regressao-linear", json={"ajuste_pca": "pca_1999"})

    assert resposta.status_code == 404


def test_ajuste_com_caracteres_invalidos_responde_422(cliente: TestClient) -> None:
    resposta = cliente.post("/api/ml/regressao-linear", json={"ajuste_pca": "x'; DROP"})

    assert resposta.status_code == 422


def test_fator_desconhecido_responde_422(cliente: TestClient) -> None:
    resposta = cliente.post(
        "/api/ml/regressao-linear", json={"features_x": ["fator_inexistente"]}
    )

    assert resposta.status_code == 422


def test_ols_devolve_observado_previsto_ame_e_ressalvas(cliente: TestClient) -> None:
    resposta = cliente.post("/api/ml/regressao-linear", json={})  # Box-Cox, HC3

    assert resposta.status_code == 200
    dados = resposta.json()["dados"]
    pontos = dados["vetores_plot"]["observado_previsto"]
    assert len(pontos) == 282
    assert pontos[0]["unidade"].endswith(" - " + pontos[0]["unidade"][-2:])
    assert isinstance(pontos[0]["cod_ibge"], int)
    assert dados["qualidade_ajuste"]["escala_taxa"]["mse"] == pytest.approx(419.25, abs=5e-3)
    assert set(dados["parametros"]["efeito_marginal_medio"]) == set(
        dados["parametros"]["coeficientes"]
    ) - {"Intercepto"}
    # 3 gerais + reversão + replicação do TCC + I de Moran
    assert len(dados["ressalvas"]) == 6


def test_ols_traz_o_i_de_moran_dos_residuos(cliente: TestClient) -> None:
    resposta = cliente.post("/api/ml/regressao-linear", json={})  # Box-Cox, k = 5

    assert resposta.status_code == 200
    espacial = resposta.json()["dados"]["diagnosticos"]["autocorrelacao_espacial"]
    assert (espacial["pesos"]["n"], espacial["pesos"]["k"]) == (282, 5)
    residuos = espacial["residuos"]
    assert residuos["inferencia"] == "analitica"
    assert residuos["esperado"] == pytest.approx(-0.0098, abs=1e-4)
    # Âncora de regressão (07/12/2026, centroides do IBGE, k = 5): resíduos da RLM-BC
    # com I = 0,460 (z ≈ 14) e taxa com I = 0,569; ver ESTADO §4.10
    assert residuos["estatistica_i"] == pytest.approx(0.460, abs=1e-3)
    assert residuos["p_valor_normal"] < 1e-6
    assert espacial["y"]["inferencia"] == "permutacao"
    assert espacial["y"]["estatistica_i"] == pytest.approx(0.569, abs=1e-3)


def test_k_vizinhos_muda_os_pesos_e_tem_limites(cliente: TestClient) -> None:
    resposta = cliente.post("/api/ml/regressao-linear", json={"k_vizinhos": 8})

    assert resposta.status_code == 200
    espacial = resposta.json()["dados"]["diagnosticos"]["autocorrelacao_espacial"]
    assert espacial["pesos"]["k"] == 8
    assert espacial["residuos"]["estatistica_i"] == pytest.approx(0.379, abs=1e-3)
    for k in (1, 21):
        assert cliente.post("/api/ml/regressao-linear", json={"k_vizinhos": k}).status_code == 422

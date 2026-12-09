"""
Validação cruzada comum (roadmap 4.8), sem banco.

Referências: (1) com um indicador por tema, a PCA de cada fold é só a padronização, e a
OLS é invariante a ela: as previsões fora da amostra têm de ser as da OLS do statsmodels
nas variáveis brutas, nos mesmos folds; (2) dentro da amostra, a RLM e a RLM-BC
reproduzem as Tabelas 8 e 9 do TCC.
"""

from typing import Any

import numpy as np
import pytest
import statsmodels.api as sm
from scipy import stats

from novos_fatores_violencia.machine_learning.temas_pca import ESPECIFICACOES
from novos_fatores_violencia.machine_learning.validacao import (
    Especificacao,
    ajustar_e_prever,
    comparar_modelos,
    fatores_treino_teste,
    particoes,
)
from novos_fatores_violencia.services.pca_service import AmostraPCA

COLUNAS = list(
    dict.fromkeys(v for e in ESPECIFICACOES.values() for v in e.variaveis())
)
TCC = {"tcc": Especificacao(ESPECIFICACOES["tcc"].temas, ESPECIFICACOES["tcc"].ancoras)}


@pytest.fixture(scope="module")
def X_y(amostra_bruta_2010: AmostraPCA) -> tuple[np.ndarray, np.ndarray]:
    dados = amostra_bruta_2010.dados
    return dados.select(COLUNAS).to_numpy(), dados["taxa_mvi"].to_numpy()


def test_particoes_cobrem_cada_municipio_uma_vez_por_repeticao() -> None:
    folds = particoes(282)

    assert len(folds) == 15
    for r in range(3):
        testes = np.concatenate([teste for _, teste in folds[5 * r : 5 * r + 5]])
        assert np.array_equal(np.sort(testes), np.arange(282))
    # Semente fixa: as mesmas partições em toda chamada
    assert all(np.array_equal(a[1], b[1]) for a, b in zip(folds, particoes(282), strict=True))


def test_fatores_do_treino_nao_dependem_das_linhas_de_teste(X_y: tuple[Any, Any]) -> None:
    X, _ = X_y
    treino, teste = particoes(X.shape[0])[0]
    alterado = X.copy()
    alterado[teste] *= 1000.0  # sem vazamento, o teste não pode mudar o ajuste

    F1, T1 = fatores_treino_teste(X, COLUNAS, TCC["tcc"], treino, teste)
    F2, T2 = fatores_treino_teste(alterado, COLUNAS, TCC["tcc"], treino, teste)

    np.testing.assert_array_equal(F1, F2)
    assert T1 is not None and T2 is not None
    assert not np.allclose(T1, T2)


def test_lambda_da_box_cox_vem_so_do_treino() -> None:
    rng = np.random.default_rng(11)
    F = rng.normal(size=(120, 3))
    y = np.exp(F @ [0.3, -0.2, 0.1] + rng.normal(scale=0.4, size=120)) * 10
    treino, teste = np.arange(100), np.arange(100, 120)

    previsto = ajustar_e_prever("rlm_bc", F[treino], y[treino], F[teste])

    # Referência: λ do y de treino, OLS no treino, reversão do teste
    yt, lam = stats.boxcox(y[treino] + 1)
    beta = np.linalg.lstsq(np.column_stack([np.ones(100), F[treino]]), yt, rcond=None)[0]
    z = np.column_stack([np.ones(20), F[teste]]) @ beta
    np.testing.assert_allclose(previsto, (lam * z + 1) ** (1 / lam) - 1, rtol=1e-10)


def test_oof_da_rlm_bate_com_o_sklearn_nos_mesmos_folds(X_y: tuple[Any, Any]) -> None:
    X, y = X_y
    # Um indicador por tema: a PCA do fold é só a padronização (a âncora fixa o sinal)
    variaveis = ["pop_total_residente", "ens_fund_25_anos_ou_mais", "rede_esgoto", "gini"]
    espec = {
        "simples": Especificacao({f"t{i}": [v] for i, v in enumerate(variaveis)},
                                 {f"t{i}": v for i, v in enumerate(variaveis)})
    }
    Xs = X[:, [COLUNAS.index(v) for v in variaveis]]

    resultado = comparar_modelos(Xs, y, variaveis, espec, ["rlm"], n_repeticoes=1)

    # Não usar o LinearRegression do scikit-learn 1.9 como referência: ele resolve com
    # lstsq(cond=tol=1e-6) e, com população (~10⁶) ao lado do Gini (~0,5), descarta a
    # direção do Gini (coeficiente −0,0001 em vez de 34,8)
    esperado = np.empty_like(y)
    for treino, teste in particoes(y.size, n_repeticoes=1):
        ols = sm.OLS(y[treino], sm.add_constant(Xs[treino])).fit()
        esperado[teste] = ols.predict(sm.add_constant(Xs[teste], has_constant="add"))
    np.testing.assert_allclose(resultado["resultados"][0]["previsto_oof"], esperado, rtol=1e-9)


def test_dentro_da_amostra_reproduz_as_tabelas_8_e_9(X_y: tuple[Any, Any]) -> None:
    X, y = X_y
    resultado = comparar_modelos(X, y, COLUNAS, TCC, ["rlm", "rlm_bc"])
    por_modelo = {r["modelo"]: r for r in resultado["resultados"]}

    # PCA recalculada (pca_2010) ≈ escores do TCC, |Δ| < 2e-4
    assert por_modelo["rlm"]["dentro_amostra"]["mse"] == pytest.approx(400.89, abs=0.01)
    assert por_modelo["rlm_bc"]["dentro_amostra"]["mse"] == pytest.approx(419.25, abs=0.01)
    # Fora da amostra a RLM perde metade do R² (valores de 06/12; protegem contra
    # mudança silenciosa, não são referência externa)
    r2_folds = por_modelo["rlm"]["fora_amostra"]["r_quadrado"]["media"]
    assert r2_folds == pytest.approx(0.110, abs=1e-3)
    assert por_modelo["rlm"]["oof"]["r_quadrado"] == pytest.approx(0.136, abs=1e-3)
    assert por_modelo["rlm_bc"]["oof"]["r_quadrado"] < 0  # São Paulo (ESTADO §4.6)


def test_rf_do_tcc_perde_dois_tercos_do_r2_fora_da_amostra(X_y: tuple[Any, Any]) -> None:
    X, y = X_y
    rf = comparar_modelos(X, y, COLUNAS, TCC, ["rf_tcc"])["resultados"][0]

    assert rf["dentro_amostra"]["r_quadrado"] == pytest.approx(0.734, abs=1e-3)
    assert rf["fora_amostra"]["r_quadrado"]["media"] == pytest.approx(0.221, abs=1e-3)


def test_multinivel_entra_na_comparacao_com_a_pca_de_cada_fold(amostra_bruta_2010: Any) -> None:
    # O previsor do multinível (aqui com o MixedLM do statsmodels no lugar do Julia) nas
    # mesmas partições: só o treino ajusta a PCA, o λ e o modelo, e a UF dá vantagem fora
    # da amostra sobre a RLM, que não a recebe
    from auxiliares import ajustar_misto_statsmodels

    from novos_fatores_violencia.machine_learning.mixed_models_regression import (
        codificar_grupos,
        previsor_multinivel,
    )
    from novos_fatores_violencia.machine_learning.validacao import comparar_previsores

    dados = amostra_bruta_2010.dados
    espec = ESPECIFICACOES["tcc"]
    colunas = list(espec.variaveis())
    X = dados.select(colunas).to_numpy().astype(np.float64)
    y = dados.get_column("taxa_mvi").to_numpy().astype(np.float64)
    grupos, _ = codificar_grupos(dados.get_column("uf").to_list())
    linhas_vistas: list[int] = []

    def _fabrica(e: Any) -> Any:
        emprego = [list(e.temas).index("emprego")]
        prever = previsor_multinivel(ajustar_misto_statsmodels, grupos, emprego)

        def _espiao(treino: Any, F_t: Any, y_t: Any, linhas: Any, F_p: Any) -> Any:
            linhas_vistas.append(int(treino.size))
            return prever(treino, F_t, y_t, linhas, F_p)

        return _espiao

    resultado = comparar_previsores(
        X, y, colunas, {"tcc": Especificacao(espec.temas, espec.ancoras)},
        {"rlmm_bc": _fabrica, "rlm": _fabrica_rlm()},
    )

    multinivel, rlm = resultado["resultados"]
    assert multinivel["modelo"] == "rlmm_bc" and rlm["modelo"] == "rlm"
    # 1 ajuste na amostra inteira (282) e 15 nos treinos dos folds (225 ou 226 linhas)
    assert linhas_vistas[0] == 282 and set(linhas_vistas[1:]) <= {225, 226}
    assert len(linhas_vistas) == 16
    r2_fora = {r["modelo"]: r["fora_amostra"]["r_quadrado"]["media"] for r in (multinivel, rlm)}
    assert r2_fora["rlmm_bc"] > r2_fora["rlm"]


def _fabrica_rlm() -> Any:
    from novos_fatores_violencia.machine_learning.validacao import _fabrica_do_modelo

    return _fabrica_do_modelo("rlm")

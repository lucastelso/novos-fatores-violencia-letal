from typing import Any

import numpy as np
import polars as pl
import pytest
from scipy.special import inv_boxcox

from novos_fatores_violencia.machine_learning.regression_models import (
    TRANSFORMATIONS,
    LinearRegressionEngine,
    reverter_y,
    transformar_com_lambda,
    transformar_y,
)

FATORES = [
    "fator_pobreza_desigualdade",
    "fator_infraestrutura",
    "fator_educacao",
    "fator_emprego",
    "fator_populacao",
]


def ajustar(fatores: pl.DataFrame, transformacao: TRANSFORMATIONS) -> dict[str, Any]:
    engine = LinearRegressionEngine()
    engine.fit(
        X=fatores.select(FATORES).to_numpy(),
        y=fatores["taxa_violencia"].to_numpy(),
        feature_names=FATORES,
        transformation=transformacao,
    )
    return engine.extract_api_metrics()


def test_rlm_reproduz_o_notebook_legado(fatores_2010: pl.DataFrame) -> None:
    metricas = ajustar(fatores_2010, "nenhuma")

    # modelos_parametricos.ipynb, célula 9 (statsmodels.OLS.from_formula, legado)
    assert metricas["parametros"]["coeficientes"] == pytest.approx(
        {
            "Intercepto": 31.6083,
            "fator_pobreza_desigualdade": 1.1703,
            "fator_infraestrutura": 0.6638,
            "fator_educacao": -2.0461,
            "fator_emprego": -10.8367,
            "fator_populacao": 6.0415,
        },
        abs=1e-4,
    )
    assert metricas["qualidade_ajuste"]["r_quadrado"] == pytest.approx(0.2118, abs=1e-4)


def test_rlm_boxcox_estima_o_mesmo_lambda_do_legado(fatores_2010: pl.DataFrame) -> None:
    metricas = ajustar(fatores_2010, "boxcox")

    # λ de boxcox(y + 1) e R² do RLM-BC reproduzidos com o venv legado
    assert metricas["metadados"]["lambda_boxcox"] == pytest.approx(0.2138, abs=1e-4)
    assert metricas["qualidade_ajuste"]["r_quadrado"] == pytest.approx(0.2288, abs=1e-4)


# Tabelas 8 e 9 do ESTUDO_2010.pdf, reproduzidas em 06/12 com os fatores versionados.
# MSE e RMSE usam ŷ revertido para a escala da taxa; o R² da Tabela 9 é o da escala do
# ajuste (transformada), e o MSE, o da escala da taxa.
TABELA_8_9 = {
    # transformação: (SW, p SW, BP, p BP, MSE, RMSE, R² do ajuste)
    "nenhuma": (0.910, None, 9.491, 0.091, 400.89, 20.02, 0.212),
    "ln": (0.979, None, 6.131, 0.294, 432.87, 20.81, 0.218),
    "boxcox": (0.991, 0.102, 6.736, 0.241, 419.25, 20.48, 0.229),
}


def ajustar_sw(fatores: pl.DataFrame, transformacao: TRANSFORMATIONS) -> dict[str, Any]:
    engine = LinearRegressionEngine()
    engine.fit(
        X=fatores.select(FATORES).to_numpy(),
        y=fatores["taxa_violencia"].to_numpy(),
        feature_names=FATORES,
        transformation=transformacao,
        test_norm="shapiro-wilk",
    )
    return engine.extract_api_metrics()


@pytest.mark.parametrize("transformacao", list(TABELA_8_9))
def test_reproduz_as_tabelas_8_e_9(
    fatores_2010: pl.DataFrame, transformacao: TRANSFORMATIONS
) -> None:
    sw, p_sw, bp, p_bp, mse, rmse, r2 = TABELA_8_9[transformacao]
    metricas = ajustar_sw(fatores_2010, transformacao)

    normalidade = metricas["diagnosticos"]["normalidade"]["shapiro_wilk"]
    assert normalidade["estatistica"] == pytest.approx(sw, abs=5e-4)
    if p_sw is not None:
        assert normalidade["p_valor"] == pytest.approx(p_sw, abs=5e-4)
    else:
        assert normalidade["p_valor"] < 5e-4  # "0,000" na tabela
    # Breusch-Pagan na versão de Koenker (padrão do statsmodels, como no TCC)
    hetero = metricas["diagnosticos"]["heterocedasticidade"]
    assert hetero["estatistica"] == pytest.approx(bp, abs=5e-4)
    assert hetero["p_valor"] == pytest.approx(p_bp, abs=5e-4)
    escala_taxa = metricas["qualidade_ajuste"]["escala_taxa"]
    assert escala_taxa["mse"] == pytest.approx(mse, abs=5e-3)
    assert escala_taxa["rmse"] == pytest.approx(rmse, abs=5e-3)
    assert metricas["qualidade_ajuste"]["r_quadrado"] == pytest.approx(r2, abs=5e-4)


def test_r2_na_escala_da_taxa_mostra_que_a_transformacao_nao_melhora_o_ajuste(
    fatores_2010: pl.DataFrame,
) -> None:
    # Achado de 06/12: na escala da taxa, Log-RLM e RLM-BC ajustam pior que o RLM
    r2 = {t: ajustar(fatores_2010, t)["qualidade_ajuste"]["escala_taxa"]["r_quadrado"]
          for t in ("nenhuma", "ln", "boxcox")}
    assert r2["nenhuma"] == pytest.approx(0.2118, abs=1e-4)
    assert r2["ln"] == pytest.approx(0.1489, abs=1e-4)
    assert r2["boxcox"] == pytest.approx(0.1757, abs=1e-4)


# Tabela 10 do ESTUDO_2010.pdf ("coeficientes normalizados"). O PDF arredondou cada β a
# 3 casas antes de reverter (exp(3,238) − 1 = 24,483; sem arredondar, 24,473): daí a
# tolerância de 0,011 nos interceptos.
TABELA_10 = {
    "ln": [24.483, 0.058, 0.047, -0.064, -0.297, 0.235],
    "boxcox": [25.978, 0.117, 0.087, -0.125, -0.534, 0.487],
}


@pytest.mark.parametrize("transformacao", list(TABELA_10))
def test_replicacao_tcc_reproduz_a_tabela_10(
    fatores_2010: pl.DataFrame, transformacao: TRANSFORMATIONS
) -> None:
    replicacao = ajustar(fatores_2010, transformacao)["parametros"]["replicacao_tcc"]
    # Ordem da Tabela 10: Pobreza, Infraestrutura, Educação, Emprego, População (= FATORES)
    esperado = TABELA_10[transformacao]
    assert replicacao["Intercepto"] == pytest.approx(esperado[0], abs=0.011)
    assert [replicacao[f] for f in FATORES] == pytest.approx(esperado[1:], abs=1.5e-3)


def test_sem_transformacao_ame_e_o_proprio_beta(fatores_2010: pl.DataFrame) -> None:
    parametros = ajustar(fatores_2010, "nenhuma")["parametros"]

    for fator in FATORES:
        efeito = parametros["efeito_marginal_medio"][fator]
        assert efeito["ame"] == pytest.approx(parametros["coeficientes"][fator], abs=1e-12)
        assert efeito["erro_padrao"] == pytest.approx(parametros["erros_padrao"][fator], abs=1e-12)
        assert parametros["replicacao_tcc"][fator] == pytest.approx(
            parametros["coeficientes"][fator], abs=1e-12
        )


@pytest.mark.parametrize("transformacao", ["boxcox", "ln", "log10"])
def test_ame_e_erro_padrao_batem_com_a_derivacao_numerica(
    fatores_2010: pl.DataFrame, transformacao: TRANSFORMATIONS
) -> None:
    X = fatores_2010.select(FATORES).to_numpy()
    engine = LinearRegressionEngine().fit(
        X, fatores_2010["taxa_violencia"].to_numpy(), FATORES,
        transformation=transformacao, cov_type="HC3",
    )
    modelo = engine.modelo_treinado
    beta = np.asarray(modelo.params)
    Xc = np.column_stack([np.ones(len(X)), X])
    lam = engine.lambda_bc

    def ame_numerico(b: np.ndarray) -> np.ndarray:
        # Média da derivada de ŷᵢ = g(xᵢ'b) em cada fator, por diferenças centrais
        h = 1e-6
        efeitos = []
        for j in range(1, b.size):
            mais, menos = Xc.copy(), Xc.copy()
            mais[:, j] += h
            menos[:, j] -= h
            diferenca = reverter_y(mais @ b, transformacao, lam) - reverter_y(
                menos @ b, transformacao, lam
            )
            efeitos.append(np.mean(diferenca) / (2 * h))
        return np.array(efeitos)

    # Gradiente numérico do AME em β e variância pelo método delta
    passo = 1e-5
    jacobiano = np.column_stack([
        (ame_numerico(beta + passo * e) - ame_numerico(beta - passo * e)) / (2 * passo)
        for e in np.eye(beta.size)
    ])
    ep_numerico = np.sqrt(np.diag(jacobiano @ modelo.cov_params() @ jacobiano.T))

    efeitos = engine.extract_api_metrics()["parametros"]["efeito_marginal_medio"]
    ame = [efeitos[f]["ame"] for f in FATORES]
    assert ame == pytest.approx(list(ame_numerico(beta)), rel=1e-5)
    assert [efeitos[f]["erro_padrao"] for f in FATORES] == pytest.approx(
        list(ep_numerico), rel=1e-4
    )


def test_observado_previsto_esta_na_escala_da_taxa(fatores_2010: pl.DataFrame) -> None:
    engine = LinearRegressionEngine().fit(
        fatores_2010.select(FATORES).to_numpy(),
        fatores_2010["taxa_violencia"].to_numpy(),
        FATORES,
        labels=["A"] * fatores_2010.height,
        transformation="boxcox",
        codigos=fatores_2010["cod"].to_list(),
    )
    pontos = engine.extract_api_metrics()["vetores_plot"]["observado_previsto"]

    assert len(pontos) == 282
    assert pontos[0]["cod_ibge"] == fatores_2010["cod"][0]
    assert [p["observado"] for p in pontos] == fatores_2010["taxa_violencia"].to_list()
    esperado = inv_boxcox(np.asarray(engine.modelo_treinado.fittedvalues), engine.lambda_bc) - 1
    np.testing.assert_allclose([p["previsto"] for p in pontos], esperado, rtol=1e-12)


def test_lambda_zero_nao_vira_none(fatores_2010: pl.DataFrame) -> None:
    # Regressão: `if self.lambda_bc` descartava λ = 0 (roadmap 2.6b, ESTADO B7)
    engine = LinearRegressionEngine().fit(
        fatores_2010.select(FATORES).to_numpy(),
        fatores_2010["taxa_violencia"].to_numpy(),
        FATORES,
        transformation="boxcox",
    )
    engine.lambda_bc = 0.0

    metricas = engine.extract_api_metrics()

    assert metricas["metadados"]["lambda_boxcox"] == 0.0
    # Com λ = 0, a Box-Cox é o ln: a reversão é exp(z) − 1
    z = np.asarray(engine.modelo_treinado.fittedvalues)
    previsto = [p["previsto"] for p in metricas["vetores_plot"]["observado_previsto"]]
    np.testing.assert_allclose(previsto, np.exp(z) - 1, rtol=1e-12)


def test_transformacao_com_lambda_do_treino_reproduz_a_do_ajuste() -> None:
    y = np.random.default_rng(3).gamma(2.0, 15.0, size=200)
    transformado, lam = transformar_y(y, "boxcox")

    assert lam is not None
    np.testing.assert_allclose(transformar_com_lambda(y, "boxcox", lam), transformado, rtol=1e-12)
    np.testing.assert_allclose(reverter_y(transformado, "boxcox", lam), y, rtol=1e-10)

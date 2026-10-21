from typing import Any

import polars as pl
import pytest

from novos_fatores_violencia.machine_learning.regression_models import (
    TRANSFORMATIONS,
    LinearRegressionEngine,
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

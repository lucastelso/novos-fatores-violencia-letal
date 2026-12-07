"""Workers de regressão linear (OLS). Contrato em workers/__init__.py."""

from typing import Any

import numpy as np
import numpy.typing as npt

from novos_fatores_violencia.machine_learning.regression_models import (
    COV_TYPES,
    TESTS_NORMALIDADE,
    TRANSFORMATIONS,
    LinearRegressionEngine,
)


def worker_ols_treinamento(
    X: npt.NDArray[np.float64],
    y: npt.NDArray[np.float64],
    feature_names: list[str],
    labels: list[str],
    transformation: TRANSFORMATIONS,
    cov_type: COV_TYPES,
    test_norm: TESTS_NORMALIDADE,
    codigos: list[int] | None = None,
) -> dict[str, Any]:
    """
    Função PURA. Roda isolada num worker do pool: ajusta o OLS e devolve o payload
    da API (dicionário de tipos nativos). `codigos` (IBGE) acompanham os rótulos nos
    vetores dos gráficos.
    """
    engine = LinearRegressionEngine()
    engine.fit(
        X=X,
        y=y,
        feature_names=feature_names,
        labels=labels,
        transformation=transformation,
        cov_type=cov_type,
        test_norm=test_norm,
        codigos=codigos,
    )
    return engine.extract_api_metrics()

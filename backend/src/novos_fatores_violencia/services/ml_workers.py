import os
from typing import Any

import numpy as np
import numpy.typing as npt
from threadpoolctl import threadpool_limits

from novos_fatores_violencia.machine_learning.regression_models import (
    COV_TYPES,
    TESTS_NORMALIDADE,
    TRANSFORMATIONS,
    LinearRegressionEngine,
)


def limitar_threads_blas() -> None:
    """
    Initializer do ProcessPool: uma thread de BLAS/OpenMP por worker, para que
    N workers não disputem N × CPUs threads de álgebra linear. As variáveis de
    ambiente valem para bibliotecas carregadas depois; threadpool_limits, para as
    já carregadas (numpy e scipy, importados junto com este módulo).
    """
    for variavel in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[variavel] = "1"
    threadpool_limits(limits=1)


def worker_ols_treinamento(
    X: npt.NDArray[np.float64],
    y: npt.NDArray[np.float64],
    feature_names: list[str],
    labels: list[str],
    transformation: TRANSFORMATIONS,
    cov_type: COV_TYPES,
    test_norm: TESTS_NORMALIDADE,
) -> dict[str, Any]:
    """
    Função PURA. Roda isolada em um Core da CPU.
    Nasce, processa a matemática do negócio, devolve o dicionário e morre.
    """
    engine = LinearRegressionEngine()
    engine.fit(
        X=X,
        y=y,
        feature_names=feature_names,
        labels=labels,
        transformation=transformation,
        cov_type=cov_type,
        test_norm=test_norm
    )

    return engine.extract_api_metrics()

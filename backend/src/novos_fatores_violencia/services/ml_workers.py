import numpy as np
from typing import Dict, Any

from novos_fatores_violencia.machine_learning.regression_models import LinearRegressionEngine

def worker_ols_treinamento(
    X: np.ndarray, 
    y: np.ndarray, 
    feature_names: list[str],
    labels: list[str],
    transformation,
    cov_type,
    test_norm
) -> Dict[str, Any]:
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
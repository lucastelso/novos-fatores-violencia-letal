"""
Random Forest Regressor do estudo.

O modelo do TCC (`modelo_rf_683.pkl`, scikit-learn 1.5.2) foi treinado com os
hiperparâmetros abaixo em 265 dos 282 municípios: `train_test_split(train_size=0.94,
random_state=42)` sobre as linhas ordenadas por código IBGE (a ordem de
`fatores_pca.parquet`). O scikit-learn 1.9 reproduz as previsões do pickle com
|Δ| < 10⁻¹³ (verificado em 06/12/2026). A busca que gerou esses valores não está no
código legado; no notebook, o modelo foi escolhido pelo R² do conjunto de teste
(ESTADO §4.7).
"""

from collections.abc import Mapping
from typing import Any, Final

from sklearn.ensemble import RandomForestRegressor

HIPERPARAMETROS_TCC: Final[dict[str, Any]] = {
    "n_estimators": 313,
    "max_depth": 36,
    "max_features": 1,
    "min_samples_split": 3,
    "min_samples_leaf": 2,
    "ccp_alpha": 0.31051051051051054,
    "bootstrap": True,
}
SEMENTE_TCC: Final = 42
# Fração de treino da partição do TCC (265 treino / 17 teste em 282)
TREINO_TCC: Final = 0.94


def novo_random_forest(
    hiperparametros: Mapping[str, Any] = HIPERPARAMETROS_TCC, random_state: int = SEMENTE_TCC
) -> RandomForestRegressor:
    """RF com `n_jobs=1`: dentro do pool, o paralelismo é dos workers, não do sklearn."""
    return RandomForestRegressor(**hiperparametros, random_state=random_state, n_jobs=1)

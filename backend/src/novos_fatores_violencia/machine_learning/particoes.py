"""
Partições comuns da validação cruzada (roadmap 4.8): todos os modelos são avaliados nos
mesmos folds, sobre a amostra ordenada por código IBGE.
"""

from typing import Final

import numpy as np
import numpy.typing as npt
from sklearn.model_selection import RepeatedKFold

Particoes = list[tuple[npt.NDArray[np.intp], npt.NDArray[np.intp]]]

N_FOLDS: Final = 5
N_REPETICOES: Final = 3
SEMENTE_CV: Final = 42


def particoes(
    n: int, n_folds: int = N_FOLDS, n_repeticoes: int = N_REPETICOES, semente: int = SEMENTE_CV
) -> Particoes:
    """Índices (treino, teste) de cada fold, na ordem repetição × fold."""
    divisor = RepeatedKFold(n_splits=n_folds, n_repeats=n_repeticoes, random_state=semente)
    return list(divisor.split(np.arange(n)))

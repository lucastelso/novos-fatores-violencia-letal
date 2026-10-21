import numpy as np
import numpy.typing as npt
import polars as pl
import pytest
import statsmodels.api as sm
from scipy import stats

from novos_fatores_violencia.utils.statstests import teste_shapiro_francia

FATORES = [
    "fator_pobreza_desigualdade",
    "fator_infraestrutura",
    "fator_educacao",
    "fator_emprego",
    "fator_populacao",
]


def residuos_ols(y: npt.NDArray[np.float64], fatores: pl.DataFrame) -> npt.NDArray[np.float64]:
    X = sm.add_constant(fatores.select(FATORES).to_numpy())
    residuos: npt.NDArray[np.float64] = sm.OLS(y, X).fit().resid
    return residuos


@pytest.mark.parametrize(
    ("transformacao", "w_esperado", "p_esperado"),
    [
        # statstests 1.0.9 no notebook legado (modelos_parametricos.ipynb, células 8, 11 e 13)
        ("nenhuma", 0.9096, 1.4042e-10),
        ("log1p", 0.9756, 1.9737e-04),
        ("boxcox", 0.9898, 4.4005e-02),
    ],
)
def test_shapiro_francia_reproduz_o_statstests(
    fatores_2010: pl.DataFrame, transformacao: str, w_esperado: float, p_esperado: float
) -> None:
    y = fatores_2010["taxa_violencia"].to_numpy()
    if transformacao == "log1p":
        y = np.log1p(y)
    elif transformacao == "boxcox":
        y = stats.boxcox(y + 1)[0]

    w, p = teste_shapiro_francia(residuos_ols(y, fatores_2010))

    assert w == pytest.approx(w_esperado, abs=5e-5)
    assert p == pytest.approx(p_esperado, rel=1e-3)


@pytest.mark.parametrize("n", [4, 5001])
def test_shapiro_francia_recusa_n_fora_da_aproximacao_de_royston(n: int) -> None:
    with pytest.raises(ValueError, match="5 <= n <= 5000"):
        teste_shapiro_francia(np.random.default_rng(42).normal(size=n))

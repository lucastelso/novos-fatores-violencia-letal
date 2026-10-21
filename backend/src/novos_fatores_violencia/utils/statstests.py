import numpy as np
import numpy.typing as npt
import statsmodels.api as sm
from scipy import stats
from statsmodels.stats.diagnostic import het_breuschpagan
from statsmodels.stats.outliers_influence import variance_inflation_factor


def teste_jarque_bera(residuos: npt.NDArray[np.float64]) -> tuple[float, float]:
    """
    É mais adequado que o Shapiro-Wilk ou Shapiro-Francia
    para N > 5000 (todos os municípios).

    Retorna: (Estatística JB, p-valor)
    """
    jb_stat, p_valor, _, _ = sm.stats.stattools.jarque_bera(residuos)
    return float(jb_stat), float(p_valor)

def teste_shapiro_wilk(residuos: npt.NDArray[np.float64]) -> tuple[float, float]:
    """Retorna: (Estatística W, p-valor)"""
    w_stat, p_valor = stats.shapiro(residuos)
    return float(w_stat), float(p_valor)

def teste_breusch_pagan(
    residuos: npt.NDArray[np.float64], matriz_x_com_constante: npt.NDArray[np.float64]
) -> tuple[float, float]:
    """
    Testa heterocedasticidade.
    Retorna a estatística LM (Lagrange Multiplier) e seu p-valor.
    """
    lm_stat, lm_pvalue, _, _ = het_breuschpagan(residuos, matriz_x_com_constante)
    return float(lm_stat), float(lm_pvalue)

def teste_vif(matriz_x: npt.NDArray[np.float64], feature_names: list[str]) -> dict[str, float]:
    """
    Testa a multicolinearidade (Variance Inflation Factor) operando 100% em NumPy.
    Valores > 10 indicam colinearidade severa.
    """
    vif_dict = {}

    for i, col in enumerate(feature_names):
        if col != 'Intercepto':
            vif_valor = variance_inflation_factor(matriz_x, i)
            vif_dict[col] = float(vif_valor)

    return vif_dict

def teste_shapiro_francia(residuos: npt.NDArray[np.float64]) -> tuple[float, float]:
    """
    Teste de Shapiro-Francia (W'): correlação ao quadrado entre a amostra
    ordenada e os escores normais de Blom, (i - 3/8) / (n + 1/4).
    P-valor pela aproximação de Royston (1993), válida para 5 <= n <= 5000;
    é a mesma fórmula do pacote statstests usado no estudo de 2010.

    Retorna: (Estatística W', p-valor)
    """
    x = np.sort(np.asarray(residuos, dtype=np.float64))
    n = x.size
    if not 5 <= n <= 5000:
        raise ValueError(f"Shapiro-Francia exige 5 <= n <= 5000 (n = {n}).")

    escores = stats.norm.ppf((np.arange(1, n + 1) - 3 / 8) / (n + 1 / 4))
    w_linha = float(np.corrcoef(x, escores)[0, 1] ** 2)

    u = np.log(n)
    v = np.log(u)
    mu = -1.2725 + 1.0521 * (v - u)
    sigma = 1.0308 - 0.26758 * (v + 2 / u)
    z = (np.log(1 - w_linha) - mu) / sigma

    # P-valor = probabilidade na cauda superior da normal
    return w_linha, float(stats.norm.sf(z))

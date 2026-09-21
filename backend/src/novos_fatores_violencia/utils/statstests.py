import numpy as np
from typing import Dict, Tuple
import statsmodels.api as sm
from statsmodels.stats.diagnostic import het_breuschpagan
from statsmodels.stats.outliers_influence import variance_inflation_factor
from scipy import stats

def teste_jarque_bera(residuos: np.ndarray) -> Tuple[float, float]:
    """
    É mais adequado que o Shapiro-Wilk ou Shapiro-Francia 
    para N > 5000 (todos os municípios).
    
    Retorna: (Estatística JB, p-valor)
    """
    jb_stat, p_valor, _, _ = sm.stats.stattools.jarque_bera(residuos)
    return float(jb_stat), float(p_valor)

def teste_shapiro_wilk(residuos: np.ndarray) -> Tuple[float, float]:
    """Retorna: (Estatística W, p-valor)"""
    w_stat, p_valor = stats.shapiro(residuos)
    return float(w_stat), float(p_valor)

def teste_breusch_pagan(residuos: np.ndarray, matriz_x_com_constante: np.ndarray) -> Tuple[float, float]:
    """
    Testa heterocedasticidade. 
    Retorna a estatística LM (Lagrange Multiplier) e seu p-valor.
    """
    lm_stat, lm_pvalue, f_stat, f_pvalue = het_breuschpagan(residuos, matriz_x_com_constante)
    return float(lm_stat), float(lm_pvalue)

def teste_vif(matriz_x: np.ndarray, feature_names: list[str]) -> Dict[str, float]:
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

def teste_shapiro_francia(residuos: np.ndarray) -> Tuple[float, float]:
    """
    Implementação do Teste de Shapiro-Francia (W').
    Calcula a estatística W' baseada na correlação ao quadrado dos escores normais.
    Nota: O p-valor usa uma aproximação de Royston (1993) simplificada.
    Para N > 5000, o p-valor tende a 0.
    """
    n = len(residuos)
    
    residuos_ordenados = np.sort(residuos)
    
    # Gera os escores normais teóricos (Normal Scores da scipy)
    # A função probplot já faz o trabalho sujo de calcular a estatística de ordem
    (_, _), (_, _, r) = stats.probplot(residuos_ordenados, dist="norm")
    
    # A estatística W' do Shapiro-Francia é literalmente o R quadrado do probplot
    w_linha = float(r ** 2)
    
    # O cálculo EXATO do p-valor de Royston exige tabelas pré-computadas complexas.
    # Mas é possível aproximá-lo usando a transformação logarítmica de Royston:
    nu = np.log(n)
    u = np.log(nu) - nu
    mu = -1.2725 + 1.0521 * u
    sigma = 1.0308 - 0.26758 * u
    
    z = (np.log(1 - w_linha) - mu) / sigma
    
    # P-valor = probabilidade na cauda superior da normal
    p_valor = float(stats.norm.sf(z))
    
    return w_linha, p_valor
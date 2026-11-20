import numpy as np
from typing import Literal, Dict, Any, Optional, cast
import statsmodels.api as sm 
from scipy import stats

from novos_fatores_violencia.utils.statstests import (
    teste_shapiro_wilk, 
    teste_jarque_bera,
    teste_breusch_pagan,
    teste_vif,
    teste_shapiro_francia
)

TRANSFORMATIONS = Literal['boxcox', 'log10', 'ln', 'nenhuma']
TESTS_NORMALIDADE = Literal['shapiro-wilk', 'shapiro-francia', 'nenhum']
COV_TYPES = Literal['nonrobust', 'HC0', 'HC1', 'HC2', 'HC3']

class LinearRegressionEngine:
    def __init__(self):
        self.modelo_treinado = None
        self.transformation_used: str = 'nenhuma'
        self.cov_type_used: str = 'nonrobust'
        self.lambda_bc: Optional[float] = None
        self.feature_names: list[str] = []
        self.labels: list[str] = []
        self.diagnosticos: Dict[str, Any] = {}

    def _aplicar_transformacao(self, y: np.ndarray, transform_type: TRANSFORMATIONS) -> np.ndarray:
        if transform_type == 'nenhuma':
            return y
        elif transform_type == 'log10':
            return np.log10(y + 1)
        elif transform_type == 'ln':
            return np.log(y + 1)
        elif transform_type == 'boxcox':
            resultado_boxcox = cast(tuple[np.ndarray, float], stats.boxcox(y + 1))
            
            y_transf = resultado_boxcox[0]
            self.lambda_bc = float(resultado_boxcox[1])
            
            return np.asarray(y_transf)
        else:
            raise ValueError(f"Transformação {transform_type} não suportada.")

    def fit(
            self, 
            X: np.ndarray, 
            y: np.ndarray, 
            feature_names: list[str],
            labels: list[str] | None = None, # NOVO: Nome das unidades (ex: 'Salvador - BA')
            transformation: TRANSFORMATIONS = 'nenhuma', 
            test_norm: TESTS_NORMALIDADE = 'shapiro-francia',
            cov_type: COV_TYPES = 'nonrobust'
        ):
        
        self.transformation_used = transformation
        self.cov_type_used = cov_type
        
        # Garante que temos rótulos para os gráficos. Se não vier, usa o índice.
        self.labels = labels if labels is not None else [f"ID-{i}" for i in range(len(y))]
        
        y_transf = self._aplicar_transformacao(y, transformation)

        X_com_constante = sm.add_constant(X)
        self.feature_names = ['Intercepto'] + feature_names

        self.modelo_treinado = sm.OLS(y_transf, X_com_constante).fit(cov_type=cov_type)
        residuos = self.modelo_treinado.resid

        # ==========================================
        # DIAGNÓSTICOS
        # ==========================================
        self.diagnosticos = {}
        
        jb_stat, jb_pval = teste_jarque_bera(residuos)
        self.diagnosticos['normalidade'] = {
            'jarque_bera': {'estatistica': jb_stat, 'p_valor': jb_pval}
        }

        if test_norm == 'shapiro-wilk':
            sw_stat, sw_pval = teste_shapiro_wilk(residuos)
            self.diagnosticos['normalidade']['shapiro_wilk'] = {'estatistica': sw_stat, 'p_valor': sw_pval}
        elif test_norm == 'shapiro-francia':
            sf_stat, sf_pval = teste_shapiro_francia(residuos)
            self.diagnosticos['normalidade']['shapiro_francia'] = {'estatistica': sf_stat, 'p_valor': sf_pval}

        bp_stat, bp_pval = teste_breusch_pagan(residuos, X_com_constante)
        self.diagnosticos['heterocedasticidade'] = {'teste': 'Breusch-Pagan', 'estatistica': bp_stat, 'p_valor': bp_pval}

        self.diagnosticos['vif'] = teste_vif(X_com_constante, self.feature_names)

        return self

    def extract_api_metrics(self) -> Dict[str, Any]:
        if self.modelo_treinado is None:
            raise ValueError("Execute .fit() antes de extrair as métricas.")

        coeficientes = dict(zip(self.feature_names, self.modelo_treinado.params))
        erros_padrao = dict(zip(self.feature_names, self.modelo_treinado.bse))
        p_valores_coefs = dict(zip(self.feature_names, self.modelo_treinado.pvalues))

        # ==========================================
        # GERAÇÃO DOS VETORES PARA OS GRÁFICOS (REACT)
        # ==========================================
        fitted = self.modelo_treinado.fittedvalues
        resid = self.modelo_treinado.resid
        
        # Dados pareados para o Scatterplot (Heterocedasticidade) e Histograma
        dispersao_residuos = [
            {
                "unidade": self.labels[i],
                "ajustado": float(fitted[i]),
                "residuo": float(resid[i])
            }
            for i in range(len(fitted))
        ]

        # Dados matemáticos para o Q-Q Plot (Normalidade Visual)
        # scipy.stats.probplot gera os quantis teóricos perfeitos
        (quantis_teoricos, residuos_ordenados), _ = stats.probplot(resid, dist="norm")
        
        qq_plot_data = [
            {
                "quantil_teorico": float(q), 
                "residuo_observado": float(r)
            }
            for q, r in zip(quantis_teoricos, residuos_ordenados)
        ]

        payload = {
            "metadados": {
                "transformacao_y": self.transformation_used,
                "lambda_boxcox": float(self.lambda_bc) if self.lambda_bc else None,
                "covariancia_tipo": self.cov_type_used,
                "n_observacoes": int(self.modelo_treinado.nobs),
                "graus_liberdade_residuos": int(self.modelo_treinado.df_resid)
            },
            "qualidade_ajuste": {
                "r_quadrado": float(self.modelo_treinado.rsquared),
                "r_quadrado_ajustado": float(self.modelo_treinado.rsquared_adj),
                "f_estatistica": float(self.modelo_treinado.fvalue) if not np.isnan(self.modelo_treinado.fvalue) else None,
                "f_p_valor": float(self.modelo_treinado.f_pvalue) if not np.isnan(self.modelo_treinado.f_pvalue) else None,
                "log_verossimilhanca": float(self.modelo_treinado.llf),
                "aic": float(self.modelo_treinado.aic),
                "bic": float(self.modelo_treinado.bic)
            },
            "parametros": {
                "coeficientes": {k: float(v) for k, v in coeficientes.items()},
                "erros_padrao": {k: float(v) for k, v in erros_padrao.items()},
                "p_valores": {k: float(v) for k, v in p_valores_coefs.items()}
            },
            "diagnosticos": self.diagnosticos,
            "vetores_plot": {
                "dispersao_residuos": dispersao_residuos,
                "qq_plot": qq_plot_data
            }
        }

        return payload
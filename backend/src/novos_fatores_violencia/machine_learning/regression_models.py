"""
Regressão linear (OLS) com transformação opcional de y e diagnósticos.

Os coeficientes são estimados na escala transformada (como no TCC). Para o gráfico
y × ŷ e para comparar modelos com transformações diferentes, as previsões são revertidas
para a escala da taxa (`reverter_y`) e as métricas são recalculadas nela (Tabela 9 do
estudo). O efeito de cada fator na escala da taxa é o efeito marginal médio (AME),
com erro-padrão pelo método delta; a "replicação do TCC" repete a Tabela 10 (inversa da
transformação aplicada a cada coeficiente), só para conferência.

As funções de transformação ficam no nível do módulo para a validação cruzada e a
seleção de variáveis usarem as mesmas.
"""

from typing import Any, Literal, cast

import numpy as np
import numpy.typing as npt
import statsmodels.api as sm
from scipy import stats
from scipy.special import inv_boxcox

from novos_fatores_violencia.machine_learning.autocorrelacao_espacial import (
    K_VIZINHOS_PADRAO,
    diagnostico_espacial,
)
from novos_fatores_violencia.machine_learning.ressalvas import (
    RESSALVA_MORAN,
    RESSALVA_REPLICACAO_TCC,
    RESSALVA_REVERSAO,
    RESSALVAS_GERAIS,
)
from novos_fatores_violencia.utils.statstests import (
    teste_breusch_pagan,
    teste_jarque_bera,
    teste_shapiro_francia,
    teste_shapiro_wilk,
    teste_vif,
)

TRANSFORMATIONS = Literal['boxcox', 'log10', 'ln', 'nenhuma']
TESTS_NORMALIDADE = Literal['shapiro-wilk', 'shapiro-francia', 'nenhum']
COV_TYPES = Literal['nonrobust', 'HC0', 'HC1', 'HC2', 'HC3']

Vetor = npt.NDArray[np.float64]
Matriz = npt.NDArray[np.float64]

NIVEL_IC = 0.95


def transformar_y(y: Vetor, transformacao: TRANSFORMATIONS) -> tuple[Vetor, float | None]:
    """
    y na escala do ajuste e o λ da Box-Cox (None nas outras). Todas somam 1 antes do log
    para aceitar taxa zero, como no TCC. O λ é estimado em `y` inteiro: na validação
    cruzada, chame só com o y do treino.
    """
    if transformacao == 'nenhuma':
        return y, None
    if transformacao == 'log10':
        return np.log10(y + 1), None
    if transformacao == 'ln':
        return np.log(y + 1), None
    if transformacao == 'boxcox':
        transformado, lambda_bc = cast(tuple[Vetor, float], stats.boxcox(y + 1))
        return np.asarray(transformado, dtype=np.float64), float(lambda_bc)
    raise ValueError(f"Transformação {transformacao} não suportada.")


def transformar_com_lambda(
    y: Vetor, transformacao: TRANSFORMATIONS, lambda_bc: float | None
) -> Vetor:
    """Aplica uma transformação já ajustada (λ conhecido) a outro y, ex.: o do teste."""
    if transformacao == 'boxcox':
        if lambda_bc is None:
            raise ValueError("Box-Cox sem λ.")
        return np.asarray(stats.boxcox(y + 1, lmbda=lambda_bc), dtype=np.float64)
    return transformar_y(y, transformacao)[0]


def reverter_y(z: Vetor, transformacao: TRANSFORMATIONS, lambda_bc: float | None) -> Vetor:
    """Previsão na escala transformada → escala da taxa (reversão direta, sem correção)."""
    if transformacao == 'nenhuma':
        return z
    if transformacao == 'log10':
        return np.power(10.0, z) - 1
    if transformacao == 'ln':
        return np.exp(z) - 1
    if transformacao == 'boxcox':
        if lambda_bc is None:
            raise ValueError("Box-Cox sem λ.")
        return np.asarray(inv_boxcox(z, lambda_bc), dtype=np.float64) - 1
    raise ValueError(f"Transformação {transformacao} não suportada.")


def derivadas_reversao(
    z: Vetor, transformacao: TRANSFORMATIONS, lambda_bc: float | None
) -> tuple[Vetor, Vetor]:
    """1ª e 2ª derivadas de `reverter_y` em z (para o AME e o seu erro-padrão)."""
    if transformacao == 'nenhuma':
        return np.ones_like(z), np.zeros_like(z)
    if transformacao == 'ln':
        return np.exp(z), np.exp(z)
    if transformacao == 'log10':
        base = np.log(10.0) * np.power(10.0, z)
        return base, np.log(10.0) * base
    if transformacao == 'boxcox':
        if lambda_bc is None:
            raise ValueError("Box-Cox sem λ.")
        if lambda_bc == 0:
            return np.exp(z), np.exp(z)
        u = lambda_bc * z + 1
        return np.power(u, 1 / lambda_bc - 1), (1 - lambda_bc) * np.power(u, 1 / lambda_bc - 2)
    raise ValueError(f"Transformação {transformacao} não suportada.")


def efeito_marginal_medio(
    beta: Vetor,
    cov_beta: Matriz,
    X_com_constante: Matriz,
    transformacao: TRANSFORMATIONS,
    lambda_bc: float | None,
) -> tuple[Vetor, Vetor]:
    """
    AME de cada inclinação na escala da taxa e erro-padrão pelo método delta.

    Com ŷᵢ = g(xᵢ'β): AMEⱼ = βⱼ · média(g'(xᵢ'β)). O gradiente em β é
    ∂AMEⱼ/∂βₖ = 1{j=k} · média(g') + βⱼ · média(g''(xᵢ'β) · xᵢₖ), e
    Var(AME) = J Σ Jᵀ, com Σ a covariância de β (a do `cov_type` escolhido). Sem
    transformação, AME = β e o erro-padrão é o do β.
    """
    z = X_com_constante @ beta
    g1, g2 = derivadas_reversao(z, transformacao, lambda_bc)
    media_g1 = float(np.mean(g1))
    media_g2x = np.mean(g2[:, None] * X_com_constante, axis=0)
    inclinacoes = beta[1:]
    jacobiano = inclinacoes[:, None] * media_g2x[None, :]
    jacobiano[:, 1:] += media_g1 * np.eye(inclinacoes.size)
    variancia = np.einsum("ij,jk,ik->i", jacobiano, cov_beta, jacobiano)
    return inclinacoes * media_g1, np.sqrt(np.maximum(variancia, 0.0))


def replicacao_tcc(beta: Vetor, transformacao: TRANSFORMATIONS, lambda_bc: float | None) -> Vetor:
    """Tabela 10 do TCC: a reversão de y aplicada a cada coeficiente isoladamente."""
    return reverter_y(beta, transformacao, lambda_bc)


def metricas_escala_taxa(y: Vetor, previsto: Vetor) -> dict[str, float]:
    """MSE, RMSE, MAE, R² (1 − SQR/SQT) e corr² entre observado e previsto."""
    residuo = y - previsto
    sqr = float(residuo @ residuo)
    sqt = float(np.sum((y - y.mean()) ** 2))
    mse = sqr / y.size
    return {
        "mse": mse,
        "rmse": float(np.sqrt(mse)),
        "mae": float(np.mean(np.abs(residuo))),
        "r_quadrado": 1 - sqr / sqt,
        "corr_quadrado": float(np.corrcoef(y, previsto)[0, 1] ** 2),
    }


def _finito(valor: float) -> float | None:
    return float(valor) if np.isfinite(valor) else None


class LinearRegressionEngine:
    def __init__(self) -> None:
        self.modelo_treinado: Any = None
        self.transformation_used: TRANSFORMATIONS = 'nenhuma'
        self.cov_type_used: COV_TYPES = 'nonrobust'
        self.lambda_bc: float | None = None
        self.feature_names: list[str] = []
        self.labels: list[str] = []  # Nomes das unidades (ex.: 'Salvador - BA')
        self.codigos: list[int | None] = []
        self.diagnosticos: dict[str, Any] = {}
        self._y: Vetor = np.empty(0)
        self._X: Matriz = np.empty((0, 0))

    def fit(
        self,
        X: Matriz,
        y: Vetor,
        feature_names: list[str],
        labels: list[str] | None = None,
        transformation: TRANSFORMATIONS = 'nenhuma',
        test_norm: TESTS_NORMALIDADE = 'shapiro-francia',
        cov_type: COV_TYPES = 'nonrobust',
        codigos: list[int] | None = None,
        coordenadas: tuple[Vetor, Vetor] | None = None,
        k_vizinhos: int = K_VIZINHOS_PADRAO,
    ) -> "LinearRegressionEngine":
        """
        `labels` e `codigos` (código IBGE) identificam as unidades nos vetores dos
        gráficos; sem eles, a unidade vira "ID-i". `coordenadas` (latitude e longitude
        dos centroides, na ordem das linhas) ligam o I de Moran dos resíduos, com
        pesos dos `k_vizinhos` mais próximos; sem elas, o diagnóstico fica None.
        """
        self.transformation_used = transformation
        self.cov_type_used = cov_type
        self.labels = labels if labels is not None else [f"ID-{i}" for i in range(len(y))]
        self.codigos = list(codigos) if codigos is not None else [None] * len(y)
        self._y = np.asarray(y, dtype=np.float64)

        y_transf, self.lambda_bc = transformar_y(self._y, transformation)

        self._X = np.asarray(sm.add_constant(X, has_constant='add'), dtype=np.float64)
        self.feature_names = ['Intercepto'] + feature_names

        self.modelo_treinado = sm.OLS(y_transf, self._X).fit(cov_type=cov_type)
        residuos = self.modelo_treinado.resid

        # ==========================================
        # DIAGNÓSTICOS (na escala do ajuste)
        # ==========================================
        self.diagnosticos = {}

        jb_stat, jb_pval = teste_jarque_bera(residuos)
        self.diagnosticos['normalidade'] = {
            'jarque_bera': {'estatistica': jb_stat, 'p_valor': jb_pval}
        }

        if test_norm == 'shapiro-wilk':
            sw_stat, sw_pval = teste_shapiro_wilk(residuos)
            self.diagnosticos['normalidade']['shapiro_wilk'] = {
                'estatistica': sw_stat, 'p_valor': sw_pval
            }
        elif test_norm == 'shapiro-francia':
            sf_stat, sf_pval = teste_shapiro_francia(residuos)
            self.diagnosticos['normalidade']['shapiro_francia'] = {
                'estatistica': sf_stat, 'p_valor': sf_pval
            }

        bp_stat, bp_pval = teste_breusch_pagan(residuos, self._X)
        self.diagnosticos['heterocedasticidade'] = {
            'teste': 'Breusch-Pagan', 'estatistica': bp_stat, 'p_valor': bp_pval
        }

        self.diagnosticos['vif'] = teste_vif(self._X, self.feature_names)

        self.diagnosticos['autocorrelacao_espacial'] = (
            diagnostico_espacial(
                coordenadas[0], coordenadas[1], np.asarray(residuos), self._y, self._X, k_vizinhos
            )
            if coordenadas is not None
            else None
        )

        return self

    def previsto_escala_taxa(self) -> Vetor:
        """ŷ dentro da amostra, revertido para a escala da taxa."""
        if self.modelo_treinado is None:
            raise ValueError("Execute .fit() antes.")
        return reverter_y(
            np.asarray(self.modelo_treinado.fittedvalues), self.transformation_used, self.lambda_bc
        )

    def extract_api_metrics(self) -> dict[str, Any]:
        if self.modelo_treinado is None:
            raise ValueError("Execute .fit() antes de extrair as métricas.")
        modelo = self.modelo_treinado
        beta = np.asarray(modelo.params, dtype=np.float64)
        intervalos = np.asarray(modelo.conf_int(alpha=1 - NIVEL_IC), dtype=np.float64)

        ame, ame_ep = efeito_marginal_medio(
            beta,
            np.asarray(modelo.cov_params(), dtype=np.float64),
            self._X,
            self.transformation_used,
            self.lambda_bc,
        )
        quantil = float(stats.norm.ppf(0.5 + NIVEL_IC / 2))
        efeitos = {
            nome: {
                "ame": _finito(efeito),
                "erro_padrao": _finito(ep),
                "ic_95": [_finito(efeito - quantil * ep), _finito(efeito + quantil * ep)],
            }
            for nome, efeito, ep in zip(self.feature_names[1:], ame, ame_ep, strict=True)
        }
        replicacao = replicacao_tcc(beta, self.transformation_used, self.lambda_bc)

        # ==========================================
        # VETORES PARA OS GRÁFICOS (REACT)
        # ==========================================
        fitted = modelo.fittedvalues
        resid = modelo.resid
        previsto = self.previsto_escala_taxa()

        # Resíduos × ajustados na escala do ajuste (heterocedasticidade) e histograma
        dispersao_residuos = [
            {"unidade": self.labels[i], "ajustado": float(fitted[i]), "residuo": float(resid[i])}
            for i in range(len(fitted))
        ]
        # Observado × previsto na escala da taxa (scatter com a reta de 45°)
        observado_previsto = [
            {
                "cod_ibge": self.codigos[i],
                "unidade": self.labels[i],
                "observado": float(self._y[i]),
                "previsto": float(previsto[i]),
            }
            for i in range(len(previsto))
        ]

        # Q-Q plot: quantis teóricos da normal contra os resíduos ordenados
        (quantis_teoricos, residuos_ordenados), _ = stats.probplot(resid, dist="norm")
        qq_plot_data = [
            {"quantil_teorico": float(q), "residuo_observado": float(r)}
            for q, r in zip(quantis_teoricos, residuos_ordenados, strict=True)
        ]

        ressalvas = list(RESSALVAS_GERAIS)
        if self.transformation_used != 'nenhuma':
            ressalvas += [RESSALVA_REVERSAO, RESSALVA_REPLICACAO_TCC]
        if self.diagnosticos.get('autocorrelacao_espacial') is not None:
            ressalvas.append(RESSALVA_MORAN)

        return {
            "metadados": {
                "transformacao_y": self.transformation_used,
                "lambda_boxcox": self.lambda_bc,
                "covariancia_tipo": self.cov_type_used,
                "n_observacoes": int(modelo.nobs),
                "graus_liberdade_residuos": int(modelo.df_resid),
            },
            "qualidade_ajuste": {
                "r_quadrado": float(modelo.rsquared),
                "r_quadrado_ajustado": float(modelo.rsquared_adj),
                "f_estatistica": _finito(modelo.fvalue),
                "f_p_valor": _finito(modelo.f_pvalue),
                "log_verossimilhanca": float(modelo.llf),
                "aic": float(modelo.aic),
                "bic": float(modelo.bic),
                # Com transformação, o R² acima está na escala transformada; este bloco
                # compara modelos na escala da taxa (Tabela 9 do TCC)
                "escala_taxa": metricas_escala_taxa(self._y, previsto),
            },
            "parametros": {
                "coeficientes": dict(zip(self.feature_names, map(float, beta), strict=True)),
                "erros_padrao": dict(zip(self.feature_names, map(float, modelo.bse), strict=True)),
                "p_valores": dict(
                    zip(self.feature_names, map(float, modelo.pvalues), strict=True)
                ),
                "ic_95": {
                    k: [float(inf), float(sup)]
                    for k, (inf, sup) in zip(self.feature_names, intervalos, strict=True)
                },
                "efeito_marginal_medio": efeitos,
                "replicacao_tcc": {
                    k: _finito(v) for k, v in zip(self.feature_names, replicacao, strict=True)
                },
            },
            "diagnosticos": self.diagnosticos,
            "vetores_plot": {
                "dispersao_residuos": dispersao_residuos,
                "observado_previsto": observado_previsto,
                "qq_plot": qq_plot_data,
            },
            "ressalvas": ressalvas,
        }

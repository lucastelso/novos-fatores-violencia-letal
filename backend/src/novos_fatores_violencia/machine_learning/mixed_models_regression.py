"""
Regressão multinível (modelo linear misto) para o RLMM-BC do TCC.

Especificação do estudo: municípios (nível 1) em UFs (nível 2), y = Box-Cox(taxa + 1),
os cinco fatores como efeitos fixos, intercepto e inclinação do fator Emprego aleatórios
por UF, estimação por REML:

    yᵢⱼ = (γ₀₀ + u₀ⱼ) + Σₚ γₚ xₚᵢⱼ + u₁ⱼ x_empregoᵢⱼ + εᵢⱼ,  (u₀ⱼ, u₁ⱼ) ~ N(0, Σ),  ε ~ N(0, σ²)

O ajuste em si é feito pelo MixedModels.jl (`multinivel.jl`, no pool Julia). Este módulo
recebe a função de ajuste por parâmetro (`FuncaoAjuste`) e calcula o resto em numpy, o
que permite testá-lo sem Julia (com uma função de ajuste equivalente do statsmodels):

- previsões condicionais (com os BLUPs da UF) e marginais (só efeitos fixos), revertidas
  para a escala da taxa. O "pseudo-R² ≈ 0,617" do TCC é corr²(y, ŷ condicional) na
  amostra do ajuste;
- ICC do modelo nulo e do final, τ₀₀ / (τ₀₀ + σ²), como no TCC. Com inclinação
  aleatória, a variância entre UFs depende de x; o ICC reportado é o de x = 0 (fatores
  na média, porque os escores da PCA têm média zero);
- R² de Nakagawa e Schielzeth na forma geral de Johnson (2014), que vale com inclinações
  aleatórias: σ²_f = Var(Xβ), σ²_a = tr(Σ Z'Z)/n, com Z as colunas dos efeitos
  aleatórios; marginal = σ²_f / (σ²_f + σ²_a + σ²), condicional = (σ²_f + σ²_a) / (…);
- AME na escala da taxa sobre o preditor marginal (UF típica, u = 0), com o método delta;
  "replicação do TCC" (Tabela 10); diagnósticos de nível 1 e 2; I de Moran dos resíduos;
- validação cruzada nas partições comuns (5×3, semente 42), com o λ e o modelo ajustados
  só no treino. No teste, a UF que aparece no treino recebe o seu BLUP; a que não aparece
  (AC, DF e RR têm um município cada) recebe só os efeitos fixos.

Os erros-padrão dos efeitos fixos são os do GLS condicional às variâncias estimadas
(MixedModels.jl, como no lme4). O statsmodels do TCC usa a inversa da Hessiana da
verossimilhança restrita e dá valores um pouco maiores (ESTADO §4.4).
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Final, Literal

import numpy as np
import numpy.typing as npt
from scipy import stats

from novos_fatores_violencia.machine_learning.autocorrelacao_espacial import (
    K_VIZINHOS_PADRAO,
    diagnostico_espacial,
    pesos_knn,
    teste_moran_permutacao,
)
from novos_fatores_violencia.machine_learning.particoes import (
    N_FOLDS,
    N_REPETICOES,
    SEMENTE_CV,
    particoes,
)
from novos_fatores_violencia.machine_learning.regression_models import (
    NIVEL_IC,
    TESTS_NORMALIDADE,
    TRANSFORMATIONS,
    efeito_marginal_medio,
    metricas_escala_taxa,
    replicacao_tcc,
    reverter_y,
    transformar_y,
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

Vetor = npt.NDArray[np.float64]
Matriz = npt.NDArray[np.float64]
Inteiros = npt.NDArray[np.int64]

GrupoMultinivel = Literal["uf", "regiao"]

# O Shapiro-Francia (Royston) vale de 5 a 5.000 observações
MIN_SHAPIRO_FRANCIA: Final = 5

RESSALVAS_MULTINIVEL: Final[tuple[str, ...]] = (
    "Grupos com poucos municípios (em 2010, AC, DF e RR têm um; PI e RO, dois) têm BLUPs "
    "encolhidos para zero, e a variância das inclinações aleatórias fica mal identificada "
    "com 27 UFs.",
    "Com inclinação aleatória, a variância entre grupos depende do valor do fator: o ICC "
    "reportado é o do ponto em que os fatores valem zero (a média, nos escores da PCA).",
    "O pseudo-R² do TCC (0,617) é corr²(y, ŷ) com ŷ condicional, que usa os efeitos de UF "
    "estimados com os próprios dados: mede aderência, não previsão. Fora da amostra, a UF "
    "ausente do treino recebe só os efeitos fixos.",
    "Erros-padrão dos efeitos fixos pelo GLS condicional às variâncias estimadas "
    "(MixedModels.jl, como no lme4); o statsmodels usado no TCC calcula pela inversa da "
    "Hessiana e dá valores um pouco maiores. Os p-valores usam a aproximação normal (z).",
)


@dataclass(frozen=True, slots=True)
class AjusteMisto:
    """
    Saída de uma `FuncaoAjuste`, na ordem dos níveis (crescente): efeitos fixos com o
    intercepto primeiro, Σ dos efeitos aleatórios (intercepto primeiro), BLUPs (G × k),
    variâncias condicionais (G × k × k) e ŷ condicional na escala do ajuste.
    """

    beta: Vetor
    erros_padrao: Vetor
    vcov: Matriz
    sigma2: float
    cov_aleatoria: Matriz
    niveis: Inteiros
    blups: Matriz
    var_condicional: npt.NDArray[np.float64]
    ajustado: Vetor
    objetivo: float
    singular: bool
    convergencia: str
    n_avaliacoes: int


# (y, X sem a constante, código do grupo ≥ 1, índices base 1 das inclinações, REML)
FuncaoAjuste = Callable[[Vetor, Matriz, Inteiros, Inteiros, bool], AjusteMisto]


def codificar_grupos(rotulos: Sequence[str]) -> tuple[Inteiros, list[str]]:
    """Códigos 1..G na ordem alfabética dos rótulos (a ordem dos níveis do ajuste)."""
    niveis = sorted(set(rotulos))
    posicao = {nivel: i + 1 for i, nivel in enumerate(niveis)}
    return np.fromiter((posicao[r] for r in rotulos), dtype=np.int64, count=len(rotulos)), niveis


def matriz_aleatoria(X: Matriz, indices_aleatorios: Sequence[int]) -> Matriz:
    """Z: a constante e as colunas de X (índices base 0) com inclinação aleatória."""
    return np.column_stack([np.ones(X.shape[0]), X[:, list(indices_aleatorios)]])


def prever(
    X: Matriz,
    grupos: Inteiros,
    indices_aleatorios: Sequence[int],
    ajuste: AjusteMisto,
) -> tuple[Vetor, Vetor, npt.NDArray[np.bool_]]:
    """
    ŷ marginal (Xβ), ŷ condicional (Xβ + Zu do grupo) e a máscara das linhas cujo grupo
    tem BLUP; nas demais, o condicional é igual ao marginal (u = 0, a média da UF nova).
    """
    marginal = np.column_stack([np.ones(X.shape[0]), X]) @ ajuste.beta
    posicao = {int(nivel): i for i, nivel in enumerate(ajuste.niveis)}
    linha_blup = np.array([posicao.get(int(g), -1) for g in grupos], dtype=np.int64)
    conhecido = linha_blup >= 0
    u = np.zeros((X.shape[0], ajuste.blups.shape[1]))
    u[conhecido] = ajuste.blups[linha_blup[conhecido]]
    condicional = marginal + np.sum(matriz_aleatoria(X, indices_aleatorios) * u, axis=1)
    return marginal, condicional, conhecido


def r2_nakagawa(
    X_com_constante: Matriz, beta: Vetor, Z: Matriz, cov_aleatoria: Matriz, sigma2: float
) -> dict[str, float]:
    """
    R² marginal e condicional de Nakagawa e Schielzeth (2013) na forma geral de Johnson
    (2014): σ²_f = Var(Xβ) (n − 1 no denominador, como no `performance` do R) e
    σ²_a = tr(Σ Z'Z)/n, a média de zᵢ'Σzᵢ. Só com o intercepto aleatório, σ²_a = τ₀₀.
    """
    var_fixa = float(np.var(X_com_constante @ beta, ddof=1))
    var_aleatoria = float(np.trace(cov_aleatoria @ (Z.T @ Z)) / Z.shape[0])
    total = var_fixa + var_aleatoria + sigma2
    return {
        "marginal": var_fixa / total,
        "condicional": (var_fixa + var_aleatoria) / total,
        "variancia_fixa": var_fixa,
        "variancia_aleatoria": var_aleatoria,
        "variancia_residual": sigma2,
    }


def icc(tau00: float, sigma2: float) -> dict[str, float]:
    """Correlação intraclasse τ₀₀ / (τ₀₀ + σ²), com as duas variâncias (como no TCC)."""
    total = tau00 + sigma2
    return {"tau00": tau00, "sigma2": sigma2, "total": total, "icc": tau00 / total}


def _finito(valor: float) -> float | None:
    return float(valor) if np.isfinite(valor) else None


def _normalidade(valores: Vetor, test_norm: TESTS_NORMALIDADE) -> dict[str, dict[str, float]]:
    """Jarque-Bera sempre; Shapiro-Wilk ou Shapiro-Francia conforme `test_norm`."""
    jb, p_jb = teste_jarque_bera(valores)
    resultado = {"jarque_bera": {"estatistica": jb, "p_valor": p_jb}}
    if test_norm == "shapiro-wilk":
        w, p = teste_shapiro_wilk(valores)
        resultado["shapiro_wilk"] = {"estatistica": w, "p_valor": p}
    elif test_norm == "shapiro-francia" and valores.size >= MIN_SHAPIRO_FRANCIA:
        w, p = teste_shapiro_francia(valores)
        resultado["shapiro_francia"] = {"estatistica": w, "p_valor": p}
    return resultado


def _normalidade_grupos(blups: Vetor) -> dict[str, dict[str, float]]:
    """Nível 2: Shapiro-Wilk (como no TCC) e Shapiro-Francia dos BLUPs de um termo."""
    w, p = teste_shapiro_wilk(blups)
    resultado = {"shapiro_wilk": {"estatistica": w, "p_valor": p}}
    if blups.size >= MIN_SHAPIRO_FRANCIA:
        wf, pf = teste_shapiro_francia(blups)
        resultado["shapiro_francia"] = {"estatistica": wf, "p_valor": pf}
    return resultado


def validacao_cruzada(
    ajustar: FuncaoAjuste,
    X: Matriz,
    y: Vetor,
    grupos: Inteiros,
    indices_aleatorios: Sequence[int],
    transformacao: TRANSFORMATIONS,
    reml: bool,
    n_folds: int = N_FOLDS,
    n_repeticoes: int = N_REPETICOES,
    semente: int = SEMENTE_CV,
) -> dict[str, Any]:
    """
    Partições comuns (as mesmas da validação dos outros modelos): λ da transformação e
    modelo ajustados no treino de cada fold; previsões condicionais e marginais do teste
    revertidas para a escala da taxa. Devolve as métricas por fold (média e dp), as das
    previsões fora da amostra empilhadas (média das repetições), a fração de municípios
    de teste cujo grupo não estava no treino e o ŷ condicional fora da amostra (média
    das repetições).
    """
    n = y.size
    folds = particoes(n, n_folds, n_repeticoes, semente)
    aleatorias = np.asarray([j + 1 for j in indices_aleatorios], dtype=np.int64)
    oof = {tipo: np.full((n_repeticoes, n), np.nan) for tipo in ("condicional", "marginal")}
    por_fold: dict[str, dict[str, list[float]]] = {
        tipo: {"rmse": [], "mae": [], "r_quadrado": []} for tipo in oof
    }
    sem_grupo = 0
    for k, (treino, teste) in enumerate(folds):
        y_ajuste, lambda_bc = transformar_y(y[treino], transformacao)
        ajuste = ajustar(y_ajuste, X[treino], grupos[treino], aleatorias, reml)
        marginal, condicional, conhecido = prever(
            X[teste], grupos[teste], indices_aleatorios, ajuste
        )
        sem_grupo += int((~conhecido).sum())
        for tipo, z in (("condicional", condicional), ("marginal", marginal)):
            previsto = reverter_y(z, transformacao, lambda_bc)
            oof[tipo][k // n_folds, teste] = previsto
            metricas = metricas_escala_taxa(y[teste], previsto)
            for chave in por_fold[tipo]:
                por_fold[tipo][chave].append(metricas[chave])

    def _resumo(valores: list[float]) -> dict[str, float]:
        return {"media": float(np.mean(valores)), "dp": float(np.std(valores, ddof=1))}

    resultado: dict[str, Any] = {
        "particoes": {"n": n, "n_folds": n_folds, "n_repeticoes": n_repeticoes, "semente": semente},
        "fracao_teste_sem_grupo_no_treino": sem_grupo / (n * n_repeticoes),
    }
    for tipo, previsoes in oof.items():
        por_repeticao = [metricas_escala_taxa(y, previsoes[r]) for r in range(n_repeticoes)]
        resultado[tipo] = {
            "folds": {chave: _resumo(v) for chave, v in por_fold[tipo].items()},
            "oof": {
                chave: float(np.mean([m[chave] for m in por_repeticao]))
                for chave in ("mse", "rmse", "mae", "r_quadrado", "corr_quadrado")
            },
        }
    resultado["previsto_oof"] = np.mean(oof["condicional"], axis=0)
    return resultado


class MultinivelEngine:
    """
    Ajusta o modelo final e o nulo (só interceptos) com a `FuncaoAjuste` recebida e monta
    o payload da API. `rotulos_grupo` é o grupo de cada linha (UF ou região);
    `aleatorias` são os nomes dos fatores com inclinação aleatória (subconjunto de
    `feature_names`).
    """

    def __init__(self, ajustar: FuncaoAjuste) -> None:
        self._ajustar = ajustar
        self.resultado: dict[str, Any] | None = None

    def fit(
        self,
        X: Matriz,
        y: Vetor,
        feature_names: list[str],
        rotulos_grupo: Sequence[str],
        aleatorias: Sequence[str] = ("fator_emprego",),
        labels: Sequence[str] | None = None,
        codigos: Sequence[int] | None = None,
        transformation: TRANSFORMATIONS = "boxcox",
        reml: bool = True,
        test_norm: TESTS_NORMALIDADE = "shapiro-francia",
        coordenadas: tuple[Vetor, Vetor] | None = None,
        k_vizinhos: int = K_VIZINHOS_PADRAO,
        validar: bool = True,
    ) -> "MultinivelEngine":
        X = np.asarray(X, dtype=np.float64)
        y = np.asarray(y, dtype=np.float64)
        n = y.size
        faltando = set(aleatorias) - set(feature_names)
        if faltando:
            raise ValueError(f"Inclinações aleatórias fora dos efeitos fixos: {sorted(faltando)}")
        indices = [feature_names.index(nome) for nome in aleatorias]
        grupos, niveis = codificar_grupos(rotulos_grupo)
        labels = list(labels) if labels is not None else [f"ID-{i}" for i in range(n)]
        codigos_lista: list[int | None] = list(codigos) if codigos is not None else [None] * n

        y_ajuste, lambda_bc = transformar_y(y, transformation)
        indices_julia = np.asarray([j + 1 for j in indices], dtype=np.int64)
        final = self._ajustar(y_ajuste, X, grupos, indices_julia, reml)
        nulo = self._ajustar(
            y_ajuste, np.empty((n, 0)), grupos, np.empty(0, dtype=np.int64), reml
        )

        X_const = np.column_stack([np.ones(n), X])
        Z = matriz_aleatoria(X, indices)
        marginal, condicional, _ = prever(X, grupos, indices, final)
        residuos = y_ajuste - condicional
        residuos_marginais = y_ajuste - marginal
        previsto = reverter_y(condicional, transformation, lambda_bc)
        previsto_marginal = reverter_y(marginal, transformation, lambda_bc)

        nomes_fixos = ["Intercepto", *feature_names]
        nomes_aleatorios = ["Intercepto", *aleatorias]
        z_critico = float(stats.norm.ppf(0.5 + NIVEL_IC / 2))
        z_valores = final.beta / final.erros_padrao
        ame, ame_ep = efeito_marginal_medio(
            final.beta, final.vcov, X_const, transformation, lambda_bc
        )
        desvios = np.sqrt(np.diag(final.cov_aleatoria))
        with np.errstate(invalid="ignore", divide="ignore"):
            correlacoes = final.cov_aleatoria / np.outer(desvios, desvios)

        # Diagnósticos
        bp, p_bp = teste_breusch_pagan(residuos, np.column_stack([np.ones(n), condicional]))
        tamanhos = np.bincount(grupos)[1:]
        diagnosticos: dict[str, Any] = {
            "normalidade_nivel1": _normalidade(residuos, test_norm),
            "normalidade_nivel2": {
                nome: _normalidade_grupos(final.blups[:, j])
                for j, nome in enumerate(nomes_aleatorios)
            },
            "heterocedasticidade": {
                "teste": "Breusch-Pagan (resíduos condicionais × ŷ condicional)",
                "estatistica": bp,
                "p_valor": p_bp,
            },
            "vif": teste_vif(X_const, nomes_fixos),
            "autocorrelacao_espacial": None,
        }
        if coordenadas is not None:
            espacial = diagnostico_espacial(
                coordenadas[0], coordenadas[1], residuos, y, None, k_vizinhos
            )
            espacial["residuos_marginais"] = teste_moran_permutacao(
                residuos_marginais, pesos_knn(coordenadas[0], coordenadas[1], k_vizinhos)
            )
            diagnosticos["autocorrelacao_espacial"] = espacial

        # Efeitos de grupo (Figura 16 do TCC): BLUP ± z · EP condicional
        variancias = np.diagonal(final.var_condicional, axis1=1, axis2=2)
        ep_condicional = np.sqrt(np.maximum(variancias, 0))
        efeitos_grupo = [
            {
                "grupo": niveis[int(nivel) - 1],
                "n_municipios": int(tamanhos[int(nivel) - 1]),
                "efeitos": {
                    nome: {
                        "blup": float(final.blups[g, j]),
                        "erro_padrao_condicional": float(ep_condicional[g, j]),
                        "ic_95": [
                            float(final.blups[g, j] - z_critico * ep_condicional[g, j]),
                            float(final.blups[g, j] + z_critico * ep_condicional[g, j]),
                        ],
                    }
                    for j, nome in enumerate(nomes_aleatorios)
                },
            }
            for g, nivel in enumerate(final.niveis)
        ]

        validacao = (
            validacao_cruzada(self._ajustar, X, y, grupos, indices, transformation, reml)
            if validar
            else None
        )
        if validacao is not None:
            previsto_oof = validacao.pop("previsto_oof")
            validacao["observado_previsto"] = [
                {"cod_ibge": codigos_lista[i], "unidade": labels[i], "observado": float(y[i]),
                 "previsto": float(previsto_oof[i])}
                for i in range(n)
            ]

        ressalvas = list(RESSALVAS_GERAIS) + list(RESSALVAS_MULTINIVEL)
        if transformation != "nenhuma":
            ressalvas += [RESSALVA_REVERSAO, RESSALVA_REPLICACAO_TCC]
        if diagnosticos["autocorrelacao_espacial"] is not None:
            ressalvas.append(RESSALVA_MORAN)

        k = len(nomes_aleatorios)
        n_parametros = len(nomes_fixos) + k * (k + 1) // 2 + 1  # β, Σ e σ²
        log_veross = -final.objetivo / 2
        replicacao = replicacao_tcc(final.beta, transformation, lambda_bc)
        self.resultado = {
            "metadados": {
                "transformacao_y": transformation,
                "lambda_boxcox": lambda_bc,
                "metodo": "REML" if reml else "ML",
                "n_observacoes": n,
                "n_grupos": len(niveis),
                "tamanho_grupos": {
                    "minimo": int(tamanhos.min()),
                    "mediana": float(np.median(tamanhos)),
                    "maximo": int(tamanhos.max()),
                },
                "efeitos_aleatorios": nomes_aleatorios,
                "convergencia": final.convergencia,
                "ajuste_singular": final.singular,
                "n_avaliacoes": final.n_avaliacoes,
            },
            "qualidade_ajuste": {
                "log_verossimilhanca": log_veross,
                "criterio": "REML" if reml else "ML",
                # AIC/BIC só comparam modelos com os mesmos efeitos fixos sob REML: só no ML
                "aic": None if reml else float(final.objetivo + 2 * n_parametros),
                "bic": None if reml else float(final.objetivo + np.log(n) * n_parametros),
                "r2_nakagawa": r2_nakagawa(
                    X_const, final.beta, Z, final.cov_aleatoria, final.sigma2
                ),
                "icc": {
                    "nulo": icc(float(nulo.cov_aleatoria[0, 0]), nulo.sigma2),
                    "final": icc(float(final.cov_aleatoria[0, 0]), final.sigma2),
                },
                "escala_taxa": {
                    "condicional": metricas_escala_taxa(y, previsto),
                    "marginal": metricas_escala_taxa(y, previsto_marginal),
                },
            },
            "parametros": {
                "coeficientes": dict(zip(nomes_fixos, map(float, final.beta), strict=True)),
                "erros_padrao": dict(zip(nomes_fixos, map(float, final.erros_padrao), strict=True)),
                "p_valores": {
                    nome: float(2 * stats.norm.sf(abs(z)))
                    for nome, z in zip(nomes_fixos, z_valores, strict=True)
                },
                "ic_95": {
                    nome: [float(b - z_critico * ep), float(b + z_critico * ep)]
                    for nome, b, ep in zip(nomes_fixos, final.beta, final.erros_padrao, strict=True)
                },
                "efeito_marginal_medio": {
                    nome: {
                        "ame": _finito(efeito),
                        "erro_padrao": _finito(ep),
                        "ic_95": [
                            _finito(efeito - z_critico * ep),
                            _finito(efeito + z_critico * ep),
                        ],
                    }
                    for nome, efeito, ep in zip(feature_names, ame, ame_ep, strict=True)
                },
                "replicacao_tcc": {
                    k: _finito(v) for k, v in zip(nomes_fixos, replicacao, strict=True)
                },
                "componentes_variancia": {
                    "termos": nomes_aleatorios,
                    "covariancia": final.cov_aleatoria.tolist(),
                    "desvios_padrao": desvios.tolist(),
                    "correlacoes": [[_finito(c) for c in linha] for linha in correlacoes],
                    "variancia_residual": final.sigma2,
                },
            },
            "diagnosticos": diagnosticos,
            "efeitos_grupo": efeitos_grupo,
            "vetores_plot": {
                "observado_previsto": [
                    {
                        "cod_ibge": codigos_lista[i],
                        "unidade": labels[i],
                        "grupo": rotulos_grupo[i],
                        "observado": float(y[i]),
                        "previsto": float(previsto[i]),
                        "previsto_marginal": float(previsto_marginal[i]),
                    }
                    for i in range(n)
                ],
                "dispersao_residuos": [
                    {
                        "unidade": labels[i],
                        "ajustado": float(condicional[i]),
                        "residuo": float(residuos[i]),
                    }
                    for i in range(n)
                ],
                "qq_plot": _qq(residuos),
            },
            "fora_amostra": validacao,
            "ressalvas": ressalvas,
        }
        return self

    def extract_api_metrics(self) -> dict[str, Any]:
        if self.resultado is None:
            raise ValueError("Execute .fit() antes de extrair as métricas.")
        return self.resultado


def _qq(residuos: Vetor) -> list[dict[str, float]]:
    (teoricos, ordenados), _ = stats.probplot(residuos, dist="norm")
    return [
        {"quantil_teorico": float(q), "residuo_observado": float(r)}
        for q, r in zip(teoricos, ordenados, strict=True)
    ]

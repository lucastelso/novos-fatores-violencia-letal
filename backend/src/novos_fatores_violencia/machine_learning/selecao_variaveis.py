"""
Seleção de variáveis para a regressão linear com restrição de multicolinearidade
(roadmap 4.10).

Dadas as candidatas, o número de variáveis k e um VIF máximo, procura o subconjunto de
k variáveis com VIF ≤ limite (todas) e melhor critério:

- `exaustivo`: todas as combinações de k candidatas (limitado a `LIMITE_EXAUSTIVO`);
- `forward`: parte do vazio e, a cada passo, entra a variável que mais melhora o
  critério entre as que mantêm o VIF ≤ limite, até k;
- `backward`: parte de todas; retira a de maior VIF até todas ficarem ≤ limite (poda
  por VIF) e depois a que menos piora o critério, até k;
- `substituicao`: forward até k e depois trocas (uma sai, outra entra) enquanto alguma
  troca viável melhorar o critério (stepwise bidirecional de tamanho fixo).

Critérios (minimizados): `rmse_cv` (padrão; RMSE fora da amostra na escala da taxa, nas
partições comuns 5×3, com o λ da Box-Cox ajustado no treino de cada fold), `aic`, `bic`
e `r2_ajustado` (estes três dentro da amostra, na escala do ajuste).

Detalhes numéricos. O VIF de um subconjunto S é diag(R_SS⁻¹), com R a matriz de
correlação das candidatas: é o VIF usual, com intercepto. A OLS de cada subconjunto sai
das matrizes de Gram, sem refazer a regressão. Antes, as candidatas são padronizadas
(média e desvio da amostra): a OLS é invariante a transformações afins das colunas, então
as previsões não mudam, e a padronização evita o mau condicionamento de misturar
população (~10⁶) com proporções (~1). Ela não usa y, por isso não vaza informação.

Ressalva (vai no payload): o subconjunto escolhido entre muitos tem p-valores e IC
otimistas (inferência pós-seleção), e o critério do vencedor é enviesado a seu favor.
A estimativa honesta é a `aninhada`: a seleção inteira refeita no treino de cada fold
externo e medida no teste.
"""

import itertools
import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Final, Literal

import numpy as np
import numpy.typing as npt

from novos_fatores_violencia.machine_learning.particoes import particoes
from novos_fatores_violencia.machine_learning.regression_models import (
    TRANSFORMATIONS,
    metricas_escala_taxa,
    reverter_y,
    transformar_y,
)

Vetor = npt.NDArray[np.float64]
Matriz = npt.NDArray[np.float64]

MetodoSelecao = Literal["exaustivo", "forward", "backward", "substituicao"]
CriterioSelecao = Literal["rmse_cv", "aic", "bic", "r2_ajustado"]

LIMITE_EXAUSTIVO: Final = 25_000
LIMITE_EXAUSTIVO_ANINHADO: Final = 5_000
N_FOLDS_EXTERNOS: Final = 5


@dataclass(frozen=True, slots=True)
class _Fold:
    G_treino: Matriz  # Gram [1, Z] do treino
    g_treino: Vetor  # [1, Z]' y_treino (na escala do ajuste do fold)
    Z_teste: Matriz  # [1, Z] do teste
    y_teste: Vetor  # escala da taxa
    lambda_bc: float | None


class Avaliador:
    """
    Métricas de qualquer subconjunto das candidatas, a partir de matrizes pré-calculadas
    (Gram da amostra e de cada fold). Índices de variável começam em 0 (sem intercepto).
    """

    def __init__(
        self,
        X: Matriz,
        y: Vetor,
        transformacao: TRANSFORMATIONS,
        folds: Sequence[tuple[npt.NDArray[np.intp], npt.NDArray[np.intp]]],
    ) -> None:
        self.n, self.p = X.shape
        desvio = X.std(axis=0)
        if np.any(desvio == 0):
            raise ValueError("Candidata constante na amostra: não entra na seleção.")
        Z = np.column_stack([np.ones(self.n), (X - X.mean(axis=0)) / desvio])
        self.correlacao: Matriz = np.asarray(np.corrcoef(X, rowvar=False), dtype=np.float64)
        self.transformacao = transformacao
        y_ajuste, _ = transformar_y(y, transformacao)
        self.G = Z.T @ Z
        self.g = Z.T @ y_ajuste
        self.yy = float(y_ajuste @ y_ajuste)
        self.sqt = float(np.sum((y_ajuste - y_ajuste.mean()) ** 2))
        self.folds: list[_Fold] = []
        for treino, teste in folds:
            y_treino, lam = transformar_y(y[treino], transformacao)
            Z_treino = Z[treino]
            self.folds.append(
                _Fold(Z_treino.T @ Z_treino, Z_treino.T @ y_treino, Z[teste], y[teste], lam)
            )

    def vif(self, S: Sequence[int]) -> Vetor:
        """VIF (com intercepto) de cada variável de S; infinito se R_SS for singular."""
        if len(S) == 1:
            return np.ones(1)
        try:
            return np.diag(np.linalg.inv(self.correlacao[np.ix_(S, S)]))
        except np.linalg.LinAlgError:
            return np.full(len(S), np.inf)

    def metricas(self, S: Sequence[int], com_cv: bool = True) -> dict[str, float]:
        """R², R² ajustado, AIC e BIC (escala do ajuste) e RMSE/R² fora da amostra."""
        idx = [0, *(j + 1 for j in S)]
        k = len(S)
        beta = np.linalg.solve(self.G[np.ix_(idx, idx)], self.g[idx])
        sqr = max(self.yy - float(beta @ self.g[idx]), 1e-300)
        r2 = 1 - sqr / self.sqt
        # Log-verossimilhança da OLS gaussiana (a mesma do statsmodels)
        llf = -self.n / 2 * (math.log(2 * math.pi) + math.log(sqr / self.n) + 1)
        metricas = {
            "r_quadrado": r2,
            "r_quadrado_ajustado": 1 - (1 - r2) * (self.n - 1) / (self.n - k - 1),
            "aic": -2 * llf + 2 * (k + 1),
            "bic": -2 * llf + math.log(self.n) * (k + 1),
        }
        if com_cv:
            rmse, r2_cv = [], []
            for fold in self.folds:
                beta_f = np.linalg.solve(fold.G_treino[np.ix_(idx, idx)], fold.g_treino[idx])
                z = fold.Z_teste[:, idx] @ beta_f
                previsto = reverter_y(z, self.transformacao, fold.lambda_bc)
                m = metricas_escala_taxa(fold.y_teste, previsto)
                rmse.append(m["rmse"])
                r2_cv.append(m["r_quadrado"])
            metricas |= {
                "rmse_cv": float(np.mean(rmse)),
                "rmse_cv_dp": float(np.std(rmse, ddof=1)),
                "r_quadrado_cv": float(np.mean(r2_cv)),
            }
        return metricas


def valor_criterio(metricas: dict[str, float], criterio: CriterioSelecao) -> float:
    """Valor a minimizar."""
    return -metricas["r_quadrado_ajustado"] if criterio == "r2_ajustado" else metricas[criterio]


def _viavel(avaliador: Avaliador, S: Sequence[int], vif_maximo: float) -> tuple[bool, Vetor]:
    vifs = avaliador.vif(S)
    return bool(np.all(vifs <= vif_maximo)), vifs


def _forward(
    avaliador: Avaliador, k: int, vif_maximo: float, custo: Callable[[list[int]], float]
) -> tuple[list[int], list[dict[str, Any]]]:
    S: list[int] = []
    caminho: list[dict[str, Any]] = []
    while len(S) < k:
        opcoes = [
            (custo([*S, j]), j)
            for j in range(avaliador.p)
            if j not in S and _viavel(avaliador, [*S, j], vif_maximo)[0]
        ]
        if not opcoes:
            break
        valor, j = min(opcoes)
        S.append(j)
        caminho.append({"acao": "entra", "variavel": j, "criterio": valor})
    return S, caminho


def _backward(
    avaliador: Avaliador, k: int, vif_maximo: float, custo: Callable[[list[int]], float]
) -> tuple[list[int], list[dict[str, Any]]]:
    S = list(range(avaliador.p))
    caminho: list[dict[str, Any]] = []
    # 1) Poda por VIF: sai a de maior VIF enquanto alguma passar do limite
    while len(S) > 1:
        vifs = avaliador.vif(S)
        if np.all(vifs <= vif_maximo):
            break
        sai = S[int(np.argmax(vifs))]
        S.remove(sai)
        caminho.append({"acao": "sai_vif", "variavel": sai, "vif": float(np.max(vifs))})
    # 2) Eliminação pelo critério até k
    while len(S) > k:
        valor, sai = min((custo([v for v in S if v != j]), j) for j in S)
        S.remove(sai)
        caminho.append({"acao": "sai", "variavel": sai, "criterio": valor})
    return S, caminho


def _substituicao(
    avaliador: Avaliador, k: int, vif_maximo: float, custo: Callable[[list[int]], float]
) -> tuple[list[int], list[dict[str, Any]]]:
    S, caminho = _forward(avaliador, k, vif_maximo, custo)
    atual = custo(S) if S else math.inf
    melhorou = True
    while melhorou:
        melhorou = False
        melhor: tuple[float, int, int] | None = None
        for i in S:
            for j in range(avaliador.p):
                if j in S:
                    continue
                candidato = [j if v == i else v for v in S]
                if not _viavel(avaliador, candidato, vif_maximo)[0]:
                    continue
                valor = custo(candidato)
                if valor < atual - 1e-12 and (melhor is None or valor < melhor[0]):
                    melhor = (valor, i, j)
        if melhor is not None:
            atual, sai, entra = melhor
            S = [entra if v == sai else v for v in S]
            caminho.append({"acao": "troca", "sai": sai, "entra": entra, "criterio": atual})
            melhorou = True
    return S, caminho


def selecionar(
    X: Matriz,
    y: Vetor,
    nomes: Sequence[str],
    k: int,
    vif_maximo: float,
    metodo: MetodoSelecao = "exaustivo",
    criterio: CriterioSelecao = "rmse_cv",
    transformacao: TRANSFORMATIONS = "nenhuma",
    top: int = 10,
    folds: Sequence[tuple[npt.NDArray[np.intp], npt.NDArray[np.intp]]] | None = None,
) -> dict[str, Any]:
    """
    Seleção na amostra (X: candidatas, linhas = municípios). `folds`: partições do
    critério fora da amostra (padrão: as comuns 5×3). Devolve o ranking (o exaustivo
    traz as `top` melhores combinações viáveis; os gulosos, o subconjunto final), o
    caminho dos métodos gulosos e as contagens.
    """
    p = X.shape[1]
    if not 1 <= k <= p:
        raise ValueError(f"k = {k} fora de 1..{p}.")
    if X.shape[0] <= k + 2:
        raise ValueError("Amostra pequena demais para k variáveis.")
    avaliador = Avaliador(X, y, transformacao, folds if folds is not None else particoes(y.size))
    usa_cv = criterio == "rmse_cv"
    cache: dict[tuple[int, ...], float] = {}

    def custo(S: list[int]) -> float:
        chave = tuple(sorted(S))
        if chave not in cache:
            cache[chave] = valor_criterio(avaliador.metricas(chave, com_cv=usa_cv), criterio)
        return cache[chave]

    caminho: list[dict[str, Any]] = []
    rejeitadas = 0
    if metodo == "exaustivo":
        total = math.comb(p, k)
        if total > LIMITE_EXAUSTIVO:
            raise ValueError(
                f"{total} combinações de {k} entre {p} candidatas passam do limite de "
                f"{LIMITE_EXAUSTIVO}: use forward, backward ou substituicao, ou menos candidatas."
            )
        viaveis: list[tuple[float, tuple[int, ...]]] = []
        for combinacao in itertools.combinations(range(p), k):
            if not _viavel(avaliador, combinacao, vif_maximo)[0]:
                rejeitadas += 1
                continue
            viaveis.append((custo(list(combinacao)), combinacao))
        viaveis.sort(key=lambda par: par[0])
        escolhidos = [list(S) for _, S in viaveis[:top]]
        avaliadas = total
    else:
        estrategia = {"forward": _forward, "backward": _backward, "substituicao": _substituicao}
        S_final, caminho = estrategia[metodo](avaliador, k, vif_maximo, custo)
        escolhidos = [S_final] if S_final else []
        avaliadas = len(cache)

    ranking = []
    for posicao, S in enumerate(escolhidos, start=1):
        vifs = avaliador.vif(S)
        ranking.append(
            {
                "posicao": posicao,
                "variaveis": [nomes[j] for j in S],
                "vif": {nomes[j]: float(v) for j, v in zip(S, vifs, strict=True)},
                "vif_max": float(np.max(vifs)),
                "atende_vif": bool(np.all(vifs <= vif_maximo)),
                **avaliador.metricas(S, com_cv=True),
            }
        )
    for passo in caminho:
        for chave in ("variavel", "sai", "entra"):
            if chave in passo:
                passo[chave] = nomes[passo[chave]]
    return {
        "metodo": metodo,
        "criterio": criterio,
        "n_variaveis": k,
        "vif_maximo": vif_maximo,
        "transformacao_y": transformacao,
        "n_candidatas": p,
        "n_avaliadas": avaliadas,
        "n_rejeitadas_vif": rejeitadas,
        "ranking": ranking,
        "caminho": caminho,
        "indices_melhor": escolhidos[0] if escolhidos else [],
    }


def avaliar_selecao_aninhada(
    X: Matriz,
    y: Vetor,
    nomes: Sequence[str],
    k: int,
    vif_maximo: float,
    metodo: MetodoSelecao,
    criterio: CriterioSelecao,
    transformacao: TRANSFORMATIONS,
    semente: int = 42,
) -> dict[str, Any]:
    """
    Estimativa honesta do procedimento: em cada um dos 5 folds externos, a seleção
    inteira (com CV interna 5×1 no critério) roda só no treino; o subconjunto escolhido
    é ajustado no treino e medido no teste, na escala da taxa.
    """
    if metodo == "exaustivo" and math.comb(X.shape[1], k) > LIMITE_EXAUSTIVO_ANINHADO:
        raise ValueError(
            f"Avaliação aninhada do exaustivo limitada a {LIMITE_EXAUSTIVO_ANINHADO} "
            "combinações."
        )
    externos = particoes(y.size, n_folds=N_FOLDS_EXTERNOS, n_repeticoes=1, semente=semente)
    por_fold: list[dict[str, Any]] = []
    rmse: list[float] = []
    r2: list[float] = []
    for treino, teste in externos:
        selecao = selecionar(
            X[treino], y[treino], nomes, k, vif_maximo, metodo, criterio, transformacao,
            top=1, folds=particoes(treino.size, n_repeticoes=1, semente=semente),
        )
        S = selecao["indices_melhor"]
        if not S:
            continue
        y_ajuste, lam = transformar_y(y[treino], transformacao)
        Z_treino = np.column_stack([np.ones(treino.size), X[np.ix_(treino, S)]])
        beta, *_ = np.linalg.lstsq(Z_treino, y_ajuste, rcond=None)
        Z_teste = np.column_stack([np.ones(teste.size), X[np.ix_(teste, S)]])
        previsto = reverter_y(Z_teste @ beta, transformacao, lam)
        metricas = metricas_escala_taxa(y[teste], previsto)
        rmse.append(metricas["rmse"])
        r2.append(metricas["r_quadrado"])
        por_fold.append({"variaveis": [nomes[j] for j in S], **metricas})
    return {
        "rmse_media": float(np.mean(rmse)),
        "rmse_dp": float(np.std(rmse, ddof=1)),
        "r_quadrado_media": float(np.mean(r2)),
        "r_quadrado_dp": float(np.std(r2, ddof=1)),
        "por_fold": por_fold,
    }

"""
Otimização de hiperparâmetros do Random Forest com validação cruzada aninhada (roadmap 4.9).

Procedimento, para uma especificação da PCA e uma semente:

1. As configurações são sorteadas uma vez (`ParameterSampler`) no `ESPACO_BUSCA`.
2. Contexto **completo**: PCA ajustada nos n municípios; cada configuração é avaliada
   por RepeatedKFold 5×3; a de menor RMSE médio é a escolhida (são os hiperparâmetros
   que a API usa). O RMSE dessa escolha é otimista: foi o critério da própria escolha.
3. Contextos **externos** (5 folds): em cada um, a PCA é ajustada só no treino externo,
   a escolha é refeita por CV interna (5×3) dentro dele, e a configuração escolhida é
   ajustada no treino externo e avaliada no teste externo. A média desses 5 testes
   estima o desempenho do procedimento inteiro (escolha incluída), sem vazamento.

Na CV interna de cada contexto, a PCA é a do treino daquele contexto (não é reajustada
em cada fold interno); isso só afeta a escolha, não a estimativa externa.

O espaço junta o do notebook do TCC (`projeto_especializacao.ipynb`, célula 53) e o do
`treinamento_random_forest.py`, com `max_features` inteiro (1 a 5 fatores) e `ccp_alpha`
contínuo; os hiperparâmetros do modelo do TCC estão dentro dele.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final

import numpy as np
import numpy.typing as npt
from scipy.stats import randint, uniform
from sklearn.model_selection import ParameterSampler

from novos_fatores_violencia.machine_learning.particoes import Particoes, particoes
from novos_fatores_violencia.machine_learning.random_forest import novo_random_forest
from novos_fatores_violencia.machine_learning.regression_models import metricas_escala_taxa
from novos_fatores_violencia.machine_learning.validacao import (
    Especificacao,
    fatores_treino_teste,
)

Vetor = npt.NDArray[np.float64]
Matriz = npt.NDArray[np.float64]

ESPACO_BUSCA: Final[dict[str, Any]] = {
    "n_estimators": randint(100, 501),
    "max_depth": randint(5, 51),
    "max_features": [1, 2, 3, 4, 5],
    "min_samples_split": randint(2, 21),
    "min_samples_leaf": randint(1, 21),
    "ccp_alpha": uniform(0.0, 0.9),
    "bootstrap": [True],
}
N_FOLDS_EXTERNOS: Final = 5
TOP_RANKING: Final = 20


def descrever_espaco() -> dict[str, Any]:
    """O espaço de busca em JSON (gravado com a otimização)."""
    descricao: dict[str, Any] = {}
    for nome, valor in ESPACO_BUSCA.items():
        if isinstance(valor, list):
            descricao[nome] = {"valores": valor}
        else:
            inferior, superior = valor.support()
            tipo = "inteiro" if valor.dist.name == "randint" else "real"
            descricao[nome] = {"tipo": tipo, "min": float(inferior), "max": float(superior)}
    return descricao


def sortear_configuracoes(n_iter: int, semente: int) -> list[dict[str, Any]]:
    """Configurações sorteadas no `ESPACO_BUSCA`, em tipos nativos (JSON e pickle)."""
    sorteio = ParameterSampler(ESPACO_BUSCA, n_iter=n_iter, random_state=semente)
    return [
        {k: (v.item() if isinstance(v, np.generic) else v) for k, v in sorted(c.items())}
        for c in sorteio
    ]


@dataclass(frozen=True, slots=True)
class Contexto:
    """Dados de um contexto da CV aninhada: onde escolher e, se externo, onde testar."""

    nome: str
    F_treino: Matriz
    y_treino: Vetor
    folds_internos: Particoes
    F_teste: Matriz | None = None
    y_teste: Vetor | None = None


def montar_contextos(
    X_bruto: Matriz,
    y: Vetor,
    colunas: Sequence[str],
    especificacao: Especificacao,
    semente: int,
) -> list[Contexto]:
    """O contexto completo e os `N_FOLDS_EXTERNOS` externos, com a PCA de cada treino."""
    n = y.size
    todas = np.arange(n)
    F_total, _ = fatores_treino_teste(X_bruto, colunas, especificacao, todas, None)
    contextos = [Contexto("completo", F_total, y, particoes(n, semente=semente))]
    externos = particoes(n, n_folds=N_FOLDS_EXTERNOS, n_repeticoes=1, semente=semente)
    for k, (treino, teste) in enumerate(externos):
        F_treino, F_teste = fatores_treino_teste(X_bruto, colunas, especificacao, treino, teste)
        contextos.append(
            Contexto(
                nome=f"externo_{k}",
                F_treino=F_treino,
                y_treino=y[treino],
                folds_internos=particoes(treino.size, semente=semente),
                F_teste=F_teste,
                y_teste=y[teste],
            )
        )
    return contextos


def avaliar_configuracoes(
    F: Matriz,
    y: Vetor,
    configuracoes: Sequence[Mapping[str, Any]],
    folds: Particoes,
    semente: int,
) -> dict[str, Matriz]:
    """RMSE e R² de cada configuração (linhas) em cada fold (colunas)."""
    rmse = np.empty((len(configuracoes), len(folds)))
    r2 = np.empty_like(rmse)
    for i, configuracao in enumerate(configuracoes):
        for j, (treino, teste) in enumerate(folds):
            modelo = novo_random_forest(configuracao, semente).fit(F[treino], y[treino])
            metricas = metricas_escala_taxa(y[teste], modelo.predict(F[teste]))
            rmse[i, j] = metricas["rmse"]
            r2[i, j] = metricas["r_quadrado"]
    return {"rmse": rmse, "r_quadrado": r2}


def indice_escolhido(rmse: Matriz) -> int:
    """Configuração de menor RMSE médio nos folds (empate: a sorteada primeiro)."""
    return int(np.argmin(rmse.mean(axis=1)))


def avaliar_escolha(
    contexto: Contexto, configuracao: Mapping[str, Any], semente: int
) -> dict[str, float]:
    """Ajusta a configuração no treino externo e mede no teste externo."""
    if contexto.F_teste is None or contexto.y_teste is None:
        raise ValueError(f"O contexto {contexto.nome} não tem teste externo.")
    modelo = novo_random_forest(configuracao, semente).fit(contexto.F_treino, contexto.y_treino)
    return metricas_escala_taxa(contexto.y_teste, np.asarray(modelo.predict(contexto.F_teste)))


def resumir_otimizacao(
    configuracoes: Sequence[Mapping[str, Any]],
    avaliacoes: Mapping[str, dict[str, Matriz]],
    externos: Mapping[str, dict[str, float]],
    escolhas_externas: Mapping[str, int],
) -> dict[str, Any]:
    """
    Resultado gravável: hiperparâmetros escolhidos no contexto completo, o desempenho
    otimista (CV do completo) e o estimado (testes externos), a escolha de cada fold
    externo (estabilidade) e o ranking das melhores configurações no completo.
    """
    completo = avaliacoes["completo"]
    escolhido = indice_escolhido(completo["rmse"])
    medias_rmse = completo["rmse"].mean(axis=1)
    ordem = np.argsort(medias_rmse, kind="stable")[:TOP_RANKING]
    r2_externos = [m["r_quadrado"] for m in externos.values()]
    rmse_externos = [m["rmse"] for m in externos.values()]
    return {
        "melhores_hiperparametros": dict(configuracoes[escolhido]),
        "cv_completo": {
            "rmse": float(medias_rmse[escolhido]),
            "r_quadrado": float(completo["r_quadrado"][escolhido].mean()),
        },
        "externo": {
            "r_quadrado_media": float(np.mean(r2_externos)),
            "r_quadrado_dp": float(np.std(r2_externos, ddof=1)),
            "rmse_media": float(np.mean(rmse_externos)),
            "rmse_dp": float(np.std(rmse_externos, ddof=1)),
            "por_fold": [
                {
                    "fold": nome,
                    "hiperparametros": dict(configuracoes[escolhas_externas[nome]]),
                    **metricas,
                }
                for nome, metricas in externos.items()
            ],
        },
        "ranking": [
            {
                "posicao": posicao + 1,
                "hiperparametros": dict(configuracoes[i]),
                "rmse_media": float(medias_rmse[i]),
                "rmse_dp": float(completo["rmse"][i].std(ddof=1)),
                "r_quadrado_media": float(completo["r_quadrado"][i].mean()),
            }
            for posicao, i in enumerate(ordem)
        ],
    }


def otimizar_sequencial(
    X_bruto: Matriz,
    y: Vetor,
    colunas: Sequence[str],
    especificacao: Especificacao,
    n_iter: int,
    semente: int,
) -> dict[str, Any]:
    """
    O procedimento inteiro num processo só. Referência dos testes e do serviço, que faz
    o mesmo repartindo as configurações entre os workers do pool.
    """
    configuracoes = sortear_configuracoes(n_iter, semente)
    contextos = montar_contextos(X_bruto, y, colunas, especificacao, semente)
    avaliacoes = {
        c.nome: avaliar_configuracoes(
            c.F_treino, c.y_treino, configuracoes, c.folds_internos, semente
        )
        for c in contextos
    }
    escolhas = {
        c.nome: indice_escolhido(avaliacoes[c.nome]["rmse"]) for c in contextos[1:]
    }
    externos = {
        c.nome: avaliar_escolha(c, configuracoes[escolhas[c.nome]], semente) for c in contextos[1:]
    }
    return resumir_otimizacao(configuracoes, avaliacoes, externos, escolhas)

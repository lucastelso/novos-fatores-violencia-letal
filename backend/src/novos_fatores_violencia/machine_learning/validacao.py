"""
Validação cruzada comum para comparar modelos (roadmap 4.8).

Todos os modelos usam as mesmas partições (`RepeatedKFold` 5×3, semente fixa, sobre a
amostra ordenada por código IBGE) e as mesmas métricas, na escala da taxa. Tudo o que é
ajustado aos dados é ajustado só no treino de cada fold, a partir das variáveis brutas:
a padronização e a PCA temática (com as âncoras de sinal), o λ da Box-Cox e o próprio
modelo. O teste é padronizado e projetado com os parâmetros do treino.

Para contraste, o mesmo procedimento ajustado na amostra inteira dá as métricas "dentro
da amostra", que é o que o TCC reportou (Tabela 9).

Ressalva: os hiperparâmetros do RF do TCC foram escolhidos olhando a amostra inteira;
a estimativa sem esse viés vem da otimização com CV aninhada (roadmap 4.9).
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final, Literal

import numpy as np
import numpy.typing as npt
import polars as pl

from novos_fatores_violencia.machine_learning.particoes import (
    N_FOLDS,
    N_REPETICOES,
    SEMENTE_CV,
    particoes,
)
from novos_fatores_violencia.machine_learning.pca_extractor import ExtratorPCATematico
from novos_fatores_violencia.machine_learning.random_forest import novo_random_forest
from novos_fatores_violencia.machine_learning.regression_models import (
    TRANSFORMATIONS,
    metricas_escala_taxa,
    reverter_y,
    transformar_y,
)

Vetor = npt.NDArray[np.float64]
Matriz = npt.NDArray[np.float64]

ModeloComparado = Literal["rlm", "log_rlm", "rlm_bc", "rf_tcc"]
MODELOS: Final[tuple[ModeloComparado, ...]] = ("rlm", "log_rlm", "rlm_bc", "rf_tcc")
TRANSFORMACAO_DO_MODELO: Final[dict[str, TRANSFORMATIONS]] = {
    "rlm": "nenhuma",
    "log_rlm": "ln",
    "rlm_bc": "boxcox",
}

COLUNA_LINHA: Final = "_linha"

__all__ = [
    "particoes",
    "comparar_modelos",
    "comparar_previsores",
    "fatores_treino_teste",
    "ajustar_e_prever",
]

# (linhas do treino, fatores do treino, y do treino, linhas a prever, fatores a prever) → ŷ
# na escala da taxa. As linhas permitem ao previsor usar atributos fixos dos municípios,
# como a UF no multinível.
Previsor = Callable[
    [npt.NDArray[np.intp], "Matriz", "Vetor", npt.NDArray[np.intp], "Matriz"], "Vetor"
]
# O previsor de cada especificação da PCA (a ordem dos fatores vem dos temas dela)
FabricaPrevisor = Callable[["Especificacao"], Previsor]


@dataclass(frozen=True, slots=True)
class Especificacao:
    """Temas e âncoras de uma especificação da PCA (ver temas_pca.ESPECIFICACOES)."""

    temas: Mapping[str, Sequence[str]]
    ancoras: Mapping[str, str]


def fatores_treino_teste(
    X_bruto: Matriz,
    colunas: Sequence[str],
    especificacao: Especificacao,
    treino: npt.NDArray[np.intp],
    teste: npt.NDArray[np.intp] | None,
) -> tuple[Matriz, Matriz | None]:
    """
    Escores da PCA temática ajustada só nas linhas de `treino`; as de `teste` são
    padronizadas e projetadas com os parâmetros do treino.
    """
    extrator = ExtratorPCATematico(especificacao.temas, especificacao.ancoras, COLUNA_LINHA)

    def _quadro(linhas: npt.NDArray[np.intp]) -> pl.DataFrame:
        return pl.DataFrame(X_bruto[linhas], schema=list(colunas), orient="row").with_row_index(
            COLUNA_LINHA
        )

    quadro_treino = _quadro(treino)
    F_treino = extrator.fit_transform(quadro_treino).drop(COLUNA_LINHA).to_numpy()
    if teste is None:
        return F_treino, None
    return F_treino, extrator.transform(_quadro(teste)).drop(COLUNA_LINHA).to_numpy()


def ajustar_e_prever(
    modelo: ModeloComparado, F_treino: Matriz, y_treino: Vetor, F_prever: Matriz
) -> Vetor:
    """Ajusta o modelo no treino e devolve as previsões na escala da taxa."""
    if modelo == "rf_tcc":
        floresta = novo_random_forest().fit(F_treino, y_treino)
        return np.asarray(floresta.predict(F_prever), dtype=np.float64)
    transformacao = TRANSFORMACAO_DO_MODELO[modelo]
    # λ da Box-Cox estimado só no y do treino
    y_ajuste, lambda_bc = transformar_y(y_treino, transformacao)
    com_constante = np.column_stack([np.ones(F_treino.shape[0]), F_treino])
    beta, *_ = np.linalg.lstsq(com_constante, y_ajuste, rcond=None)
    z = np.column_stack([np.ones(F_prever.shape[0]), F_prever]) @ beta
    return reverter_y(z, transformacao, lambda_bc)


def _resumo(valores: Sequence[float]) -> dict[str, float]:
    return {"media": float(np.mean(valores)), "dp": float(np.std(valores, ddof=1))}


def comparar_previsores(
    X_bruto: Matriz,
    y: Vetor,
    colunas: Sequence[str],
    especificacoes: Mapping[str, Especificacao],
    fabricas: Mapping[str, FabricaPrevisor],
    n_folds: int = N_FOLDS,
    n_repeticoes: int = N_REPETICOES,
    semente: int = SEMENTE_CV,
) -> dict[str, Any]:
    """
    Para cada especificação × previsor (`fabricas`: nome do modelo → previsor da
    especificação):

    - `dentro_amostra`: PCA, transformação e modelo ajustados nas n linhas e avaliados
      nelas (o procedimento do TCC);
    - `fora_amostra`: média e desvio-padrão, nos `n_folds × n_repeticoes` folds, de
      RMSE, MAE e R² do fold (1 − SQR/SQT do teste);
    - `oof`: métricas das previsões fora da amostra empilhadas (cada município previsto
      uma vez por repetição), em média sobre as repetições;
    - `previsto_oof`: previsão fora da amostra de cada município, média das repetições
      (para o gráfico y × ŷ).
    """
    n = y.size
    folds = particoes(n, n_folds, n_repeticoes, semente)
    todas = np.arange(n)
    resultados: list[dict[str, Any]] = []

    for nome_espec, especificacao in especificacoes.items():
        F_total, _ = fatores_treino_teste(X_bruto, colunas, especificacao, todas, None)
        fatores_por_fold = [
            fatores_treino_teste(X_bruto, colunas, especificacao, treino, teste)
            for treino, teste in folds
        ]
        for modelo, fabrica in fabricas.items():
            prever = fabrica(especificacao)
            dentro = metricas_escala_taxa(y, prever(todas, F_total, y, todas, F_total))
            oof = np.full((n_repeticoes, n), np.nan)
            por_fold: dict[str, list[float]] = {"rmse": [], "mae": [], "r_quadrado": []}
            for k, ((treino, teste), (F_treino, F_teste)) in enumerate(
                zip(folds, fatores_por_fold, strict=True)
            ):
                assert F_teste is not None
                previsto = prever(treino, F_treino, y[treino], teste, F_teste)
                oof[k // n_folds, teste] = previsto
                metricas = metricas_escala_taxa(y[teste], previsto)
                for chave in por_fold:
                    por_fold[chave].append(metricas[chave])
            por_repeticao = [metricas_escala_taxa(y, oof[r]) for r in range(n_repeticoes)]
            resultados.append(
                {
                    "especificacao": nome_espec,
                    "modelo": modelo,
                    "dentro_amostra": dentro,
                    "fora_amostra": {chave: _resumo(v) for chave, v in por_fold.items()},
                    "oof": {
                        chave: float(np.mean([m[chave] for m in por_repeticao]))
                        for chave in ("mse", "rmse", "mae", "r_quadrado", "corr_quadrado")
                    },
                    "previsto_oof": np.mean(oof, axis=0).tolist(),
                }
            )
    return {
        "particoes": {
            "n": int(n),
            "n_folds": n_folds,
            "n_repeticoes": n_repeticoes,
            "semente": semente,
        },
        "resultados": resultados,
    }


def _fabrica_do_modelo(modelo: ModeloComparado) -> FabricaPrevisor:
    def _fabrica(_especificacao: Especificacao) -> Previsor:
        def _prever(
            _treino: npt.NDArray[np.intp], F_treino: Matriz, y_treino: Vetor,
            _linhas: npt.NDArray[np.intp], F_prever: Matriz,
        ) -> Vetor:
            return ajustar_e_prever(modelo, F_treino, y_treino, F_prever)

        return _prever

    return _fabrica


def comparar_modelos(
    X_bruto: Matriz,
    y: Vetor,
    colunas: Sequence[str],
    especificacoes: Mapping[str, Especificacao],
    modelos: Sequence[ModeloComparado] = MODELOS,
    n_folds: int = N_FOLDS,
    n_repeticoes: int = N_REPETICOES,
    semente: int = SEMENTE_CV,
) -> dict[str, Any]:
    """`comparar_previsores` com os modelos de `MODELOS` (RLM, Log-RLM, RLM-BC, RF do TCC)."""
    return comparar_previsores(
        X_bruto,
        y,
        colunas,
        especificacoes,
        {modelo: _fabrica_do_modelo(modelo) for modelo in modelos},
        n_folds,
        n_repeticoes,
        semente,
    )

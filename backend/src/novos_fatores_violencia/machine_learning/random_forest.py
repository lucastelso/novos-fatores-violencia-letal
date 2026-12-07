"""
Random Forest Regressor do estudo.

O modelo do TCC (`modelo_rf_683.pkl`, scikit-learn 1.5.2) foi treinado com os
hiperparâmetros abaixo em 265 dos 282 municípios: `train_test_split(train_size=0.94,
random_state=42)` sobre as linhas ordenadas por código IBGE (a ordem de
`fatores_pca.parquet`). O scikit-learn 1.9 reproduz as previsões do pickle com
|Δ| < 10⁻¹³ (verificado em 06/12/2026). A busca que gerou esses valores não está no
código legado; no notebook, o modelo foi escolhido pelo R² do conjunto de teste
(ESTADO §4.7).
"""

from collections.abc import Mapping
from typing import Any, Final

import numpy as np
import numpy.typing as npt
from sklearn.ensemble import RandomForestRegressor
from sklearn.inspection import partial_dependence
from sklearn.metrics import r2_score
from sklearn.model_selection import train_test_split

from novos_fatores_violencia.machine_learning.particoes import N_FOLDS, particoes
from novos_fatores_violencia.machine_learning.regression_models import metricas_escala_taxa

HIPERPARAMETROS_TCC: Final[dict[str, Any]] = {
    "n_estimators": 313,
    "max_depth": 36,
    "max_features": 1,
    "min_samples_split": 3,
    "min_samples_leaf": 2,
    "ccp_alpha": 0.31051051051051054,
    "bootstrap": True,
}
SEMENTE_TCC: Final = 42
# Fração de treino da partição do TCC (265 treino / 17 teste em 282)
TREINO_TCC: Final = 0.94


def novo_random_forest(
    hiperparametros: Mapping[str, Any] = HIPERPARAMETROS_TCC, random_state: int = SEMENTE_TCC
) -> RandomForestRegressor:
    """RF com `n_jobs=1`: dentro do pool, o paralelismo é dos workers, não do sklearn."""
    return RandomForestRegressor(**hiperparametros, random_state=random_state, n_jobs=1)


Vetor = npt.NDArray[np.float64]
Matriz = npt.NDArray[np.float64]

N_PERMUTACOES: Final = 10
PONTOS_PDP: Final = 30


def particao_tcc(n: int) -> tuple[npt.NDArray[np.intp], npt.NDArray[np.intp]]:
    """Treino e teste do TCC: 94/6 com semente 42, sobre linhas ordenadas por código IBGE."""
    treino, teste = train_test_split(
        np.arange(n), train_size=TREINO_TCC, random_state=SEMENTE_TCC
    )
    return np.asarray(treino), np.asarray(teste)


def _r2(y: Vetor, previsto: Vetor) -> float:
    return float(r2_score(y, previsto))


def _importancia_permutacao(
    modelos: list[RandomForestRegressor],
    folds: list[tuple[npt.NDArray[np.intp], npt.NDArray[np.intp]]],
    F: Matriz,
    y: Vetor,
    semente: int,
) -> tuple[Vetor, Vetor]:
    """
    Queda média do R² do fold de teste ao embaralhar cada fator (`N_PERMUTACOES` vezes
    por fold), com os modelos já ajustados no treino de cada fold. Fora da amostra,
    ao contrário da importância por impureza, que é medida no treino.
    """
    gerador = np.random.default_rng(semente)
    quedas = np.empty((F.shape[1], len(folds) * N_PERMUTACOES))
    for k, (modelo, (_, teste)) in enumerate(zip(modelos, folds, strict=True)):
        F_teste, y_teste = F[teste], y[teste]
        base = _r2(y_teste, modelo.predict(F_teste))
        for j in range(F.shape[1]):
            for r in range(N_PERMUTACOES):
                embaralhado = F_teste.copy()
                embaralhado[:, j] = gerador.permutation(embaralhado[:, j])
                quedas[j, k * N_PERMUTACOES + r] = base - _r2(
                    y_teste, modelo.predict(embaralhado)
                )
    return quedas.mean(axis=1), quedas.std(axis=1, ddof=1)


def avaliar_random_forest(
    F: Matriz,
    y: Vetor,
    nomes: list[str],
    hiperparametros: Mapping[str, Any] = HIPERPARAMETROS_TCC,
    series_y: Mapping[int, Vetor] | None = None,
    semente: int = SEMENTE_TCC,
) -> dict[str, Any]:
    """
    Avalia o RF com os hiperparâmetros dados sobre os fatores `F` (linhas ordenadas por
    código IBGE, alinhadas a `y` e às séries de `series_y`):

    - `particao_tcc`: treino em 94% e teste em 6% (o procedimento do TCC), com as
      previsões de todos os municípios;
    - `dentro_amostra`: modelo ajustado nos n municípios e avaliado neles;
    - `fora_amostra`: previsões fora da amostra nas partições comuns (RepeatedKFold 5×3);
    - `importancias`: impureza no modelo completo e no da partição do TCC (Tabela 11,
      com os hiperparâmetros do TCC) e queda de R² por permutação fora da amostra;
    - `dependencia_parcial`: PDP de cada fator no modelo completo;
    - `validacao_temporal`: R² do modelo da partição do TCC e do completo contra a taxa
      de cada ano de `series_y` (Figura 20 do TCC; mesmas unidades e X fixo).
    """
    n = y.size
    treino, teste = particao_tcc(n)
    modelo_tcc = novo_random_forest(hiperparametros, semente).fit(F[treino], y[treino])
    previsto_tcc = np.asarray(modelo_tcc.predict(F), dtype=np.float64)
    modelo = novo_random_forest(hiperparametros, semente).fit(F, y)
    previsto = np.asarray(modelo.predict(F), dtype=np.float64)

    folds = particoes(n)
    n_folds = N_FOLDS
    oof = np.full((len(folds) // n_folds, n), np.nan)
    por_fold: dict[str, list[float]] = {"rmse": [], "mae": [], "r_quadrado": []}
    modelos_rep0: list[RandomForestRegressor] = []
    for k, (tr, te) in enumerate(folds):
        modelo_fold = novo_random_forest(hiperparametros, semente).fit(F[tr], y[tr])
        p = np.asarray(modelo_fold.predict(F[te]), dtype=np.float64)
        oof[k // n_folds, te] = p
        metricas = metricas_escala_taxa(y[te], p)
        for chave in por_fold:
            por_fold[chave].append(metricas[chave])
        if k < n_folds:
            modelos_rep0.append(modelo_fold)
    permutacao, permutacao_dp = _importancia_permutacao(
        modelos_rep0, folds[:n_folds], F, y, semente
    )
    por_repeticao = [metricas_escala_taxa(y, oof[r]) for r in range(oof.shape[0])]

    dependencia = []
    for j, nome in enumerate(nomes):
        pdp = partial_dependence(modelo, F, [j], grid_resolution=PONTOS_PDP, kind="average")
        dependencia.append(
            {
                "fator": nome,
                "grade": np.asarray(pdp["grid_values"][0]).tolist(),
                "media": np.asarray(pdp["average"][0]).tolist(),
            }
        )

    temporal = []
    for ano, y_ano in sorted((series_y or {}).items()):
        valido = np.isfinite(y_ano)
        if valido.sum() < 3:
            continue
        temporal.append(
            {
                "ano": int(ano),
                "n": int(valido.sum()),
                "r_quadrado_particao_tcc": _r2(y_ano[valido], previsto_tcc[valido]),
                "r_quadrado_modelo_completo": _r2(y_ano[valido], previsto[valido]),
            }
        )

    conjunto = np.full(n, "treino", dtype=object)
    conjunto[teste] = "teste"
    return {
        "particao_tcc": {
            "n_treino": int(treino.size),
            "n_teste": int(teste.size),
            "r_quadrado_treino": _r2(y[treino], previsto_tcc[treino]),
            "teste": metricas_escala_taxa(y[teste], previsto_tcc[teste]),
            "previsto": previsto_tcc.tolist(),
            "conjunto": conjunto.tolist(),
        },
        "dentro_amostra": metricas_escala_taxa(y, previsto),
        "fora_amostra": {
            "folds": {
                chave: {"media": float(np.mean(v)), "dp": float(np.std(v, ddof=1))}
                for chave, v in por_fold.items()
            },
            "oof": {
                chave: float(np.mean([m[chave] for m in por_repeticao]))
                for chave in ("mse", "rmse", "mae", "r_quadrado", "corr_quadrado")
            },
            "previsto": np.mean(oof, axis=0).tolist(),
        },
        "importancias": [
            {
                "fator": nome,
                "impureza": float(modelo.feature_importances_[j]),
                "impureza_particao_tcc": float(modelo_tcc.feature_importances_[j]),
                "permutacao": float(permutacao[j]),
                "permutacao_dp": float(permutacao_dp[j]),
            }
            for j, nome in enumerate(nomes)
        ],
        "dependencia_parcial": dependencia,
        "validacao_temporal": temporal,
    }

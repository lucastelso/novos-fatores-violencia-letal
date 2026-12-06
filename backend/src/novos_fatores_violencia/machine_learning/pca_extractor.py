"""
PCA temática: um fator por tema, o 1º componente principal das variáveis padronizadas.

O sinal de um componente principal não é identificado: v e −v explicam a mesma
variância, e a regra com que o scikit-learn escolhe o sinal mudou entre versões (a 1.5,
do TCC, e a 1.9 discordam no fator Emprego, cujos dois coeficientes são ±1/√2). Por isso
o sinal de cada tema é fixado por uma variável âncora, que precisa ter coeficiente
positivo. Isso torna os escores reprodutíveis entre versões e explicita a interpretação
(ex.: no tema Infraestrutura, mais água encanada = valor maior do fator).
"""

from collections.abc import Mapping, Sequence
from typing import Any, Self

import numpy as np
import numpy.typing as npt
import polars as pl
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from sklearn.utils.validation import check_is_fitted


class ExtratorPCATematico(BaseEstimator, TransformerMixin):  # type: ignore[misc]
    """
    Transformer do scikit-learn sobre `pl.DataFrame`.

    - `dicionario_temas`: tema → variáveis (colunas de X), na ordem desejada;
    - `ancoras_sinal`: tema → variável cujo coeficiente deve ser positivo; temas sem
      âncora ficam com o sinal que o scikit-learn devolver;
    - `id_col`: coluna repassada ao resultado do `transform`.

    Atributos depois do `fit` (por tema): `scalers_`, `pcas_`, `sinais_` (+1 ou −1
    aplicado ao componente do scikit-learn), `variancia_explicada_` e `loadings_`
    (`fator_<tema>` → variável → coeficiente já com o sinal).
    """

    def __init__(
        self,
        dicionario_temas: Mapping[str, Sequence[str]],
        ancoras_sinal: Mapping[str, str] | None = None,
        id_col: str = "id_dim_municipio",
    ) -> None:
        self.dicionario_temas = dicionario_temas
        self.ancoras_sinal = ancoras_sinal
        self.id_col = id_col

    def _mask_linhas_validas(self, X: pl.DataFrame, variaveis: Sequence[str]) -> pl.Series:
        faltantes = [v for v in variaveis if v not in X.columns]
        if faltantes:
            raise KeyError(f"Variáveis ausentes no DataFrame: {faltantes}")

        # is_finite() em colunas float barra null, NaN e +/-inf de uma só vez
        exprs = [
            pl.col(v).is_finite().fill_null(False)
            if X.schema[v].is_float()
            else pl.col(v).is_not_null()
            for v in variaveis
        ]
        return X.select(pl.all_horizontal(exprs)).to_series()

    def fit(self, X: pl.DataFrame, y: Any = None, **fit_params: Any) -> Self:
        self.scalers_: dict[str, StandardScaler] = {}
        self.pcas_: dict[str, PCA] = {}
        self.sinais_: dict[str, float] = {}
        self.loadings_: dict[str, dict[str, float]] = {}
        self.variancia_explicada_: dict[str, float] = {}
        ancoras = dict(self.ancoras_sinal or {})

        for tema, variaveis in self.dicionario_temas.items():
            variaveis = list(variaveis)
            mask = self._mask_linhas_validas(X, variaveis)
            X_tema = X.filter(mask).select(variaveis)

            if X_tema.is_empty():
                raise ValueError(f"Fator '{tema}' abortado: nenhuma linha válida.")

            scaler = StandardScaler()
            X_scaled = scaler.fit_transform(X_tema.to_numpy())
            self.scalers_[tema] = scaler

            pca = PCA(n_components=1, random_state=42)
            pca.fit(X_scaled)
            self.pcas_[tema] = pca
            self.variancia_explicada_[tema] = float(pca.explained_variance_ratio_[0])

            componente = pca.components_[0]
            sinal = 1.0
            if tema in ancoras:
                if ancoras[tema] not in variaveis:
                    raise KeyError(f"Âncora '{ancoras[tema]}' não pertence ao tema '{tema}'.")
                if componente[variaveis.index(ancoras[tema])] < 0:
                    sinal = -1.0
            self.sinais_[tema] = sinal
            self.loadings_[f"fator_{tema}"] = {
                v: float(c) for v, c in zip(variaveis, componente * sinal, strict=True)
            }

        return self

    def transform(self, X: pl.DataFrame) -> pl.DataFrame:
        check_is_fitted(self, ["scalers_", "pcas_", "sinais_"])
        colunas_fatores: list[pl.Series] = []

        for tema, variaveis in self.dicionario_temas.items():
            mask_series = self._mask_linhas_validas(X, variaveis)
            valid_mask = mask_series.to_numpy()

            fator_full = np.full(X.height, np.nan, dtype=np.float64)

            if valid_mask.any():
                X_valid = X.filter(mask_series).select(list(variaveis)).to_numpy()
                X_scaled = self.scalers_[tema].transform(X_valid)
                fator_full[valid_mask] = (
                    self.pcas_[tema].transform(X_scaled).ravel() * self.sinais_[tema]
                )

            # nan_to_null=True preserva a semântica de ausentes do Polars
            colunas_fatores.append(
                pl.Series(name=f"fator_{tema}", values=fator_full, nan_to_null=True)
            )

        return X.select(self.id_col).with_columns(colunas_fatores)

    def fit_transform(
        self, X: pl.DataFrame, y: Any = None, **fit_params: Any
    ) -> pl.DataFrame:
        return self.fit(X, y, **fit_params).transform(X)


def projetar_tema(
    X_tema: npt.NDArray[np.float64],
    coeficientes: Sequence[float],
    medias: Sequence[float],
    desvios: Sequence[float],
) -> npt.NDArray[np.float64]:
    """
    Escores de um tema com artefatos já ajustados: Σ coeficiente · (x − média) / desvio.

    É o `transform` do ajuste sem o objeto do scikit-learn (a média do PCA sobre dados
    padronizados é zero), o que permite projetar outro ano nos componentes gravados no
    banco. Linhas com algum valor ausente ou não finito resultam em NaN.
    """
    z = (X_tema - np.asarray(medias)) / np.asarray(desvios)
    escores: npt.NDArray[np.float64] = z @ np.asarray(coeficientes)
    escores[~np.isfinite(X_tema).all(axis=1)] = np.nan
    return escores

from typing import Any
import numpy as np
import polars as pl
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from sklearn.utils.validation import check_is_fitted


class ExtratorPCATematico(BaseEstimator, TransformerMixin):
    def __init__(
        self,
        dicionario_temas: dict[str, list[str]],
        temas_inverter_sinal: list[str] | None = None,
        id_col: str = "id_dim_municipio",
    ):
        self.dicionario_temas = dicionario_temas
        self.temas_inverter_sinal = temas_inverter_sinal
        self.id_col = id_col

    def _mask_linhas_validas(self, X: pl.DataFrame, variaveis: list[str]) -> pl.Series:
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

    def fit(self, X: pl.DataFrame, y: Any = None, **fit_params: Any):
        self.scalers_: dict[str, StandardScaler] = {}
        self.pcas_: dict[str, PCA] = {}
        self.loadings_: dict[str, dict[str, float]] = {}
        self.variancia_explicada_: dict[str, float] = {}

        temas_inverter = set(self.temas_inverter_sinal or ())

        for tema, variaveis in self.dicionario_temas.items():
            mask = self._mask_linhas_validas(X, variaveis)
            X_tema = X.filter(mask).select(variaveis)

            if X_tema.is_empty():
                raise ValueError(f"Fator '{tema}' abortado: nenhuma linha válida.")

            X_numpy = X_tema.to_numpy()

            scaler = StandardScaler()
            X_scaled = scaler.fit_transform(X_numpy)
            self.scalers_[tema] = scaler

            pca = PCA(n_components=1, random_state=42)
            pca.fit(X_scaled)
            self.pcas_[tema] = pca

            self.variancia_explicada_[tema] = float(pca.explained_variance_ratio_[0])

            multiplicador = -1.0 if tema in temas_inverter else 1.0
            loadings = pca.components_[0] * multiplicador
            self.loadings_[f"fator_{tema}"] = {
                v: float(c) for v, c in zip(variaveis, loadings)
            }

        return self

    def transform(self, X: pl.DataFrame) -> pl.DataFrame:
        check_is_fitted(self, ["scalers_", "pcas_"])
        temas_inverter = set(self.temas_inverter_sinal or ())
        colunas_fatores: list[pl.Series] = []

        for tema, variaveis in self.dicionario_temas.items():
            mask_series = self._mask_linhas_validas(X, variaveis)
            valid_mask = mask_series.to_numpy()

            fator_full = np.full(X.height, np.nan, dtype=np.float64)

            if valid_mask.any():
                X_valid = X.filter(mask_series).select(variaveis).to_numpy()
                X_scaled = self.scalers_[tema].transform(X_valid)
                fator_raw = self.pcas_[tema].transform(X_scaled).ravel()

                if tema in temas_inverter:
                    fator_raw = -fator_raw

                fator_full[valid_mask] = fator_raw

            # nan_to_null=True preserva a semântica de ausentes do Polars
            colunas_fatores.append(
                pl.Series(name=f"fator_{tema}", values=fator_full, nan_to_null=True)
            )

        return X.select(self.id_col).with_columns(colunas_fatores)

    # Stub base.pyi do sklearn ainda não inclui pl.DataFrame em MatrixLike nem como retorno
    def fit_transform(  # type: ignore[override]
        self, X: pl.DataFrame, y: Any = None, **fit_params: Any
    ) -> pl.DataFrame:
        return self.fit(X, y, **fit_params).transform(X)
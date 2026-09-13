import polars as pl
import numpy as np
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from sklearn.base import BaseEstimator, TransformerMixin

class ExtratorPCATematico(BaseEstimator, TransformerMixin):
    """
    Transformador Scikit-Learn customizado para realizar PCA em blocos temáticos.
    Refatorado para operar NATIVAMENTE com o motor em Rust do Polars.
    """
    
    def __init__(self, dicionario_temas: dict, temas_inverter_sinal: list = None, id_col: str = "id_dim_municipio"):
        self.dicionario_temas = dicionario_temas
        self.temas_inverter_sinal = temas_inverter_sinal or []
        self.id_col = id_col 

        self._scalers = {}
        self._pcas = {}
        self.loadings_ = {}
        self.variancia_explicada_ = {}

    def fit(self, X: pl.DataFrame, y=None):
        for tema, variaveis in self.dicionario_temas.items():
            faltantes = [v for v in variaveis if v not in X.columns]
            if faltantes:
                raise KeyError(f"Variáveis ausentes no tema '{tema}': {faltantes}")

            # Filtra a tabela removendo qualquer linha com Null nas colunas do tema
            X_tema = X.select(variaveis).drop_nulls()
            
            if X_tema.is_empty():
                raise ValueError(f"Fator {tema} abortado. Todas as linhas possuem dados nulos.")
            
            X_numpy = X_tema.to_numpy()
            
            scaler = StandardScaler()
            X_scaled = scaler.fit_transform(X_numpy)
            self._scalers[tema] = scaler
            
            pca = PCA(n_components=1, random_state=42)
            pca.fit(X_scaled)
            self._pcas[tema] = pca
            
            self.variancia_explicada_[tema] = pca.explained_variance_ratio_[0]
            
            multiplicador = -1 if tema in self.temas_inverter_sinal else 1
            loadings = pca.components_[0] * multiplicador
            
            # Salva o loading como um dicionário nativo python
            self.loadings_[f'fator_{tema}'] = dict(zip(variaveis, loadings))

        return self

    def transform(self, X: pl.DataFrame) -> pl.DataFrame:
        """
        Calcula os fatores usando Left Joins nativos do Polars para garantir alinhamento perfeito.
        """
        df_resultado = X.select([self.id_col])
        
        for tema, variaveis in self.dicionario_temas.items():
            df_validos = X.select([self.id_col] + variaveis).drop_nulls()
            
            if df_validos.is_empty():
                df_resultado = df_resultado.with_columns(pl.lit(None).cast(pl.Float64).alias(f'fator_{tema}'))
                continue
                
            scaler = self._scalers[tema]
            pca = self._pcas[tema]
            
            X_numpy = df_validos.select(variaveis).to_numpy()
            
            X_scaled = scaler.transform(X_numpy)
            fator_raw = pca.transform(X_scaled).flatten()
            
            multiplicador = -1 if tema in self.temas_inverter_sinal else 1
            fator_final = fator_raw * multiplicador
            
            df_fator_tema = pl.DataFrame({
                self.id_col: df_validos[self.id_col],
                f'fator_{tema}': fator_final
            })
            
            df_resultado = df_resultado.join(df_fator_tema, on=self.id_col, how="left")
            
        # Opcional: Devolve a base original junto com os fatores gerados
        # df_out = X.join(df_resultado, on=self.id_col, how="left")
        
        return df_resultado

    def fit_transform(self, X: pl.DataFrame, y=None) -> pl.DataFrame:
        return self.fit(X, y).transform(X)
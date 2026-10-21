import os
from pathlib import Path

import polars as pl
import pytest

# Settings() é instanciado no import do pacote. Valores fictícios: nenhum teste
# abre conexão com o banco (o repositório é substituído quando necessário).
for _variavel, _valor in {
    "POSTGRES_USER": "teste",
    "POSTGRES_PASSWORD": "teste",
    "POSTGRES_DB": "teste",
    "DB_HOST": "localhost",
    "DB_PORT": "5432",
}.items():
    os.environ.setdefault(_variavel, _valor)

DADOS_LEGADO = (
    Path(__file__).resolve().parents[1] / "src" / "novos_fatores_violencia" / "dados_legado"
)


@pytest.fixture(scope="session")
def fatores_2010() -> pl.DataFrame:
    """
    Os 282 municípios do estudo de 2010 no formato de consolidado_modelagem:
    taxa_violencia e os cinco fatores da PCA em float64, com o código IBGE
    como rótulo.
    """
    return (
        pl.read_parquet(DADOS_LEGADO / "fatores_pca.parquet")
        .rename(str.lower)
        .with_columns(
            pl.col(pl.Float32).cast(pl.Float64),
            pl.col("cod").cast(pl.String).alias("nome_municipio"),
        )
    )

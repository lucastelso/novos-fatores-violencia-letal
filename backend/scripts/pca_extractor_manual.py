"""
Script manual (não é teste do pytest): roda a PCA temática sobre os indicadores do
banco de desenvolvimento e imprime os fatores e a variância explicada.

Uso (com o Postgres de dev no ar e o .env na raiz):
    cd backend && uv run python scripts/pca_extractor_manual.py
"""

import asyncio
from itertools import chain

import polars as pl

from novos_fatores_violencia.core.database import AsyncSessionLocal
from novos_fatores_violencia.machine_learning.pca_extractor import ExtratorPCATematico
from novos_fatores_violencia.services.consulta_indicadores import IndicadoresBase

THEMES = {
    "populacao": ["pop_total_residente"],
    "educacao": ["pop_agua_encanada", "agua_esgotamento_inadequados"],
    "emprego": ["formal_trab", "pop_econ_ativa"],
}

INDEX_COLS = ["unidade", "uf", "cod_ibge"]
TARGET_INDICATORS = list(chain.from_iterable(THEMES.values()))


def _transformar_dados(df: pl.DataFrame) -> pl.DataFrame:
    """Formato longo (um indicador por linha) → largo (um indicador por coluna)."""
    df_pivot = df.filter(pl.col("cod_indicador").is_in(TARGET_INDICATORS)).pivot(
        on="cod_indicador",
        values="valor_agregado",
        index=INDEX_COLS,
    )

    colunas_presentes = [c for c in TARGET_INDICATORS if c in df_pivot.columns]
    return df_pivot.select(*INDEX_COLS, *colunas_presentes)


async def main() -> None:
    async with AsyncSessionLocal() as session:
        collector = IndicadoresBase(session=session)
        # O service devolve pl.DataFrame (o envelope {"status", "dados"} é da rota)
        resultado = await collector.agregar_indicador()

        df_consolidado = await asyncio.to_thread(_transformar_dados, resultado)
        print(df_consolidado)

        pca = ExtratorPCATematico(dicionario_temas=THEMES, id_col="cod_ibge")
        df_pca = pca.fit_transform(df_consolidado)

        print(df_pca)
        print(pca.variancia_explicada_)


if __name__ == "__main__":
    asyncio.run(main())

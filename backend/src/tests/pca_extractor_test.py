from novos_fatores_violencia.machine_learning.pca_extractor import ExtratorPCATematico
from novos_fatores_violencia.services.consulta_indicadores import IndicadoresBase
from novos_fatores_violencia.utils.statstests import teste_vif
from novos_fatores_violencia.core.database import AsyncSessionLocal

from itertools import chain
import asyncio
import polars as pl
import numpy as np

THEMES = {
    "populacao": ["pop_total_residente"],
    "educacao": ["pop_agua_encanada", "agua_esgotamento_inadequados"],
    "emprego": ["formal_trab", "pop_econ_ativa"],
}

INDEX_COLS = ["unidade", "uf", "cod_ibge"]
TARGET_INDICATORS = list(chain.from_iterable(THEMES.values()))



def _transformar_dados(dados: list[dict]) -> pl.DataFrame:
    df = pl.DataFrame(dados)

    df_pivot = (
        df.filter(pl.col("cod_indicador").is_in(TARGET_INDICATORS))
        .pivot(
            on="cod_indicador",
            values="valor_agregado",
            index=INDEX_COLS,
        )
    )

    colunas_presentes = [c for c in TARGET_INDICATORS if c in df_pivot.columns]
    return df_pivot.select(*INDEX_COLS, *colunas_presentes)

# def _gerar_fatores(temas: dict[str, list[str]]): 


async def main() -> None:
    async with AsyncSessionLocal() as session:
        collector = IndicadoresBase(session=session)
        resultado = await collector.agregar_indicador()

        df_consolidado = await asyncio.to_thread(
            _transformar_dados, resultado.get("dados", [])
        )
        print(df_consolidado)

        pca = ExtratorPCATematico(
            dicionario_temas=THEMES,
            id_col = "cod_ibge"
        )

        df_pca = pca.fit_transform(df_consolidado.with_columns(pl.col(col) for col in TARGET_INDICATORS))

        print(df_pca)

        print(pca.variancia_explicada_)



if __name__ == "__main__":
    asyncio.run(main())
    
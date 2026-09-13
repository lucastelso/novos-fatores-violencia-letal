import asyncio
from typing import Dict, List
import polars as pl
from sqlalchemy.ext.asyncio import AsyncSession
from concurrent.futures import ProcessPoolExecutor

from novos_fatores_violencia.core.repository import FetchFromDB
from novos_fatores_violencia.machine_learning.pca_extractor import ExtratorPCATematico

class ConsolidacaoModelagemService(FetchFromDB):
    """
    Serviço analítico pesado.
    Lê a tabela fato (fato_indicadores_brutos) massivamente, faz o pivot 
    para o formato "One Big Table" (OBT) e despacha o processamento do PCA 
    para o pool de workers isolado.
    """

    def __init__(self, session: AsyncSession, process_pool: ProcessPoolExecutor):
        super().__init__(session)
        self.process_pool = process_pool # incorpora o ProcessPoll da api na classe

    async def extrair_matriz_desnormalizada(self, ano: int) -> pl.DataFrame:
        """
        Extrai TODOS os indicadores do ano solicitado em uma única tacada 
        e pivota transformando indicadores em colunas.
        """
        query = """
            SELECT 
                fato.id_dim_municipio,
                ind.cod_indicador,
                fato.valor_indicador
            FROM fato_indicadores_brutos AS fato
            JOIN dim_indicadores AS ind
                ON ind.id_dim_indicador = fato.id_dim_indicador
            WHERE fato.ano_referencia = :ano
        """

        df_long = await self.fetch_as_polars(query_sql=query, params={"ano": ano})
        
        if df_long.is_empty():
            return df_long

        def _pivot_sync(df: pl.DataFrame) -> pl.DataFrame:
            return df.pivot(
                values="valor_indicador",
                index="id_dim_municipio",
                columns="cod_indicador",
                aggregate_function="first" # Como a Fato é única por município/ano/indicador, "first" é seguro
            )

        df_obt = await asyncio.to_thread(_pivot_sync, df_long)
        return df_obt

    async def gerar_fatores_pca(
        self, 
        dicionario_temas: Dict[str, List[str]], 
        temas_inverter_sinal: List[str], 
        ano: int
    ) -> pl.DataFrame:
        """
        Gera os escores finais do PCA (Desigualdade, Educação, etc.) orquestrando
        a extração assíncrona e o processamento síncrono no ProcessPoolExecutor.
        """
        
        df_matriz_base = await self.extrair_matriz_desnormalizada(ano)
        
        if df_matriz_base.is_empty():
            raise ValueError(f"Nenhum dado encontrado para o ano {ano}.")

        loop = asyncio.get_running_loop()
        
        df_fatores = await loop.run_in_executor(
            self.process_pool, 
            self._executar_pca_sincrono,  # Função encapsulada abaixo
            df_matriz_base,
            dicionario_temas,
            temas_inverter_sinal
        )

        return df_fatores

    @staticmethod
    def _executar_pca_sincrono(
        df: pl.DataFrame, 
        dicionario_temas: dict, 
        temas_inverter_sinal: list
    ) -> pl.DataFrame:
        """
        Worker Function (Roda 100% isolada no ProcessPool).
        Instancia a classe scikit-learn customizada que criamos na interação passada.
        """
        extrator = ExtratorPCATematico(
            dicionario_temas=dicionario_temas, 
            temas_inverter_sinal=temas_inverter_sinal
        )
        
        df_resultados = extrator.fit_transform(df)
        
        # Opcional: Se quiser que a matriz final contenha TANTO as variáveis 
        # brutas quanto os novos fatores calculados:
        # df_consolidado = df.join(df_resultados, on="id_dim_municipio", how="left")
        
        return df_resultados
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

    async def extrair_matriz_desnormalizada(self, ano: int, pop_minima: int = 100_000, filtrar_populacao: bool = True) -> pl.DataFrame:
        """
        Extrai TODOS os indicadores do ano solicitado em uma única tacada 
        e pivota transformando indicadores em colunas.
        
        Args:
            ano: O ano de referência censitária/IPEA.
            pop_minima: O ponto de corte populacional.
            filtrar_populacao: Se True, aplica a regra da pop_minima. Se False, traz o Brasil inteiro.
        """
        
        # Lógica Condicional: Define como a amostra inicial é desenhada
        if filtrar_populacao:
            # CTE restritiva: Só passa quem bate a meta de população no ano vigente
            cte_amostra = """
            WITH amostra_valida AS (
                SELECT fato.id_dim_municipio
                FROM fato_indicadores_brutos AS fato
                JOIN dim_indicadores AS ind 
                    ON ind.id_dim_indicador = fato.id_dim_indicador
                WHERE ind.cod_indicador = 'pop_total_residente'
                AND fato.ano_referencia = :ano
                AND fato.valor_indicador >= :pop_minima
            )
            """
        else:
            cte_amostra = """
            WITH amostra_valida AS (
                SELECT DISTINCT id_dim_municipio
                FROM fato_indicadores_brutos
                WHERE ano_referencia = :ano
            )
            """

        query = f"""
            {cte_amostra}
            
            SELECT 
                fato.id_dim_municipio,
                ind.cod_indicador,
                fato.valor_indicador
            FROM fato_indicadores_brutos AS fato
            JOIN dim_indicadores AS ind
                ON ind.id_dim_indicador = fato.id_dim_indicador
            WHERE fato.ano_referencia = :ano
            AND fato.id_dim_municipio IN (SELECT id_dim_municipio FROM amostra_valida)
        """

        # Parâmetros injetados com segurança pelo driver do banco
        params = {"ano": ano}
        if filtrar_populacao:
            params["pop_minima"] = pop_minima

        # 1. IO Bound: Traz a base bruta da amostra selecionada
        df_long = await self.fetch_as_polars(query_sql=query, params=params)
        
        if df_long.is_empty():
            return df_long

        # 2. CPU Bound: Pivota para matriz
        def _pivot_sync(df: pl.DataFrame) -> pl.DataFrame:
            return df.pivot(
                values="valor_indicador",
                index="id_dim_municipio",
                columns="cod_indicador",
                aggregate_function="first"
            )

        df_obt = await asyncio.to_thread(_pivot_sync, df_long)
        return df_obt

    async def gerar_fatores_pca(
        self, 
        dicionario_temas: Dict[str, List[str]], 
        temas_inverter_sinal: List[str], 
        ano: int,
        pop_minima: int = 100_000,
        filtrar_populacao: bool = True
    ) -> pl.DataFrame:
        
        df_matriz_base = await self.extrair_matriz_desnormalizada(ano, pop_minima, filtrar_populacao)
        
        if df_matriz_base.is_empty():
            tipo_amostra = f"cidades acima de {pop_minima} habitantes" if filtrar_populacao else "todos os municípios"
            raise ValueError(f"Nenhum dado encontrado para {tipo_amostra} no ano {ano}.")

        loop = asyncio.get_running_loop()
        
        df_fatores = await loop.run_in_executor(
            self.process_pool, 
            self._executar_pca_sincrono,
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
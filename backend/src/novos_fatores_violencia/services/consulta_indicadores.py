import asyncio
from typing import Any, Dict, Optional, Literal, Union, List
import polars as pl

from novos_fatores_violencia.utils.mapeamentos import dict_nome_indicador_variavel
from novos_fatores_violencia.core.erros_http import EntradaInvalida
from novos_fatores_violencia.core.repository import FetchFromDB

class IndicadoresBase(FetchFromDB):
    """
    Herda a classeFetchFromDB e usa o método fetch_as_polars
    para coletar dados do postgres, alocar em um DataFrame
    do Polars e enviar
    """

    MAPA_AGRUPAMENTO = {
        "municipio":"nome_municipio",
        'uf':'uf',
        'regiao':'regiao' 
    }

    UNIDADES_AGRUPAMENTO = Literal['municipio', 'uf', 'regiao']

    INDICADORES = Literal[dict_nome_indicador_variavel.keys()]

    dict_indicadores = dict_nome_indicador_variavel

    async def listar_dim_indicadores(self) -> Dict[str, Any]:
        """
        Lista todos os indicadores presentes 
        na tabela dimensão correspondente.
        """
        query = """
            SELECT 
                cod_indicador, 
                nome_indicador, 
                explicacao_indicador, 
                fonte_indicador 
            FROM dim_indicadores;
            """

        df = await self.fetch_as_polars(query)

        return {
            "status": "sucesso",
            "dados": df.to_dicts()
            }

    async def agregar_indicador(
            self, 
            unidade_agrupamento: UNIDADES_AGRUPAMENTO = 'municipio', 
            pop_minima: int = 100_000,
            ano: int = 2010
        ) -> Dict[str, Any]:
        """
        Coleta todos os indicadores de todos os municipios dado uma população mínima
        e ano de referência do indicador
        """

        if unidade_agrupamento not in self.MAPA_AGRUPAMENTO:
            raise EntradaInvalida(f"Unidade Inválida. Use {list(self.MAPA_AGRUPAMENTO.keys())}")

        col_agrupamento = self.MAPA_AGRUPAMENTO.get(unidade_agrupamento)

        # Lógica Dinâmica: Colunas e agregações por granularidade
        if unidade_agrupamento == 'municipio':
            colunas_select = f"mun.{col_agrupamento} AS unidade, mun.uf, mun.cod_ibge"
            calc_valor = "ROUND(fato.valor_indicador::numeric, 2)::double precision AS valor_agregado"
            clausula_group_by = ""
            clausula_order_by = f"ORDER BY mun.uf, mun.{col_agrupamento}, ind.nome_indicador"
        else:
            # Para UF e Região, apenas a unidade consolidada basta
            colunas_select = f"mun.{col_agrupamento} AS unidade"
            calc_valor = "ROUND(AVG(fato.valor_indicador)::numeric, 2)::double precision AS valor_agregado"
            clausula_group_by = f"""
            GROUP BY 
                mun.{col_agrupamento}, 
                ind.cod_indicador, 
                ind.nome_indicador
            """
            clausula_order_by = f"ORDER BY mun.{col_agrupamento}, ind.nome_indicador"

        query = f"""
            WITH pop_filtrada AS (
                SELECT fato.id_dim_municipio
                FROM fato_indicadores_brutos AS fato
                JOIN dim_indicadores AS ind 
                    ON ind.id_dim_indicador = fato.id_dim_indicador
                WHERE ind.cod_indicador = 'pop_total_residente'
                AND fato.ano_referencia = :ano
                AND fato.valor_indicador >= :pop_minima
            )
            
            SELECT 
                {colunas_select},
                ind.cod_indicador,
                ind.nome_indicador,
                {calc_valor}
            FROM dim_municipios AS mun
            JOIN fato_indicadores_brutos AS fato 
                ON fato.id_dim_municipio = mun.id_dim_municipio
            JOIN dim_indicadores AS ind 
                ON fato.id_dim_indicador = ind.id_dim_indicador
            WHERE fato.id_dim_municipio IN (SELECT id_dim_municipio FROM pop_filtrada)
            AND fato.ano_referencia = :ano
            {clausula_group_by}
            {clausula_order_by};
        """

        df = await self.fetch_as_polars(
            query_sql=query,
            params={
                'unidade_agrupamento': unidade_agrupamento,
                'ano': ano,
                'pop_minima': pop_minima,
            }
        )

        return {
            "status": "sucesso",
            "dados": df.to_dicts()
            }
    
    async def comparar_indicadores(
            self,
            indicador_1: str,
            indicador_2: str,
            unidade_agrupamento: UNIDADES_AGRUPAMENTO = 'municipio',
            ano: int = 2010,
            pop_minima: int = 100_000,
            normalizacao: Literal['nenhuma', 'log', 'zscore'] = 'nenhuma' # NOVO PARÂMETRO
        ) -> Dict[str, Any]:

            if unidade_agrupamento not in self.MAPA_AGRUPAMENTO:
                raise EntradaInvalida(f"Unidade Inválida. Use {list(self.MAPA_AGRUPAMENTO.keys())}")

            col_agrupamento = self.MAPA_AGRUPAMENTO.get(unidade_agrupamento)
            indicador_1_cod = dict_nome_indicador_variavel.get(indicador_1, indicador_1)
            indicador_2_cod = dict_nome_indicador_variavel.get(indicador_2, indicador_2)

            if unidade_agrupamento == 'municipio':
                colunas_select = f"(mun.nome_municipio || ' - ' || mun.uf) AS unidade"
                func_agg = "MAX" 
            else:
                colunas_select = f"mun.{col_agrupamento} AS unidade"
                func_agg = "AVG"

            # CTE injetada para garantir a robustez do Scatterplot
            query = f"""
                WITH pop_filtrada AS (
                    SELECT fato.id_dim_municipio
                    FROM fato_indicadores_brutos AS fato
                    JOIN dim_indicadores AS ind 
                        ON ind.id_dim_indicador = fato.id_dim_indicador
                    WHERE ind.cod_indicador = 'pop_total_residente'
                    AND fato.ano_referencia = :ano
                    AND fato.valor_indicador >= :pop_minima
                )
                SELECT 
                    {colunas_select},
                    ROUND({func_agg}(fato.valor_indicador::numeric) FILTER (WHERE ind.cod_indicador = :indicador_1_cod), 2)::DOUBLE PRECISION AS valor_indicador_1,
                    ROUND({func_agg}(fato.valor_indicador::numeric) FILTER (WHERE ind.cod_indicador = :indicador_2_cod), 2)::DOUBLE PRECISION AS valor_indicador_2
                FROM fato_indicadores_brutos AS fato
                JOIN dim_municipios AS mun
                    ON fato.id_dim_municipio = mun.id_dim_municipio
                JOIN dim_indicadores AS ind
                    ON fato.id_dim_indicador = ind.id_dim_indicador
                WHERE ind.cod_indicador IN (:indicador_1_cod, :indicador_2_cod)
                    AND fato.ano_referencia = :ano
                    AND fato.id_dim_municipio IN (SELECT id_dim_municipio FROM pop_filtrada)
                GROUP BY 
                    1
                HAVING {func_agg}(fato.valor_indicador::numeric) FILTER (WHERE ind.cod_indicador = :indicador_1_cod) IS NOT NULL
                AND {func_agg}(fato.valor_indicador::numeric) FILTER (WHERE ind.cod_indicador = :indicador_2_cod) IS NOT NULL
                ORDER BY 
                    1;      
            """

            df = await self.fetch_as_polars(
                query_sql=query, 
                params={'indicador_1_cod': indicador_1_cod, 'indicador_2_cod': indicador_2_cod, 'ano': ano, 'pop_minima': pop_minima}
            )

            if df.is_empty() or normalizacao == 'nenhuma':
                return {"status": "vazio", "dados": []}

            # NORMALIZAÇÃO POLARS (Fora da Thread assíncrona pq é muito rápido)
            colunas_alvo = ["valor_indicador_1", "valor_indicador_2"]
            
            if normalizacao == 'log':
                # Log Natural (ln). Soma-se 1 para evitar log(0)
                df = df.with_columns([
                    pl.col(c).add(1).log().alias(c) for c in colunas_alvo
                ])
            elif normalizacao == 'zscore':
                # Padronização Z (Média 0, Desvio Padrão 1)
                df = df.with_columns([
                    ((pl.col(c) - pl.col(c).mean()) / pl.col(c).std()).alias(c) for c in colunas_alvo
                ])

            return {
                "status": "sucesso",
                "dados": df.to_dicts()
                }
    async def estatisticas_indicador(
                self,
                indicador: Union[str, List[str]] = "taxa_violencia_letal",
                unidade_agrupamento: str = 'uf',
                ano: int = 2010
        ) -> Dict[str, Any]:
            """
            Extrai os dados brutos via SQL e delega o processamento estatístico 
            ao Polars em uma thread separada, evitando bloqueio do Event Loop. A
            ideia aqui é coletar os indicadores e calcular estatísticas descritivas 
            média, mediana, quartis, variância, desvio padrão) para o frontend fazer
            apenas o trabalho de criar os boxplots e gráficos de dispersão. 
            A função é assíncrona, mas a parte pesada do Polars é delegada para uma thread separada.
            """

            if unidade_agrupamento not in ['uf', 'regiao']:
                raise EntradaInvalida(f"Unidade Inválida. Use {['uf', 'regiao']}")

            col_agrupamento = self.MAPA_AGRUPAMENTO.get(unidade_agrupamento)

            # Padronização da entrada para lista, facilitando o binding do SQL
            if isinstance(indicador, str):
                indicadores = [indicador]
            else:   
                indicadores = indicador

            colunas_select = f"mun.{col_agrupamento} AS unidade"
                
            query = f"""
                SELECT 
                    {colunas_select},
                    ind.nome_indicador,
                    fato.valor_indicador
                FROM dim_municipios as mun
                JOIN fato_indicadores_brutos as fato
                    ON fato.id_dim_municipio = mun.id_dim_municipio
                JOIN dim_indicadores as ind
                    ON fato.id_dim_indicador = ind.id_dim_indicador
                WHERE ind.cod_indicador = ANY(:indicadores)
                    AND fato.ano_referencia = :ano
            """

            # Tarefa I/O Bound: Apenas espera o banco e a rede entregarem os dados
            df_bruto = await self.fetch_as_polars(
                query_sql=query,
                params={'indicadores': indicadores, 'ano': ano}
            )

            if df_bruto.is_empty():
                return {"status": "vazio", "dados": []}
            # Tarefa CPU Bound: Delega a rotina pesada do Polars para uma Thread Worker
            df_estatisticas = await asyncio.to_thread(
                self._processar_estatisticas,
                df=df_bruto,
                unidade_agrupamento=unidade_agrupamento
            )

            return {
            "status": "sucesso",
            "dados": df_estatisticas.to_dicts()
            }

    @staticmethod
    def _processar_estatisticas(df: pl.DataFrame, unidade_agrupamento: str) -> pl.DataFrame:
        chaves_agrupamento = ["unidade", "nome_indicador"]
        if unidade_agrupamento == 'municipio':
            chaves_agrupamento.extend(["uf", "cod_ibge"])

        return (
            df.group_by(chaves_agrupamento)
            .agg([
                pl.col("valor_indicador").min().alias("minimo"), 
                pl.col("valor_indicador").quantile(0.25).alias("q1"),
                pl.col("valor_indicador").median().alias("mediana"),
                pl.col("valor_indicador").quantile(0.75).alias("q3"),
                pl.col("valor_indicador").max().alias("maximo"),
                pl.col("valor_indicador").mean().round(2).alias("media"),
                pl.col("valor_indicador").var().round(4).alias("variancia"),
                pl.col("valor_indicador").std().round(4).alias("desvio_padrao")
            ])
            .sort(chaves_agrupamento)
        )

    async def get_fatores(
            self, 
            ano_referencia: int, 
            df: bool,
            get_nome_municipio: bool = False, 
            get_uf: bool = False, 
            get_regiao: bool = False
        ) -> pl.DataFrame:
            """
            Coleta os fatores calculados pela PCA para o ano de referência. 
            Monta dinamicamente a query SQL injetando apenas as colunas espaciais necessárias,
            poupando banda de rede e processamento.
            """

            colunas_select = [
                "f.id_dim_municipio",
                "f.ano_referencia",
                "f.taxa_violencia",
                "f.fator_populacao",
                "f.fator_educacao",
                "f.fator_infraestrutura",
                "f.fator_pobreza_desigualdade",
                "f.fator_emprego"
            ]

            join_clausula = ""

            if any([get_nome_municipio, get_uf, get_regiao]):
                join_clausula = "JOIN dim_municipios AS m ON f.id_dim_municipio = m.id_dim_municipio"
                
                if get_nome_municipio:
                    colunas_select.append("m.nome_municipio")
                    colunas_select.append("m.cod_ibge") 
                if get_uf:
                    colunas_select.append("m.uf")
                if get_regiao:
                    colunas_select.append("m.regiao")

            # Converte a lista do Python em uma string formatada para o SQL
            colunas_sql = ",\n            ".join(colunas_select)

            query = f"""
                SELECT 
                    {colunas_sql}
                FROM consolidado_modelagem AS f
                {join_clausula}
                WHERE f.ano_referencia = :ano
            """
            
            df_fatores = await self.fetch_as_polars(
                query_sql=query,
                params={"ano": ano_referencia}
            )

            return df_fatores
from typing import Optional, Literal
from polars import DataFrame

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

    async def listar_dim_indicadores(self) -> DataFrame:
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

        return await self.fetch_as_polars(query)

    async def agregar_indicador(
            self, 
            unidade_agrupamento: str = 'municipio', 
            pop_minima: int = 100_000,
            ano: int = 2010
        ) -> DataFrame:

        if unidade_agrupamento not in self.MAPA_AGRUPAMENTO:
            raise ValueError(f"Unidade Inválida. Use {list(self.MAPA_AGRUPAMENTO.keys())}")

        col_agrupamento = self.MAPA_AGRUPAMENTO.get(unidade_agrupamento)

        # Lógica Dinâmica: Colunas e agregações por granularidade
        if unidade_agrupamento == 'municipio':
            # Traz o UF separado para estilização e o IBGE para os mapas no frontend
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

        return await self.fetch_as_polars(
            query_sql=query,
            params={
                'unidade_agrupamento': unidade_agrupamento,
                'ano': ano,
                'pop_minima': pop_minima,
            }
        )
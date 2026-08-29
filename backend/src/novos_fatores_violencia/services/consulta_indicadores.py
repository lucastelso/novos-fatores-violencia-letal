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
            unidade_agrupamento: UNIDADES_AGRUPAMENTO = 'municipio', 
            pop_minima: int = 100_000,
            ano: int = 2010
        ) -> DataFrame:
        """ 
        Coleta todos os indicadores agrupados por 
        unidade de agregação. Otimiza a consulta evitando
        agregação (AVG e GROUP BY) quando a granularidade é municipal.
        """

        if unidade_agrupamento not in self.MAPA_AGRUPAMENTO:
            raise ValueError(f"Unidade Inválida. Use {list(self.UNIDADES_AGRUPAMENTO)}")

        col_agrupamento = self.MAPA_AGRUPAMENTO.get(unidade_agrupamento)

        # Ignora a agregação se for município
        if unidade_agrupamento == 'municipio':
            calc_valor = "ROUND(fato.valor_indicador::numeric, 2)::double precision AS valor_agregado"
            clausula_group_by = ""
        else:
            calc_valor = "ROUND(AVG(fato.valor_indicador)::numeric, 2)::double precision AS valor_agregado"
            clausula_group_by = f"""
            GROUP BY 
                mun.{col_agrupamento}, 
                ind.cod_indicador, 
                ind.nome_indicador
            """

        query = f"""
            -- 1. CTE: Isola os municípios que batem a meta populacional no ano específico
            WITH pop_filtrada AS (
                SELECT fato.id_dim_municipio
                FROM fato_indicadores_brutos AS fato
                JOIN dim_indicadores AS ind 
                    ON ind.id_dim_indicador = fato.id_dim_indicador
                WHERE ind.cod_indicador = 'pop_total_residente'
                AND fato.ano_referencia = :ano
                AND fato.valor_indicador >= :pop_minima
            )
            
            -- 2. Query Principal: Puxa todos os indicadores apenas para a amostra filtrada
            SELECT 
                mun.{col_agrupamento} AS unidade,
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
            ORDER BY 
                mun.{col_agrupamento}, 
                ind.nome_indicador;
        """

        return await self.fetch_as_polars(
            query_sql=query,
            params={
                'ano': ano,
                'pop_minima': pop_minima,
            }
        )

from novos_fatores_violencia.core.repository import FetchDataBase


class IndicadoresBase(FetchDataBase):
    """Herda FetchFromDB"""
    async def listar_dim_indicadores(self):
        """
        Lista todos os indicadores presentes 
        na tabela dimensão correspondente.
        """
        query = """
            SELECT *
            FROM dim_indicadores;
            """
        try:
            df = await self.fetch_as_polars(query)
        except Exception:
            raise
        
        return {
            'status': 'sucesso',
            'dados': df.to_dicts()}

    async def listar_indicador_group(self, unidade_agrupamento: str = 'municipio'):
        pass

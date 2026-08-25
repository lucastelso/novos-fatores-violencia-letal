import asyncio
import httpx
import polars as pl
from typing import List, Dict, Any, Optional

from novos_fatores_violencia.core.logger import logger

class IpeaAPI:
    """
    Cliente assíncrono e de alta performance para a API OData4 do IPEA.
    """
    
    BASE_URL = "http://ipeadata.gov.br/api/odata4"

    def __init__(self, timeout: int = 15):
        self.timeout = timeout

    async def _fetch_json(self, url: str) -> List[Dict[str, Any]]:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(url)
                response.raise_for_status()
                return response.json().get('value', [])
            except httpx.HTTPStatusError as e:
                logger.error(f"Erro HTTP {e.response.status_code} ao acessar {url}.")
                raise
            except httpx.RequestError as e:
                logger.error(f"Erro de conexão com a API do IPEA: {e}")
                raise

    async def get_metadados(
            self, 
            keyword: Optional[str] = None,
            fonte: Optional[str] = None,
            periodicidade: Optional[str] = None,
            apenas_ativas: bool = True
        ) -> pl.DataFrame:
            url = f"{self.BASE_URL}/Metadados"
            data = await self._fetch_json(url)
            
            if not data:
                return pl.DataFrame()

            def _process_metadados(raw_data: List[Dict[str, Any]]) -> pl.DataFrame:
                df = pl.DataFrame(raw_data)
                
                if apenas_ativas:
                    df = df.filter(pl.col("SERSTATUS") == "A")
                if keyword:
                    df = df.filter(
                        pl.col("SERNOME").str.contains(f"(?i){keyword}") | 
                        pl.col("SERCOMENTARIO").str.contains(f"(?i){keyword}")
                    )
                if fonte:
                    df = df.filter(pl.col("FNTNOME").str.contains(f"(?i){fonte}"))
                if periodicidade:
                    df = df.filter(pl.col("PERNOME").str.contains(f"(?i){periodicidade}"))
                
                # Renomeia as colunas para o padrão da DimensaoIndicadores
                # e seleciona apenas o que importa para o banco
                df = df.select([
                    pl.col("SERCODIGO").alias("cod_indicador"),
                    pl.col("SERNOME").alias("nome_indicador"),
                    pl.col("SERCOMENTARIO").alias("explicacao_indicador"),
                    pl.col("FNTNOME").alias("fonte_indicador")
                ])
                
                return df

            df = await asyncio.to_thread(_process_metadados, data)
            return df

    async def get_metadado_serie(self, series_code: str) -> Dict[str, Any]:
        """
        Busca os detalhes de uma única série diretamente no endpoint de Metadados.
        Retorna um dicionário mapeado para a tabela DimensaoIndicadores do banco de dados.
        """
        url = f"{self.BASE_URL}/Metadados('{series_code}')"
        
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(url)
                response.raise_for_status()
                data = response.json().get('value', [])
                
                # A API do IPEA pode retornar uma lista com um elemento ou o objeto direto
                if isinstance(data, list) and len(data) > 0:
                    data = data[0]
                elif not data:
                    logger.warning(f"Metadados não encontrados para a série: {series_code}")
                    return {}

                return {
                    "cod_indicador": data.get("SERCODIGO", ""),
                    "nome_indicador": data.get("SERNOME", ""),
                    "explicacao_indicador": data.get("SERCOMENTARIO", ""),
                    "fonte_indicador": data.get("FNTNOME", "")
                }
                
            except httpx.HTTPStatusError as e:
                logger.error(f"Erro HTTP {e.response.status_code} ao buscar metadados de {series_code}.")
                return {}

    async def get_series(self, series_code: str, ano: Optional[int] = None) -> pl.DataFrame:
        """
        Faz o GET na série e retorna um Polars DataFrame limpo.
        Se 'ano' for fornecido, filtra a matriz apenas para o ano desejado.
        """
        url = f"{self.BASE_URL}/ValoresSerie(SERCODIGO='{series_code}')"
        data = await self._fetch_json(url)

        if not data:
            logger.warning(f"Nenhum dado retornado para a série: {series_code}")
            return pl.DataFrame()

        def _process_dataframe(raw_data: List[Dict[str, Any]]) -> pl.DataFrame:
            df = pl.DataFrame(raw_data)
            
            df = df.with_columns([
                # Slice dos 10 primeiros caracteres ("2022-01-01") eliminando o lixo do timezone e hora
                pl.col("VALDATA").str.slice(0, 10).str.to_datetime("%Y-%m-%d").alias("data_referencia"),
                pl.col("VALVALOR").cast(pl.Float64, strict=False).alias("valor")
            ])
            
            if ano:
                df = df.filter(pl.col("data_referencia").dt.year() == ano)
                  
            df = df.sort("data_referencia")
            return df

        df_limpo = await asyncio.to_thread(_process_dataframe, data)
        logger.info(f"Série {series_code} carregada. ({df_limpo.height} linhas extraídas)")
        return df_limpo
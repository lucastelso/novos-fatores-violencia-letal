import asyncio
from typing import Any, Literal, overload

import polars as pl
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from novos_fatores_violencia.core.logger import logger


class FetchFromDB:
    """
    Repositório base focado em extração vetorizada: SQL puro e parametrizado ->
    Polars. Sem ORM em caminho quente. As classes de consulta (indicadores, fatores)
    herdam daqui para reutilizar o fetch_as_polars.

    Regras para quem herda:
    - SQL sempre parametrizado (`:nome` + dict em `params`); f-string só para
      identificadores de uma lista branca.
    - Selecionar só as colunas necessárias e filtrar no SQL antes de ir para o Polars.
    - Nunca logar o conteúdo dos dados.
    """

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    # O tipo de retorno segue o valor de lazy: DataFrame por padrão, LazyFrame com
    # lazy=True
    @overload
    async def fetch_as_polars(
        self,
        query_sql: str,
        params: dict[str, Any] | None = None,
        lazy: Literal[False] = False,
    ) -> pl.DataFrame: ...

    @overload
    async def fetch_as_polars(
        self,
        query_sql: str,
        params: dict[str, Any] | None = None,
        *,
        lazy: Literal[True],
    ) -> pl.LazyFrame: ...

    async def fetch_as_polars(
        self,
        query_sql: str,
        params: dict[str, Any] | None = None,
        lazy: bool = False,
    ) -> pl.DataFrame | pl.LazyFrame:
        try:
            # 1. I/O bound
            result = await self.session.execute(text(query_sql), params or {})

            # 2. CPU bound
            def _rows_to_polars() -> pl.DataFrame | pl.LazyFrame:
                columns = list(result.keys())
                raw_rows = result.fetchall()

                if not raw_rows:
                    logger.warning("Query retornou vazia. Instanciando Polars vazio.")
                    df = pl.DataFrame(schema=columns)
                    return df.lazy() if lazy else df

                # Tipos inferidos com todas as linhas: com o padrão (100), uma coluna
                # nula no início e preenchida depois derrubava a construção.
                df = pl.DataFrame(
                    list(map(tuple, raw_rows)),
                    schema=columns,
                    orient="row",
                    infer_schema_length=None,
                )
                return df.lazy() if lazy else df

            return await asyncio.to_thread(_rows_to_polars)

        except Exception:
            logger.error("Falha na extração vetorizada", exc_info=True)
            raise

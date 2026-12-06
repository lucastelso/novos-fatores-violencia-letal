"""
Carga em massa com o COPY do psycopg.

O DataFrame vai em lotes CSV para uma tabela temporária da transação corrente; o
chamador faz depois um `INSERT … SELECT … ON CONFLICT` contra ela. Assim a carga fica
idempotente (o upsert usa as constraints únicas) e as chaves substitutas (`id_dim_*`)
são resolvidas no próprio banco, por JOIN, sem trazer mapeamentos para a memória.

Nomes de tabela, colunas e tipos vêm do código do ETL, nunca de entrada externa, e ainda
assim entram como identificadores do `psycopg.sql`.
"""

import asyncio
from typing import Any

import polars as pl
from psycopg import sql
from sqlalchemy.ext.asyncio import AsyncSession

TAMANHO_LOTE = 50_000


async def conexao_psycopg(sessao: AsyncSession) -> Any:
    """A `psycopg.AsyncConnection` da transação corrente da sessão."""
    conexao = await sessao.connection()
    bruta = await conexao.get_raw_connection()
    return bruta.driver_connection


def comandos_temporaria(tabela: str, tipos: dict[str, str]) -> tuple[sql.Composed, sql.Composed]:
    """CREATE TEMP TABLE (descartada no commit) e o COPY correspondente, nessa ordem."""
    colunas = list(tipos)
    definicao = sql.SQL(", ").join(
        sql.SQL("{} {}").format(sql.Identifier(coluna), sql.SQL(tipos[coluna]))
        for coluna in colunas
    )
    criar = sql.SQL("CREATE TEMP TABLE {} ({}) ON COMMIT DROP").format(
        sql.Identifier(tabela), definicao
    )
    copiar = sql.SQL("COPY {} ({}) FROM STDIN (FORMAT csv)").format(
        sql.Identifier(tabela), sql.SQL(", ").join(map(sql.Identifier, colunas))
    )
    return criar, copiar


async def copiar_para_temporaria(
    sessao: AsyncSession,
    df: pl.DataFrame,
    tabela: str,
    tipos: dict[str, str],
    lote: int = TAMANHO_LOTE,
) -> None:
    """
    Cria a tabela temporária `tabela` com as colunas de `tipos` (nome → tipo SQL) e copia
    `df` para ela. `df` precisa ter exatamente essas colunas; a ordem é a de `tipos`.

    Nulos viram campo vazio no CSV, que o COPY lê como NULL. Floats saem com a
    representação mais curta que volta ao mesmo f64 (sem perda).
    """
    if set(df.columns) != set(tipos):
        raise ValueError(f"Colunas {sorted(df.columns)} não batem com {sorted(tipos)}.")

    criar, copiar = comandos_temporaria(tabela, tipos)
    df = df.select(list(tipos))
    pg = await conexao_psycopg(sessao)
    async with pg.cursor() as cursor:
        await cursor.execute(sql.SQL("DROP TABLE IF EXISTS {}").format(sql.Identifier(tabela)))
        await cursor.execute(criar)
        async with cursor.copy(copiar) as copia:
            for fatia in df.iter_slices(lote):
                dados = await asyncio.to_thread(fatia.write_csv, None, include_header=False)
                await copia.write(dados)

"""
Ambiente do Alembic: migrações assíncronas com o psycopg 3.

A URL vem do core/config.py (o mesmo .env da API). A engine é própria, sem o
statement_timeout de 18 s da API: uma migração ou um ALTER sobre a tabela fato pode
passar disso legitimamente.
"""

import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

from novos_fatores_violencia.core.config import settings
from novos_fatores_violencia.models.indicadores import Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Gera o SQL sem conectar (alembic upgrade --sql); só o dialeto importa."""
    context.configure(
        url="postgresql+psycopg://",
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def _executar_migracoes(conexao: Connection) -> None:
    context.configure(connection=conexao, target_metadata=target_metadata, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    engine = create_async_engine(
        settings.async_database_url,
        poolclass=pool.NullPool,
        connect_args={"connect_timeout": 10},
    )
    async with engine.connect() as conexao:
        await conexao.run_sync(_executar_migracoes)
    await engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())

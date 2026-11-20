from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from novos_fatores_violencia.core.config import settings
from novos_fatores_violencia.core.logger import logger

logger.debug(f"Conectando em: {settings.async_database_url.render_as_string(hide_password=True)}")

engine = create_async_engine(
    settings.async_database_url,
    echo=False,
    # Erros do SQLAlchemy não carregam os parâmetros das consultas para o log
    hide_parameters=True,
    pool_size=10,
    max_overflow=5,
    pool_recycle=1800,
    # Testa a conexão antes de usar: conexões derrubadas por firewall ou reinício do
    # banco não viram erro na primeira requisição
    pool_pre_ping=True,
    # Sem conexão livre em 5 s, falha logo em vez de esperar além do proxy
    pool_timeout=5,
    connect_args={
        "connect_timeout": 10,
        # Abaixo do proxy_read_timeout do Nginx (20 s): uma consulta mais longa que
        # isso já viraria 504 para o usuário e seguiria ocupando a conexão
        "options": "-c statement_timeout=18000",
    },
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Sessão do banco por requisição; desfaz a transação se a rota falhar."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

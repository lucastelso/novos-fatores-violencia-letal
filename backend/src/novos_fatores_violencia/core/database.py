from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from novos_fatores_violencia.core.config import settings
from novos_fatores_violencia.core.logger import logger

logger.debug(f"Conectando em: {settings.async_database_url.render_as_string(hide_password=True)}")

engine = create_async_engine(
    settings.async_database_url, 
    echo=False, 
    pool_size=10, 
    max_overflow=20,
    pool_pre_ping=True, 
    connect_args={
        "connect_timeout": 10,
        "options": "-c statement_timeout=60000"
    }
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine, 
    class_=AsyncSession, 
    expire_on_commit=False,
    autoflush=False
)

async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI

from novos_fatores_violencia.api.r_dashboard import router as dashboard_router
from novos_fatores_violencia.api.r_ml_models import router as ml_router
from novos_fatores_violencia.core.config import settings
from novos_fatores_violencia.core.logger import logger
from novos_fatores_violencia.core.process_pool import (
    MAX_WORKERS,
    encerrar_pool,
    iniciar_pool,
)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    iniciar_pool()
    # Uma vaga por worker do pool (ver core/check_thread_capacity.py)
    app.state.ml_semaphore = asyncio.Semaphore(MAX_WORKERS)
    logger.info(f"ProcessPool iniciado com {MAX_WORKERS} workers.")

    yield

    encerrar_pool()
    logger.info("ProcessPool encerrado.")


app = FastAPI(
    title="Novos Fatores Socioeconômicos da Violência Letal",
    lifespan=lifespan,
    # Documentação só com EXPOR_DOCS=true, sob o prefixo /api-dados para passar pelo
    # Nginx (location = /api-dados/docs tem CSP próprio para o Swagger UI). Sem ReDoc:
    # ele exigiria um CSP bem mais largo (fontes externas, workers via blob).
    docs_url="/api-dados/docs" if settings.EXPOR_DOCS else None,
    redoc_url=None,
    openapi_url="/api-dados/openapi.json" if settings.EXPOR_DOCS else None,
)

# Prefixo sob o qual o Nginx expõe a API. Precisa bater com o `location` do nginx.conf
# e, na Fase 5, com a baseURL do frontend (src/core/config.ts).
api_router = APIRouter(prefix="/api-dados")


@api_router.get("/health", tags=["Sistema"])
async def get_health() -> dict[str, str]:
    return {
        "status": "API FUNCIONAL!",
        "saudacao": ("Boas Vindas ao endpoint do projeto: NOVOS FATORES DA VIOLÊNCIA LETAL URBANA"),
    }


api_router.include_router(dashboard_router)
api_router.include_router(ml_router)

app.include_router(api_router)

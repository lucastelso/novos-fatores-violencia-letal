import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, HTTPException, status
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from novos_fatores_violencia.api.r_dashboard import router as dashboard_router
from novos_fatores_violencia.api.r_ml_models import router as ml_router
from novos_fatores_violencia.api.r_pca import router as pca_router
from novos_fatores_violencia.api.r_random_forest import router as rf_router
from novos_fatores_violencia.core.config import settings
from novos_fatores_violencia.core.database import get_db
from novos_fatores_violencia.core.logger import logger
from novos_fatores_violencia.core.process_pool import (
    MAX_WORKERS,
    MAX_WORKERS_JULIA,
    encerrar_pool,
    encerrar_pool_julia,
    iniciar_pool,
    iniciar_pool_julia,
)

# Prefixo sob o qual o Nginx expõe a API. Precisa bater com o `location` do nginx.conf
# e, na Fase 5, com a baseURL do frontend (src/core/config.ts).
PREFIXO_API = "/api"

# Assets do Swagger UI com versão fixa (o padrão do FastAPI usa a tag flutuante @5).
# A CSP do nginx libera este CDN somente na location /api/docs.
SWAGGER_UI_DIST = "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.34.0"


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    iniciar_pool()
    # Uma vaga por worker do pool (ver core/check_thread_capacity.py): cada requisição
    # de ML submete uma única tarefa ao pool (folds e repetições rodam dentro dela)
    app.state.ml_semaphore = asyncio.Semaphore(MAX_WORKERS)
    logger.info(f"ProcessPool iniciado com {MAX_WORKERS} workers.")
    # Pool Julia (multinível): exceção ao pool único, com semáforo próprio
    iniciar_pool_julia(aquecer=settings.AQUECER_JULIA)
    app.state.julia_semaphore = asyncio.Semaphore(MAX_WORKERS_JULIA)

    yield

    encerrar_pool_julia()
    encerrar_pool()
    logger.info("ProcessPool e pool Julia encerrados.")


app = FastAPI(
    title="Novos Fatores Socioeconômicos da Violência Letal",
    lifespan=lifespan,
    # Documentação só com EXPOR_DOCS=true, sob o prefixo da API para passar pelo Nginx
    # (a location = /api/docs tem CSP própria). O Swagger é servido pela rota abaixo,
    # com assets de versão fixa. Sem ReDoc: ele exigiria uma CSP bem mais larga.
    docs_url=None,
    redoc_url=None,
    openapi_url=f"{PREFIXO_API}/openapi.json" if settings.EXPOR_DOCS else None,
)

if settings.EXPOR_DOCS:

    @app.get(f"{PREFIXO_API}/docs", include_in_schema=False)
    async def get_docs() -> HTMLResponse:
        """Swagger UI da API, lendo o contrato em /api/openapi.json."""
        return get_swagger_ui_html(
            openapi_url=app.openapi_url or f"{PREFIXO_API}/openapi.json",
            title=f"{app.title} - Documentação",
            swagger_js_url=f"{SWAGGER_UI_DIST}/swagger-ui-bundle.js",
            swagger_css_url=f"{SWAGGER_UI_DIST}/swagger-ui.css",
            swagger_favicon_url="data:,",
        )


api_router = APIRouter(prefix=PREFIXO_API)


# Abaixo do timeout do healthcheck do compose (5 s)
TEMPO_LIMITE_HEALTH_S = 3.0


@api_router.get("/health", tags=["Sistema"])
async def get_health(session: Annotated[AsyncSession, Depends(get_db)]) -> dict[str, str]:
    """Saúde da API e do banco (usado pelo healthcheck do compose): 503 sem banco."""
    try:
        await asyncio.wait_for(session.execute(text("SELECT 1")), TEMPO_LIMITE_HEALTH_S)
    except (SQLAlchemyError, OSError, TimeoutError):
        logger.warning("Healthcheck: banco de dados indisponível.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Banco de dados indisponível.",
        ) from None
    return {
        "status": "API FUNCIONAL!",
        "banco": "ok",
        "saudacao": ("Boas Vindas ao endpoint do projeto: NOVOS FATORES DA VIOLÊNCIA LETAL URBANA"),
    }


api_router.include_router(dashboard_router)
api_router.include_router(ml_router)
api_router.include_router(pca_router)
api_router.include_router(rf_router)

app.include_router(api_router)

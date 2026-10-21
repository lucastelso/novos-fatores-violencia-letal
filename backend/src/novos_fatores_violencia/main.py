import asyncio
import multiprocessing
import os
from collections.abc import AsyncIterator
from concurrent.futures import ProcessPoolExecutor
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse

from novos_fatores_violencia.api.r_dashboard import router as dashboard_router
from novos_fatores_violencia.api.r_ml_models import router as ml_router
from novos_fatores_violencia.core.config import settings
from novos_fatores_violencia.core.logger import logger
from novos_fatores_violencia.services.ml_workers import limitar_threads_blas

LIMITE_PADRAO_WORKERS = 4

# Assets do Swagger UI com versão fixa (o padrão do FastAPI usa a tag flutuante @5).
# A CSP do nginx libera este CDN somente na location /docs.
SWAGGER_UI_DIST = "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.34.0"


def calcular_workers_ml(configurado: int | None, cpus_disponiveis: int) -> int:
    """
    ML_WORKERS, se configurado. Senão, as CPUs disponíveis menos uma (reservada
    ao event loop), entre 1 e LIMITE_PADRAO_WORKERS.
    """
    if configurado is not None:
        return configurado
    return max(1, min(cpus_disponiveis - 1, LIMITE_PADRAO_WORKERS))


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    logger.info("Iniciando aplicação e orquestrando escalonamento de CPU...")

    # sched_getaffinity respeita o cpuset do container, mas não a cota (--cpus):
    # em produção, defina ML_WORKERS de acordo com a cota
    cpus_disponiveis = len(os.sched_getaffinity(0))
    workers = calcular_workers_ml(settings.ML_WORKERS, cpus_disponiveis)

    logger.info(f"{cpus_disponiveis} CPUs disponíveis. Alocando {workers} workers para Machine Learning.")

    # Semáforo e Pool sincronizados com o mesmo limite: cada requisição de ML
    # submete uma única tarefa ao pool (folds e repetições rodam dentro dela)
    app.state.ml_semaphore = asyncio.Semaphore(workers)
    # spawn: o processo da API já tem threads (to_thread, conexões) e fork
    # copiaria esse estado para dentro dos workers
    app.state.process_pool = ProcessPoolExecutor(
        max_workers=workers,
        mp_context=multiprocessing.get_context("spawn"),
        initializer=limitar_threads_blas,
    )

    logger.info("ProcessPool e Semáforo de Backpressure inicializados com sucesso.")

    yield # HORA DO SHOW

    logger.info("Iniciando desligamento (Graceful Shutdown) pool...")
    app.state.process_pool.shutdown(wait=True, cancel_futures=True)
    logger.info("ProcessPool encerrado de forma segura.")


app = FastAPI(
    title='Novos Fatores Socioeconômicos da Violência Letal',
    lifespan=lifespan,
    # /docs é servido pela rota abaixo; o ReDoc não é usado
    docs_url=None,
    redoc_url=None,
)


@app.get('/docs', include_in_schema=False)
async def get_docs() -> HTMLResponse:
    """Swagger UI da API, lendo o contrato em /openapi.json."""
    return get_swagger_ui_html(
        openapi_url=app.openapi_url or '/openapi.json',
        title=f'{app.title} - Documentação',
        swagger_js_url=f'{SWAGGER_UI_DIST}/swagger-ui-bundle.js',
        swagger_css_url=f'{SWAGGER_UI_DIST}/swagger-ui.css',
        swagger_favicon_url='data:,',
    )


api_router = APIRouter(prefix='/api')

@api_router.get('/health', tags=['Sistema'])
async def get_health() -> dict[str, str]:
    return {
        'status': 'API FUNCIONAL!',
        "saudacao": "Boas Vindas ao endpoint do projeto: NOVOS FATORES DA VIOLÊNCIA LETAL URBANA"
    }

api_router.include_router(dashboard_router)
api_router.include_router(ml_router)

app.include_router(api_router)

import multiprocessing
import concurrent.futures
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, APIRouter
from novos_fatores_violencia.core.logger import logger
from novos_fatores_violencia.api.r_dashboard import router as dashboard_router
from novos_fatores_violencia.api.r_ml_models import router as ml_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Iniciando aplicação e orquestrando escalonamento de CPU...")
    
    cpu_total = multiprocessing.cpu_count()
    workers = max(1, cpu_total - 10)

    logger.info(f"Detectados {cpu_total} núcleos lógicos. Alocando {workers} workers para Machine Learning.")

    # Semáforo e Pool sincronizados com o mesmo limite
    app.state.ml_semaphore = asyncio.Semaphore(workers)
    app.state.process_pool = concurrent.futures.ProcessPoolExecutor(max_workers=workers)
    
    logger.info("ProcessPool e Semáforo de Backpressure inicializados com sucesso.")

    yield # HORA DO SHOW

    logger.info("Iniciando desligamento (Graceful Shutdown) pool...")
    app.state.process_pool.shutdown(wait=True, cancel_futures=True)
    logger.info("ProcessPool encerrado de forma segura.")
    

app = FastAPI(
    title='Novos Fatores Socioeconômicos da Violência Letal',
    lifespan=lifespan
)

api_router = APIRouter(prefix='/api-dados')

@api_router.get('/health', tags=['Sistema'])
async def get_health():
    return {
        'status': 'API FUNCIONAL!',
        "saudacao": "Boas Vindas ao endpoint do projeto: NOVOS FATORES DA VIOLÊNCIA LETAL URBANA"
    }

api_router.include_router(dashboard_router)
api_router.include_router(ml_router)

app.include_router(api_router)

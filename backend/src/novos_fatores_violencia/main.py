# fastapi, routers e autenticação
from contextlib import asynccontextmanager
from fastapi import FastAPI, APIRouter
import concurrent.futures
import multiprocessing

from novos_fatores_violencia.core.logger import logger


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Iniciando aplicação...")
    logger.info("Criando ProcessPool...")
    workers = max(1, multiprocessing.cpu_count() - 2)

    app.state.process_pool = concurrent.futures.ProcessPoolExecutor(max_workers=workers)
    logger.info(f"ProcessPool criado com {workers} threads")

    yield # HORA DO SHOW

    logger.info("Desligando ProcessPool...")
    app.state.process_pool.shutdown(wait=True, cancel_futures=True)


app = FastAPI(
    title='Novos Fatores Socioeconômicos da Violência Letal',
    lifespan=lifespan
)


api_router = APIRouter(prefix='/api-dados')

## router do dashboard

## router dos modelos



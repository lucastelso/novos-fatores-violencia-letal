# fastapi, routers e autenticação
from contextlib import asynccontextmanager
from fastapi import FastAPI, APIRouter
import concurrent.futures
import multiprocessing

from novos_fatores_violencia.core.logger import logger
from novos_fatores_violencia.core.database import engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Iniciando aplicação...")
    logger.info("Criando ProcessPool...")
    workers = max(1, multiprocessing.cpu_count() - 2)

    app.state.process_pool = concurrent.futures.ProcessPoolExecutor(max_workers=workers)
    logger.info(f"ProcessPool criado com {workers} threads")

    yield

    logger.info("Desligando ProcessPool...")
    app.state.process_pool.shutdown(wait=True, cancel_futures=True)


app = FastAPI(
    title='Novos Fatores Socioeconômicos da Violência Letal',
    lifespan=lifespan
)



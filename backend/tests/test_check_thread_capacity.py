"""
core/check_thread_capacity.py: vaga do semáforo durante a requisição; sem vaga em
0,5 s, HTTP 429. A vaga sempre volta, aconteça o que acontecer.
"""

import asyncio
import time
from collections.abc import Iterator
from types import SimpleNamespace
from typing import Any

import polars as pl
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from starlette.requests import Request

from novos_fatores_violencia.api.dependencias import get_indicadores_repo
from novos_fatores_violencia.core.check_thread_capacity import check_thread_capacity
from novos_fatores_violencia.main import app

ROTA = "/api/ml/regressao-linear"


def _requisicao(semaforo: asyncio.Semaphore) -> Request:
    app_falso = SimpleNamespace(state=SimpleNamespace(ml_semaphore=semaforo))
    return Request({"type": "http", "app": app_falso})


@pytest.mark.asyncio
async def test_segura_a_vaga_e_libera_no_fim() -> None:
    semaforo = asyncio.Semaphore(1)
    dependencia = check_thread_capacity(_requisicao(semaforo))

    await dependencia.__anext__()
    assert semaforo.locked()

    await dependencia.aclose()
    assert not semaforo.locked()


@pytest.mark.asyncio
async def test_libera_a_vaga_quando_o_handler_falha() -> None:
    semaforo = asyncio.Semaphore(1)
    dependencia = check_thread_capacity(_requisicao(semaforo))
    await dependencia.__anext__()

    with pytest.raises(RuntimeError):
        await dependencia.athrow(RuntimeError("falha no processamento"))
    assert not semaforo.locked()


@pytest.mark.asyncio
async def test_sem_vaga_responde_429_em_meio_segundo() -> None:
    semaforo = asyncio.Semaphore(0)
    dependencia = check_thread_capacity(_requisicao(semaforo))

    inicio = time.monotonic()
    with pytest.raises(HTTPException) as erro:
        await dependencia.__anext__()
    decorrido = time.monotonic() - inicio

    assert erro.value.status_code == 429
    assert 0.4 <= decorrido < 2.0
    # Não "devolve" uma vaga que nunca pegou
    assert semaforo.locked()


class RepoQueFalha:
    async def get_fatores(self, **_: Any) -> pl.DataFrame:
        raise RuntimeError("banco caiu")


@pytest.fixture
def cliente() -> Iterator[TestClient]:
    # Sem `with`: o lifespan não roda; o semáforo é posto à mão em cada teste
    app.dependency_overrides[get_indicadores_repo] = lambda: RepoQueFalha()
    yield TestClient(app, raise_server_exceptions=False)
    app.dependency_overrides.pop(get_indicadores_repo, None)


def test_http_sem_vaga_responde_429(cliente: TestClient) -> None:
    app.state.ml_semaphore = asyncio.Semaphore(0)

    resposta = cliente.post(ROTA, json={})

    assert resposta.status_code == 429
    assert "capacidade máxima" in resposta.json()["detail"]


def test_http_vaga_volta_apos_erro_de_validacao(cliente: TestClient) -> None:
    semaforo = asyncio.Semaphore(1)
    app.state.ml_semaphore = semaforo

    assert cliente.post(ROTA, json={"features_x": ["fator_inexistente"]}).status_code == 422
    assert not semaforo.locked()


def test_http_vaga_volta_apos_excecao_no_servico(cliente: TestClient) -> None:
    semaforo = asyncio.Semaphore(1)
    app.state.ml_semaphore = semaforo

    assert cliente.post(ROTA, json={}).status_code == 500
    assert not semaforo.locked()

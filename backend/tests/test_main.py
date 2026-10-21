import pytest
from fastapi.testclient import TestClient
from threadpoolctl import threadpool_info

from novos_fatores_violencia.main import app, calcular_workers_ml


@pytest.mark.parametrize(
    ("configurado", "cpus", "esperado"),
    [
        (None, 1, 1),
        (None, 2, 1),
        (None, 3, 2),
        (None, 20, 4),
        (8, 2, 8),
    ],
)
def test_calcular_workers_ml(configurado: int | None, cpus: int, esperado: int) -> None:
    assert calcular_workers_ml(configurado, cpus) == esperado


def test_workers_do_pool_usam_uma_thread_de_blas() -> None:
    with TestClient(app):
        bibliotecas = app.state.process_pool.submit(threadpool_info).result(timeout=120)

    assert bibliotecas, "nenhuma biblioteca de BLAS/OpenMP carregada no worker"
    assert {b["num_threads"] for b in bibliotecas} == {1}

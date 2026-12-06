import pytest
from auxiliares import SessaoFalsa
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from threadpoolctl import threadpool_info

from novos_fatores_violencia.core.process_pool import calcular_workers_ml, obter_pool
from novos_fatores_violencia.main import SWAGGER_UI_DIST, app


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
    # Com `with`: o lifespan cria o pool (forkserver + initializer limitar_threads_blas)
    with TestClient(app):
        bibliotecas = obter_pool().submit(threadpool_info).result(timeout=120)

    assert bibliotecas, "nenhuma biblioteca de BLAS/OpenMP carregada no worker"
    assert {b["num_threads"] for b in bibliotecas} == {1}


def test_docs_usa_assets_do_swagger_com_versao_fixa() -> None:
    resposta = TestClient(app).get("/api/docs")

    assert resposta.status_code == 200
    assert f"{SWAGGER_UI_DIST}/swagger-ui-bundle.js" in resposta.text
    assert "/api/openapi.json" in resposta.text
    assert "fastapi.tiangolo.com" not in resposta.text  # favicon externo bloqueado pela CSP


def test_health_confere_o_banco(sessao_falsa: SessaoFalsa) -> None:
    resposta = TestClient(app).get("/api/health")

    assert resposta.status_code == 200
    assert resposta.json()["banco"] == "ok"
    assert sessao_falsa.sqls() == ["SELECT 1"]


def test_health_sem_banco_responde_503(sessao_falsa: SessaoFalsa) -> None:
    sessao_falsa.falhar("SELECT 1", OperationalError("SELECT 1", {}, Exception("recusada")))

    resposta = TestClient(app).get("/api/health")

    assert resposta.status_code == 503
    assert resposta.json() == {"detail": "Banco de dados indisponível."}

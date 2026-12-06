"""Rotas de leitura da PCA e dos anos, com o serviço trocado por um falso."""

from collections.abc import Iterator
from datetime import UTC, datetime

import polars as pl
import pytest
from fastapi.testclient import TestClient

from novos_fatores_violencia.api.dependencias import get_pca_repo
from novos_fatores_violencia.main import app

AJUSTES = pl.DataFrame(
    {
        "cod_ajuste": ["legado_2010", "pca_2010"],
        "ano_dados": [2010, 2010],
        "origem": ["legado", "recalculado"],
        "ajuste_base": [None, None],
        "pop_minima": [100_000, 100_000],
        "n_amostra": [282, 282],
        "eh_padrao": [True, False],
        "versao_sklearn": [None, "1.9.0"],
        "descricao": ["TCC", "pipeline"],
        "criado_em": [datetime(2026, 12, 6, tzinfo=UTC)] * 2,
    }
)


class RepoPCAFalso:
    async def listar_ajustes(self) -> pl.DataFrame:
        return AJUSTES

    async def fatores_do_ajuste(self, cod_ajuste: str) -> pl.DataFrame:
        return pl.DataFrame(
            {
                "cod_fator": ["fator_emprego"],
                "nome_fator": ["Emprego"],
                "autovalor": [1.0042],
                "variancia_explicada": [0.5021],
                "sinal_invertido": [False],
            }
        )

    async def cargas_do_ajuste(self, cod_ajuste: str) -> pl.DataFrame:
        return pl.DataFrame(
            {
                "cod_fator": ["fator_emprego"],
                "cod_indicador": ["pop_econ_ativa"],
                "nome_indicador": ["PEA"],
                "coeficiente": [0.7071],
                "carga_fatorial": [0.7086],
                "media": [1.0],
                "desvio": [2.0],
            }
        )

    async def anos_disponiveis(self) -> pl.DataFrame:
        return pl.DataFrame(
            {
                "ano": [2010, 2022],
                "n_indicadores": [42, 1],
                "tem_y": [True, True],
                "ajustes": [["legado_2010", "pca_2010"], []],
                "ajuste_padrao": ["legado_2010", None],
            },
            schema_overrides={"ajustes": pl.List(pl.String)},
        )


@pytest.fixture
def cliente() -> Iterator[TestClient]:
    app.dependency_overrides[get_pca_repo] = lambda: RepoPCAFalso()
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_lista_os_ajustes(cliente: TestClient) -> None:
    resposta = cliente.get("/api/pca/ajustes")

    assert resposta.status_code == 200
    assert [a["cod_ajuste"] for a in resposta.json()["dados"]] == ["legado_2010", "pca_2010"]


def test_detalha_um_ajuste_com_fatores_e_cargas(cliente: TestClient) -> None:
    resposta = cliente.get("/api/pca/ajustes/pca_2010")

    assert resposta.status_code == 200
    dados = resposta.json()["dados"]
    assert dados["ajuste"]["origem"] == "recalculado"
    assert dados["fatores"][0]["variancia_explicada"] == pytest.approx(0.5021)
    assert dados["cargas"][0]["cod_indicador"] == "pop_econ_ativa"


def test_ajuste_inexistente_responde_404(cliente: TestClient) -> None:
    assert cliente.get("/api/pca/ajustes/pca_1999").status_code == 404


def test_nome_de_ajuste_invalido_responde_422(cliente: TestClient) -> None:
    assert cliente.get("/api/pca/ajustes/PCA-2010").status_code == 422


def test_anos_disponiveis_mostram_2022_sem_ajuste(cliente: TestClient) -> None:
    resposta = cliente.get("/api/meta/anos")

    assert resposta.status_code == 200
    anos = {a["ano"]: a for a in resposta.json()["dados"]}
    assert anos[2010]["ajuste_padrao"] == "legado_2010"
    assert anos[2022] == {
        "ano": 2022,
        "n_indicadores": 1,
        "tem_y": True,
        "ajustes": [],
        "ajuste_padrao": None,
    }

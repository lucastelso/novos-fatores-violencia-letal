from collections.abc import Iterator
from typing import Any

import polars as pl
import pytest
from fastapi.testclient import TestClient

from novos_fatores_violencia.api.dependencias import get_indicadores_repo
from novos_fatores_violencia.main import app


class RepoFalso:
    """Substitui IndicadoresBase: devolve DataFrames fixos e registra as chamadas."""

    def __init__(self) -> None:
        self.chamadas: dict[str, dict[str, Any]] = {}

    async def listar_dim_indicadores(self) -> pl.DataFrame:
        return pl.DataFrame(
            {
                "cod_indicador": ["gini"],
                "nome_indicador": ["Índice de Gini"],
                "explicacao_indicador": [None],
                "fonte_indicador": ["IBGE/PNUD"],
            }
        )

    async def agregar_indicador(self, **kwargs: Any) -> pl.DataFrame:
        self.chamadas["agregar_indicador"] = kwargs
        linha: dict[str, Any] = {"unidade": "Salvador", "uf": "BA", "cod_ibge": 2927408}
        if kwargs["unidade_agrupamento"] != "municipio":
            linha = {"unidade": "BA"}  # agregados não têm uf nem cod_ibge
        return pl.DataFrame(
            [{**linha, "cod_indicador": "gini", "nome_indicador": "Índice de Gini",
              "valor_agregado": 0.63}]
        )

    async def comparar_indicadores(self, **kwargs: Any) -> pl.DataFrame:
        self.chamadas["comparar_indicadores"] = kwargs
        return pl.DataFrame(
            {"unidade": ["Salvador - BA"], "valor_indicador_1": [60.1], "valor_indicador_2": [9.8]}
        )

    async def mapa_indicador(self, **kwargs: Any) -> pl.DataFrame:
        self.chamadas["mapa_indicador"] = kwargs
        return pl.DataFrame(
            {
                "cod_ibge": [2927408, 1200013],
                "valor": [60.1, 12.0],
                "populacao": [2_675_656.0, None],
            }
        )

    async def estatisticas_indicador(self, **kwargs: Any) -> pl.DataFrame:
        self.chamadas["estatisticas_indicador"] = kwargs
        return pl.DataFrame({"unidade": ["BA"], "nome_indicador": ["Taxa"], "mediana": [40.0]})


@pytest.fixture
def repo() -> RepoFalso:
    return RepoFalso()


@pytest.fixture
def cliente(repo: RepoFalso) -> Iterator[TestClient]:
    app.dependency_overrides[get_indicadores_repo] = lambda: repo
    # Sem `with`: o lifespan (ProcessPool) não é necessário nestas rotas
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_lista_indicadores_aceita_metadados_nulos(cliente: TestClient) -> None:
    resposta = cliente.get("/api/dashboard/lista-indicadores")

    assert resposta.status_code == 200
    assert resposta.json()["dados"][0]["explicacao_indicador"] is None


@pytest.mark.parametrize("unidade", ["municipio", "uf", "regiao"])
def test_agregar_indicador_em_todas_as_unidades(cliente: TestClient, unidade: str) -> None:
    # Regressão: uf e regiao respondiam 500 (schema exigia uf e cod_ibge)
    resposta = cliente.get(
        "/api/dashboard/agregar-indicador", params={"unidade_agrupamento": unidade}
    )

    assert resposta.status_code == 200
    assert resposta.json()["dados"][0]["valor_agregado"] == 0.63


def test_comparar_indicadores_no_caminho_padrao(cliente: TestClient, repo: RepoFalso) -> None:
    # Regressão: sem normalização o serviço devolvia o DataFrame cru e a rota respondia 500
    resposta = cliente.get(
        "/api/dashboard/comparar-indicadores",
        params={"indicador1": "taxa_violencia", "indicador2": "gini"},
    )

    assert resposta.status_code == 200
    assert resposta.json()["dados"] == [
        {"unidade": "Salvador - BA", "valor_indicador_1": 60.1, "valor_indicador_2": 9.8}
    ]
    assert repo.chamadas["comparar_indicadores"]["unidade_agrupamento"] == "municipio"
    assert repo.chamadas["comparar_indicadores"]["pop_minima"] == 100_000
    assert repo.chamadas["comparar_indicadores"]["normalizacao"] == "nenhuma"


def test_comparar_indicadores_repassa_pop_minima_e_normalizacao(
    cliente: TestClient, repo: RepoFalso
) -> None:
    resposta = cliente.get(
        "/api/dashboard/comparar-indicadores",
        params={
            "indicador1": "gini",
            "indicador2": "theil",
            "pop_minima": 500_000,
            "normalizacao": "zscore",
        },
    )

    assert resposta.status_code == 200
    assert repo.chamadas["comparar_indicadores"]["pop_minima"] == 500_000
    assert repo.chamadas["comparar_indicadores"]["normalizacao"] == "zscore"


def test_estatisticas_usa_indicador_existente_por_padrao(
    cliente: TestClient, repo: RepoFalso
) -> None:
    # Regressão: o padrão era taxa_violencia_letal, código que não existe em dim_indicadores
    resposta = cliente.get("/api/dashboard/estatisticas-indicador")

    assert resposta.status_code == 200
    assert repo.chamadas["estatisticas_indicador"] == {
        "indicador": "taxa_mvi", "unidade_agrupamento": "uf", "ano": 2010
    }


@pytest.mark.parametrize(
    ("rota", "params"),
    [
        ("/api/dashboard/agregar-indicador", {"unidade_agrupamento": "bairro"}),
        ("/api/dashboard/agregar-indicador", {"ano": 1990}),
        ("/api/dashboard/agregar-indicador", {"pop_minima": -1}),
        ("/api/dashboard/estatisticas-indicador", {"unidade_agrupamento": "municipio"}),
        (
            "/api/dashboard/comparar-indicadores",
            {"indicador1": "gini", "indicador2": "theil", "normalizacao": "boxcox"},
        ),
        ("/api/dashboard/comparar-indicadores", {"indicador1": "x" * 51, "indicador2": "gini"}),
    ],
)
def test_parametros_invalidos_respondem_422(
    cliente: TestClient, rota: str, params: dict[str, Any]
) -> None:
    assert cliente.get(rota, params=params).status_code == 422


def test_erro_inesperado_nao_vaza_detalhes(repo: RepoFalso) -> None:
    async def falha(**kwargs: Any) -> pl.DataFrame:
        raise RuntimeError("senha=segredo no host interno")

    repo.agregar_indicador = falha  # type: ignore[method-assign]
    app.dependency_overrides[get_indicadores_repo] = lambda: repo
    try:
        resposta = TestClient(app, raise_server_exceptions=False).get(
            "/api/dashboard/agregar-indicador"
        )
    finally:
        app.dependency_overrides.clear()

    assert resposta.status_code == 500
    assert "segredo" not in resposta.text


def test_consulta_repetida_vem_do_cache(cliente: TestClient, repo: RepoFalso) -> None:
    params = {"unidade_agrupamento": "uf", "ano": 2010}
    assert cliente.get("/api/dashboard/agregar-indicador", params=params).status_code == 200
    repo.chamadas.clear()

    resposta = cliente.get("/api/dashboard/agregar-indicador", params=params)

    assert resposta.status_code == 200
    assert "agregar_indicador" not in repo.chamadas  # o repositório não foi chamado de novo
    assert cliente.get(
        "/api/dashboard/agregar-indicador", params={**params, "ano": 2022}
    ).status_code == 200
    assert repo.chamadas["agregar_indicador"]["ano"] == 2022  # outro parâmetro, outra chave


def test_mapa_indicador_devolve_codigo_valor_e_populacao(
    cliente: TestClient, repo: RepoFalso
) -> None:
    resposta = cliente.get(
        "/api/dashboard/mapa-indicador", params={"indicador": "gini", "ano": 2010}
    )

    assert resposta.status_code == 200
    assert resposta.json()["dados"] == [
        {"cod_ibge": 2927408, "valor": 60.1, "populacao": 2675656.0},
        {"cod_ibge": 1200013, "valor": 12.0, "populacao": None},
    ]
    assert repo.chamadas["mapa_indicador"] == {"indicador": "gini", "ano": 2010}


def test_mapa_indicador_padrao_e_a_taxa_e_valida_o_ano(
    cliente: TestClient, repo: RepoFalso
) -> None:
    assert cliente.get("/api/dashboard/mapa-indicador").status_code == 200
    assert repo.chamadas["mapa_indicador"] == {"indicador": "taxa_mvi", "ano": 2010}
    assert cliente.get("/api/dashboard/mapa-indicador", params={"ano": 1990}).status_code == 422

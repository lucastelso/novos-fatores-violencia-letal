"""
Fixtures globais.

Garantias aplicadas a TODOS os testes (fixtures autouse):
- nenhum acesso a banco: AsyncSessionLocal e get_db levantam erro, a menos que o
  teste peça a fixture sessao_falsa (ou troque o repositório por um falso);
- caches em memória zerados entre os testes.

Ao criar um módulo que abre sessão por conta própria (sem Depends(get_db)), acrescente-o
a MODULOS_COM_SESSAO. Ao criar um cache em memória, zere-o em _limpar_estado_em_memoria.
"""

import os
from collections.abc import AsyncIterator, Iterator
from pathlib import Path
from typing import Any

import polars as pl
import pytest

# Settings() é instanciado no import do pacote. Valores fictícios, com um host que não
# resolve: nenhum teste conecta no banco (ver _isolar_banco).
for _variavel, _valor in {
    "POSTGRES_USER": "teste",
    "POSTGRES_PASSWORD": "teste",
    "POSTGRES_DB": "teste",
    "DB_HOST": "banco-de-teste.invalid",
    "DB_PORT": "5432",
    # O lifespan dos testes de API não carrega o Julia (só os testes do multinível)
    "AQUECER_JULIA": "false",
}.items():
    os.environ[_variavel] = _valor

from auxiliares import BancoBloqueado, SessaoFalsa  # noqa: E402

from novos_fatores_violencia.api.cache_respostas import CACHES  # noqa: E402
from novos_fatores_violencia.core import database  # noqa: E402
from novos_fatores_violencia.main import app  # noqa: E402

DADOS_LEGADO = (
    Path(__file__).resolve().parents[1] / "src" / "novos_fatores_violencia" / "dados_legado"
)

# Módulos que abrem sessão por conta própria (sem o Depends(get_db))
MODULOS_COM_SESSAO = (database,)


async def _get_db_bloqueado() -> AsyncIterator[Any]:
    raise RuntimeError("Banco de dados bloqueado nos testes.")
    yield


@pytest.fixture(autouse=True)
def _isolar_banco(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    for modulo in MODULOS_COM_SESSAO:
        monkeypatch.setattr(modulo, "AsyncSessionLocal", BancoBloqueado())
    app.dependency_overrides[database.get_db] = _get_db_bloqueado
    yield
    app.dependency_overrides.pop(database.get_db, None)


@pytest.fixture(autouse=True)
def _limpar_estado_em_memoria() -> Iterator[None]:
    # Zere aqui os caches em memória, para um teste nunca depender do anterior
    for cache in CACHES:
        cache.limpar()
    yield
    for cache in CACHES:
        cache.limpar()


@pytest.fixture
def sessao_falsa(monkeypatch: pytest.MonkeyPatch) -> SessaoFalsa:
    """Sessão de banco falsa para os serviços e para o Depends(get_db)."""
    sessao = SessaoFalsa()
    for modulo in MODULOS_COM_SESSAO:
        monkeypatch.setattr(modulo, "AsyncSessionLocal", sessao)

    async def _get_db_falso() -> AsyncIterator[SessaoFalsa]:
        yield sessao

    app.dependency_overrides[database.get_db] = _get_db_falso
    return sessao


@pytest.fixture(scope="session")
def fatores_2010() -> pl.DataFrame:
    """
    Os 282 municípios do estudo de 2010 no formato de consolidado_modelagem:
    taxa_violencia e os cinco fatores da PCA em float64, com o código IBGE
    como rótulo.
    """
    return (
        pl.read_parquet(DADOS_LEGADO / "fatores_pca.parquet")
        .rename(str.lower)
        .with_columns(
            pl.col(pl.Float32).cast(pl.Float64),
            pl.col("cod").cast(pl.String).alias("nome_municipio"),
        )
    )


@pytest.fixture(scope="session")
def centroides_ibge() -> pl.DataFrame:
    """Centroides municipais do IBGE versionados (cod_ibge Int32, latitude, longitude)."""
    return pl.read_parquet(
        DADOS_LEGADO / "centroides_municipios_ibge.parquet",
        columns=["cod_ibge", "latitude", "longitude"],
    )


@pytest.fixture(scope="session")
def fatores_2010_com_centroides(
    fatores_2010: pl.DataFrame, centroides_ibge: pl.DataFrame
) -> pl.DataFrame:
    """`fatores_2010` com latitude e longitude, como `get_fatores(get_coordenadas=True)`."""
    return fatores_2010.join(
        centroides_ibge.rename({"cod_ibge": "_cod"}),
        left_on=pl.col("cod").cast(pl.Int32),
        right_on="_cod",
        how="left",
        maintain_order="left",
    ).drop("_cod", strict=False)


@pytest.fixture(scope="session")
def amostra_bruta_2010() -> Any:
    """
    Os 282 municípios de 2010 pela regra da amostra do serviço, com as variáveis brutas
    de todas as especificações da PCA, `taxa_mvi`, nome e UF (montados dos parquets).
    """
    from novos_fatores_violencia.etl.fontes import ler_fonte
    from novos_fatores_violencia.machine_learning.temas_pca import (
        ESPECIFICACOES,
        POP_MINIMA_PADRAO,
    )
    from novos_fatores_violencia.services.pca_service import selecionar_amostra

    colunas = list(dict.fromkeys(v for e in ESPECIFICACOES.values() for v in e.variaveis()))
    censo = ler_fonte("censo_2010")
    mvi = ler_fonte("taxas_mvi").fatos.filter(pl.col("ano_referencia") == 2010)
    larga = (
        pl.concat([censo.fatos, mvi])
        .pivot(on="cod_indicador", index="cod_ibge", values="valor_indicador")
        .join(censo.municipios.drop("regiao"), on="cod_ibge")
    )
    return selecionar_amostra(larga, POP_MINIMA_PADRAO, colunas)

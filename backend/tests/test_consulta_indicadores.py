from typing import Any, cast

import polars as pl
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from novos_fatores_violencia.core.erros_http import EntradaInvalida
from novos_fatores_violencia.services.consulta_indicadores import IndicadoresBase


def repo_sem_banco(resultado: pl.DataFrame, monkeypatch: pytest.MonkeyPatch) -> IndicadoresBase:
    """IndicadoresBase cujo fetch_as_polars devolve `resultado` sem tocar no banco."""
    repo = IndicadoresBase(cast(AsyncSession, None))

    async def fetch_falso(query_sql: str, params: dict[str, Any] | None = None) -> pl.DataFrame:
        if "FROM dim_indicadores WHERE" in query_sql:  # validação: todos os códigos existem
            return pl.DataFrame({"cod_indicador": (params or {})["codigos"]})
        return resultado

    monkeypatch.setattr(repo, "fetch_as_polars", fetch_falso)
    return repo


@pytest.mark.asyncio
async def test_get_fatores_devolve_dataframe(monkeypatch: pytest.MonkeyPatch) -> None:
    # Regressão: devolvia dict e LinearModelService quebrava em .is_empty()
    fatores = pl.DataFrame({"taxa_violencia": [31.6], "fator_emprego": [0.1]})

    resultado = await repo_sem_banco(fatores, monkeypatch).get_fatores(2010)

    assert isinstance(resultado, pl.DataFrame)
    assert resultado.equals(fatores)


@pytest.mark.asyncio
async def test_get_fatores_usa_o_ajuste_padrao_ou_o_pedido(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = IndicadoresBase(cast(AsyncSession, None))
    chamadas: list[tuple[str, dict[str, Any]]] = []

    async def fetch_falso(query_sql: str, params: dict[str, Any] | None = None) -> pl.DataFrame:
        chamadas.append((query_sql, params or {}))
        return pl.DataFrame()

    monkeypatch.setattr(repo, "fetch_as_polars", fetch_falso)
    await repo.get_fatores(2010)
    await repo.get_fatores(2022, ajuste_pca="pca_2022_proj2010")

    (sql_padrao, params_padrao), (sql_pedido, params_pedido) = chamadas
    assert "a.eh_padrao" in sql_padrao
    assert params_padrao == {"ano": 2010}
    assert "a.cod_ajuste = :ajuste" in sql_pedido
    assert params_pedido == {"ano": 2022, "ajuste": "pca_2022_proj2010"}


@pytest.mark.asyncio
async def test_comparar_indicadores_com_zscore(monkeypatch: pytest.MonkeyPatch) -> None:
    valores = pl.DataFrame(
        {
            "unidade": ["A", "B", "C"],
            "valor_indicador_1": [1.0, 2.0, 3.0],
            "valor_indicador_2": [10.0, 20.0, 30.0],
        }
    )

    resultado = await repo_sem_banco(valores, monkeypatch).comparar_indicadores(
        "taxa_violencia", "gini", normalizacao="zscore"
    )

    assert resultado["valor_indicador_1"].to_list() == pytest.approx([-1.0, 0.0, 1.0])
    assert resultado["valor_indicador_2"].to_list() == pytest.approx([-1.0, 0.0, 1.0])


@pytest.mark.asyncio
async def test_unidade_fora_da_lista_branca_e_rejeitada(monkeypatch: pytest.MonkeyPatch) -> None:
    # A unidade entra em f-string no SQL; só nomes da lista branca podem passar
    repo = repo_sem_banco(pl.DataFrame(), monkeypatch)

    with pytest.raises(ValueError, match="Unidade Inválida"):
        await repo.agregar_indicador(unidade_agrupamento="uf; DROP TABLE x")  # type: ignore[arg-type]


@pytest.mark.asyncio
async def test_mapa_consulta_um_indicador_por_parametro(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = IndicadoresBase(cast(AsyncSession, None))
    consultas: list[tuple[str, dict[str, Any]]] = []
    linhas = pl.DataFrame({"cod_ibge": [2927408], "valor": [60.1], "populacao": [2_675_656.0]})

    async def fetch_falso(query_sql: str, params: dict[str, Any] | None = None) -> pl.DataFrame:
        consultas.append((query_sql, dict(params or {})))
        if "FROM dim_indicadores WHERE" in query_sql:
            return pl.DataFrame({"cod_indicador": (params or {})["codigos"]})
        return linhas

    monkeypatch.setattr(repo, "fetch_as_polars", fetch_falso)

    resultado = await repo.mapa_indicador("taxa_mvi; DROP TABLE x", 2010)

    # O código vai como parâmetro (validado antes contra dim_indicadores), nunca no texto
    sql, params = consultas[-1]
    assert params == {"indicador": "taxa_mvi; DROP TABLE x", "ano": 2010}
    assert "DROP" not in sql
    assert resultado.columns == ["cod_ibge", "valor", "populacao"]


@pytest.mark.asyncio
async def test_mapa_recusa_indicador_desconhecido(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = IndicadoresBase(cast(AsyncSession, None))

    async def fetch_falso(query_sql: str, params: dict[str, Any] | None = None) -> pl.DataFrame:
        assert "FROM dim_indicadores" in query_sql
        return pl.DataFrame({"cod_indicador": []}, schema={"cod_indicador": pl.String})

    monkeypatch.setattr(repo, "fetch_as_polars", fetch_falso)

    with pytest.raises(EntradaInvalida, match="Indicador desconhecido: nao_existe"):
        await repo.mapa_indicador("nao_existe")


@pytest.mark.asyncio
async def test_comparar_recusa_indicador_desconhecido(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = IndicadoresBase(cast(AsyncSession, None))

    async def fetch_falso(query_sql: str, params: dict[str, Any] | None = None) -> pl.DataFrame:
        assert "FROM dim_indicadores" in query_sql  # nada além da validação é consultado
        return pl.DataFrame({"cod_indicador": ["gini"]})

    monkeypatch.setattr(repo, "fetch_as_polars", fetch_falso)

    with pytest.raises(EntradaInvalida, match="Indicador desconhecido: nao_existe"):
        await repo.comparar_indicadores("gini", "nao_existe")

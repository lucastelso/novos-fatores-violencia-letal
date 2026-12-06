"""
PCA temática recalculada contra o TCC (roadmap 3.2), sem banco.

A amostra sai dos parquets versionados pela mesma regra do serviço; as referências são
os escores do TCC (`dados_legado/fatores_pca.parquet`, float32) e as Tabelas 5
(variância explicada) e 6 (pesos) do ESTUDO_2010.pdf.
"""

from typing import Any

import numpy as np
import polars as pl
import pytest

from novos_fatores_violencia.etl.fontes import ler_fonte
from novos_fatores_violencia.machine_learning.pca_extractor import ExtratorPCATematico
from novos_fatores_violencia.machine_learning.temas_pca import (
    ANCORAS_SINAL,
    POP_MINIMA_PADRAO,
    TEMAS_PCA,
    cod_fator,
    variaveis_pca,
)
from novos_fatores_violencia.services.pca_service import (
    AmostraPCA,
    selecionar_amostra,
    temas_como_listas,
)
from novos_fatores_violencia.workers.pca_workers import worker_ajustar_pca, worker_projetar_pca

# Tabela 5: variância explicada (%) por fator
TABELA_5 = {
    "populacao": 99.99,
    "educacao": 84.10,
    "infraestrutura": 66.86,
    "pobreza_desigualdade": 68.73,
    "emprego": 50.21,
}

# Tabela 6: pesos, já com a orientação do estudo (Infraestrutura e Emprego invertidos)
TABELA_6 = {
    "pop_total_residente": 0.707,
    "pop_urbana_residente": 0.707,
    "ens_fund_25_anos_ou_mais": 0.620,
    "ens_medio_25_anos_ou_mais": 0.589,
    "analfabetismo_15_anos": -0.518,
    "pop_agua_encanada": 0.487,
    "energia_eletrica": 0.421,
    "coleta_lixo": 0.406,
    "rede_esgoto": 0.400,
    "agua_esgotamento_inadequados": -0.511,
    "prop_pobres": 0.470,
    "prop_vulneraveis_pobreza": 0.465,
    "prop_extrem_pobres": 0.444,
    "theil": 0.299,
    "gini": 0.286,
    "renda_percapita_5_mais_pobre": -0.441,
    "pop_econ_ativa": 0.707,
    "taxa_desocup_18_mais": -0.707,
}


@pytest.fixture(scope="module")
def amostra_2010() -> AmostraPCA:
    censo = ler_fonte("censo_2010").fatos
    mvi = ler_fonte("taxas_mvi").fatos.filter(pl.col("ano_referencia") == 2010)
    larga = pl.concat([censo, mvi]).pivot(
        on="cod_indicador", index="cod_ibge", values="valor_indicador"
    )
    return selecionar_amostra(larga, POP_MINIMA_PADRAO, variaveis_pca())


@pytest.fixture(scope="module")
def ajuste_2010(amostra_2010: AmostraPCA) -> dict[str, Any]:
    X = amostra_2010.dados.select(variaveis_pca()).to_numpy()
    return worker_ajustar_pca(X, variaveis_pca(), temas_como_listas(), dict(ANCORAS_SINAL))


def _artefatos(ajuste: dict[str, Any]) -> dict[str, dict[str, list[float]]]:
    return {
        t["tema"]: {campo: t[campo] for campo in ("coeficientes", "medias", "desvios")}
        for t in ajuste["temas"]
    }


def test_amostra_de_2010_sao_os_282_do_estudo(
    amostra_2010: AmostraPCA, fatores_2010: pl.DataFrame
) -> None:
    assert amostra_2010.n_pop_minima == 283
    assert amostra_2010.n_sem_y == 1  # Moji das Cruzes (ESTADO §3.4)
    assert amostra_2010.n_x_incompleto == 0
    codigos = amostra_2010.dados.get_column("cod_ibge").cast(pl.Int64).sort().to_list()
    assert codigos == fatores_2010.get_column("cod").sort().to_list()


def test_escores_reproduzem_os_do_tcc(
    amostra_2010: AmostraPCA, ajuste_2010: dict[str, Any], fatores_2010: pl.DataFrame
) -> None:
    recalculados = pl.DataFrame(
        ajuste_2010["escores"], schema=[cod_fator(t) for t in TEMAS_PCA], orient="row"
    ).with_columns(amostra_2010.dados.get_column("cod_ibge").cast(pl.Int64).alias("cod"))
    juntos = recalculados.join(fatores_2010, on="cod", suffix="_tcc")

    assert juntos.height == 282
    for tema in TEMAS_PCA:
        coluna = cod_fator(tema)
        novo, tcc = juntos[coluna].to_numpy(), juntos[f"{coluna}_tcc"].to_numpy()
        # O TCC partiu de dados float32 (o scikit-learn preserva float32) e gravou os
        # escores em float32: no fator Emprego, cujos escores chegam a 9,6, o maior |Δ| é
        # 6,5e-5 (erro relativo de 7e-6); nos demais, cerca de 1e-6
        assert np.abs(novo - tcc).max() < 2e-4, coluna
        assert np.corrcoef(novo, tcc)[0, 1] > 1 - 1e-9, coluna


def test_variancia_explicada_da_tabela_5(ajuste_2010: dict[str, Any]) -> None:
    for tema in ajuste_2010["temas"]:
        percentual = tema["variancia_explicada"] * 100
        assert percentual == pytest.approx(TABELA_5[tema["tema"]], abs=0.005)
        assert tema["autovalor"] == pytest.approx(
            tema["variancia_explicada"] * len(tema["variaveis"])
        )


def test_pesos_da_tabela_6(ajuste_2010: dict[str, Any]) -> None:
    for tema in ajuste_2010["temas"]:
        for variavel, coeficiente in zip(tema["variaveis"], tema["coeficientes"], strict=True):
            assert coeficiente == pytest.approx(TABELA_6[variavel], abs=5e-4), variavel


def test_projetar_nos_proprios_artefatos_reproduz_o_ajuste(
    amostra_2010: AmostraPCA, ajuste_2010: dict[str, Any]
) -> None:
    artefatos = _artefatos(ajuste_2010)
    X = amostra_2010.dados.select(variaveis_pca()).to_numpy()

    projetados = worker_projetar_pca(X, variaveis_pca(), temas_como_listas(), artefatos)

    np.testing.assert_allclose(projetados, ajuste_2010["escores"], atol=1e-10)


def test_projecao_com_ausente_anula_so_o_tema_afetado(
    amostra_2010: AmostraPCA, ajuste_2010: dict[str, Any]
) -> None:
    artefatos = _artefatos(ajuste_2010)
    X = amostra_2010.dados.select(variaveis_pca()).to_numpy().copy()
    X[0, variaveis_pca().index("gini")] = np.nan

    projetados = worker_projetar_pca(X, variaveis_pca(), temas_como_listas(), artefatos)

    temas = list(TEMAS_PCA)
    assert np.isnan(projetados[0, temas.index("pobreza_desigualdade")])
    assert np.isfinite(np.delete(projetados[0], temas.index("pobreza_desigualdade"))).all()


def test_ancora_fixa_o_sinal_do_fator() -> None:
    # a e b negativamente correlacionadas: o sinal do componente é arbitrário
    rng = np.random.default_rng(7)
    a = rng.normal(size=200)
    dados = pl.DataFrame({"id": range(200), "a": a, "b": -a + rng.normal(scale=0.3, size=200)})

    com_a = ExtratorPCATematico({"t": ["a", "b"]}, {"t": "a"}, id_col="id").fit(dados)
    com_b = ExtratorPCATematico({"t": ["a", "b"]}, {"t": "b"}, id_col="id").fit(dados)

    assert com_a.loadings_["fator_t"]["a"] > 0
    assert com_b.loadings_["fator_t"]["b"] > 0
    np.testing.assert_allclose(
        com_a.transform(dados)["fator_t"].to_numpy(),
        -com_b.transform(dados)["fator_t"].to_numpy(),
    )


def test_ancora_fora_do_tema_e_erro() -> None:
    dados = pl.DataFrame({"id": [1, 2, 3], "a": [1.0, 2.0, 3.0], "b": [3.0, 1.0, 2.0]})

    with pytest.raises(KeyError, match="Âncora"):
        ExtratorPCATematico({"t": ["a", "b"]}, {"t": "c"}, id_col="id").fit(dados)


def test_selecao_conta_quem_fica_de_fora() -> None:
    larga = pl.DataFrame(
        {
            "cod_ibge": [1, 2, 3, 4],
            "pop_total_residente": [200_000.0, 150_000.0, 120_000.0, 50_000.0],
            "taxa_mvi": [10.0, None, 30.0, 40.0],
            "gini": [0.5, 0.6, None, 0.4],
        }
    )

    amostra = selecionar_amostra(larga, 100_000, ["gini"])

    assert amostra.dados.get_column("cod_ibge").to_list() == [1]
    assert (amostra.n_pop_minima, amostra.n_sem_y, amostra.n_x_incompleto) == (3, 1, 1)


def test_cli_nomeia_o_ajuste_e_valida_o_nome() -> None:
    from novos_fatores_violencia.etl.gerar_fatores import _argumentos, cod_padrao

    assert cod_padrao(2010, None) == "pca_2010"
    assert cod_padrao(2022, 2010) == "pca_2022_proj2010"
    args = _argumentos(["--ano", "2022", "--projetar-com", "pca_2010", "--padrao"])
    assert (args.ano, args.projetar_com, args.padrao, args.pop_minima) == (
        2022,
        "pca_2010",
        True,
        POP_MINIMA_PADRAO,
    )
    with pytest.raises(SystemExit):
        _argumentos(["--ano", "2010", "--cod", "Nome Inválido"])


def test_escores_viram_linhas_do_consolidado(
    amostra_2010: AmostraPCA, ajuste_2010: dict[str, Any]
) -> None:
    from novos_fatores_violencia.etl.gerar_fatores import TIPOS_ESCORES, tabela_escores

    dados = amostra_2010.dados.with_columns(
        pl.int_range(pl.len(), dtype=pl.Int32).alias("id_dim_municipio")
    )
    linhas = tabela_escores(AmostraPCA(dados, 283, 1, 0), ajuste_2010["escores"])

    assert linhas.columns == list(TIPOS_ESCORES)
    assert linhas.height == 282
    assert linhas.get_column("taxa_violencia").to_list() == dados.get_column("taxa_mvi").to_list()
    np.testing.assert_array_equal(
        linhas.get_column("fator_emprego").to_numpy(), ajuste_2010["escores"][:, -1]
    )

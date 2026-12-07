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
    ESPECIFICACOES,
    POP_MINIMA_PADRAO,
    TEMAS_PCA,
    cod_fator,
    obter_especificacao,
    variaveis_pca,
)
from novos_fatores_violencia.services.pca_service import (
    AmostraPCA,
    selecionar_amostra,
    temas_como_listas,
)
from novos_fatores_violencia.workers.pca_workers import (
    worker_ajustar_pca,
    worker_diagnostico_pca,
    worker_projetar_pca,
)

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

# Tabela 4: VIF das variáveis brutas, calculado sem intercepto (ver o worker)
TABELA_4 = {
    "pop_total_residente": 8324.28,
    "pop_urbana_residente": 6376.48,
    "energia_eletrica": 4283.77,
    "gini": 3849.12,
    "ens_fund_25_anos_ou_mais": 2227.32,
    "coleta_lixo": 1421.66,
    "pop_agua_encanada": 1148.04,
    "ens_medio_25_anos_ou_mais": 991.21,
    "theil": 914.43,
    "pop_econ_ativa": 829.25,
    "prop_pobres": 594.90,
    "prop_vulneraveis_pobreza": 631.51,
    "renda_percapita_5_mais_pobre": 119.23,
    "prop_extrem_pobres": 88.29,
    "taxa_desocup_18_mais": 32.56,
    "analfabetismo_15_anos": 28.47,
    "rede_esgoto": 11.67,
    "agua_esgotamento_inadequados": 8.15,
}

# Tabela 7: VIF dos fatores
TABELA_7 = {
    "fator_populacao": 3.005,
    "fator_educacao": 1.707,
    "fator_infraestrutura": 2.958,
    "fator_pobreza_desigualdade": 4.575,
    "fator_emprego": 3.233,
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


@pytest.fixture(scope="module")
def diagnostico_2010(amostra_2010: AmostraPCA, ajuste_2010: dict[str, Any]) -> dict[str, Any]:
    X = amostra_2010.dados.select(variaveis_pca()).to_numpy()
    fatores = [cod_fator(t) for t in TEMAS_PCA]
    return worker_diagnostico_pca(X, variaveis_pca(), ajuste_2010["escores"], fatores)


def test_vif_sem_constante_reproduz_a_tabela_4(diagnostico_2010: dict[str, Any]) -> None:
    assert diagnostico_2010["n"] == 282
    for linha in diagnostico_2010["vif_bruto"]:
        referencia = TABELA_4[linha["variavel"]]
        # A tabela tem 2 casas; no topo, a diferença de 0,01 vem do float32 do TCC
        assert linha["vif_sem_constante"] == pytest.approx(
            referencia, rel=1e-5, abs=0.006
        ), linha["variavel"]


def test_vif_centrado_e_bem_menor_nas_variaveis_de_media_alta(
    diagnostico_2010: dict[str, Any],
) -> None:
    vif = {linha["variavel"]: linha for linha in diagnostico_2010["vif_bruto"]}
    # Sem intercepto o VIF de gini e energia elétrica (médias altas, pouca variação) é
    # artefato; com intercepto, a colinearidade que sobra é a das populações
    assert vif["gini"]["vif"] < 100 < vif["gini"]["vif_sem_constante"]
    assert vif["energia_eletrica"]["vif"] < 10
    assert vif["pop_total_residente"]["vif"] > 1000
    assert all(linha["vif"] <= linha["vif_sem_constante"] for linha in vif.values())


def test_vif_dos_fatores_reproduz_a_tabela_7(diagnostico_2010: dict[str, Any]) -> None:
    for linha in diagnostico_2010["vif_fatores"]:
        assert linha["vif"] == pytest.approx(TABELA_7[linha["fator"]], abs=5e-4), linha["fator"]


def test_correlacoes_sao_simetricas_com_diagonal_unitaria(
    diagnostico_2010: dict[str, Any],
) -> None:
    for chave, nomes in (("correlacao_bruta", "variaveis"), ("correlacao_fatores", "fatores")):
        matriz = np.array(diagnostico_2010[chave])
        assert matriz.shape == (len(diagnostico_2010[nomes]),) * 2
        np.testing.assert_allclose(matriz, matriz.T)
        np.testing.assert_allclose(np.diag(matriz), 1.0)
    # Os dois indicadores de população são quase a mesma variável
    variaveis = diagnostico_2010["variaveis"]
    bruta = np.array(diagnostico_2010["correlacao_bruta"])
    i, j = variaveis.index("pop_total_residente"), variaveis.index("pop_urbana_residente")
    assert bruta[i, j] > 0.999


def test_diagnostico_exige_linhas_alinhadas() -> None:
    with pytest.raises(ValueError, match="mesmas linhas"):
        worker_diagnostico_pca(np.ones((10, 2)), ["a", "b"], np.ones((9, 1)), ["f"])


@pytest.fixture(scope="module")
def ajuste_2010_taxa_pea(amostra_2010: AmostraPCA) -> dict[str, Any]:
    espec = obter_especificacao("taxa_pea")
    X = amostra_2010.dados.select(espec.variaveis()).to_numpy()
    return worker_ajustar_pca(X, espec.variaveis(), espec.temas_como_listas(), dict(espec.ancoras))


def _tema(ajuste: dict[str, Any], tema: str) -> dict[str, Any]:
    return next(t for t in ajuste["temas"] if t["tema"] == tema)


def test_variante_taxa_pea_muda_so_o_fator_emprego(
    amostra_2010: AmostraPCA, ajuste_2010: dict[str, Any], ajuste_2010_taxa_pea: dict[str, Any]
) -> None:
    # Os outros 4 temas têm as mesmas variáveis: escores idênticos
    np.testing.assert_array_equal(
        ajuste_2010["escores"][:, :4], ajuste_2010_taxa_pea["escores"][:, :4]
    )
    emprego = _tema(ajuste_2010_taxa_pea, "emprego")
    assert emprego["variaveis"] == ["taxa_desocup_18_mais", "taxa_pea"]
    # Referência analítica: com 2 variáveis padronizadas, o 1º componente explica
    # (1 + |r|)/2, com pesos ±1/√2 (a âncora taxa_pea fica com o positivo)
    r = np.corrcoef(amostra_2010.dados["taxa_desocup_18_mais"], amostra_2010.dados["taxa_pea"])
    assert r[0, 1] == pytest.approx(-0.6888, abs=1e-4)
    assert emprego["variancia_explicada"] == pytest.approx((1 + abs(r[0, 1])) / 2, abs=1e-12)
    assert emprego["coeficientes"] == pytest.approx([-(0.5**0.5), 0.5**0.5], abs=1e-12)


def test_variante_taxa_pea_tira_o_tamanho_do_fator_emprego(
    ajuste_2010: dict[str, Any], ajuste_2010_taxa_pea: dict[str, Any]
) -> None:
    temas = list(TEMAS_PCA)
    pop, emp, pobreza = (temas.index(t) for t in ("populacao", "emprego", "pobreza_desigualdade"))
    tcc = np.corrcoef(ajuste_2010["escores"], rowvar=False)
    variante = np.corrcoef(ajuste_2010_taxa_pea["escores"], rowvar=False)

    # ESTADO §4.2: no TCC, Emprego carrega o tamanho do município (r = 0,695)
    assert tcc[pop, emp] == pytest.approx(0.695, abs=5e-4)
    assert variante[pop, emp] == pytest.approx(0.038, abs=5e-4)
    # A colinearidade migra para Pobreza e Desigualdade (registrado no ESTADO §4.2)
    assert tcc[pobreza, emp] == pytest.approx(-0.405, abs=5e-4)
    assert variante[pobreza, emp] == pytest.approx(-0.762, abs=5e-4)


def test_projecao_da_variante_reproduz_os_escores(
    amostra_2010: AmostraPCA, ajuste_2010_taxa_pea: dict[str, Any]
) -> None:
    espec = obter_especificacao("taxa_pea")
    X = amostra_2010.dados.select(espec.variaveis()).to_numpy()

    projetados = worker_projetar_pca(
        X, espec.variaveis(), espec.temas_como_listas(), _artefatos(ajuste_2010_taxa_pea)
    )

    np.testing.assert_allclose(projetados, ajuste_2010_taxa_pea["escores"], atol=1e-10)


def test_especificacoes_tem_os_mesmos_temas_e_tcc_e_a_original() -> None:
    assert obter_especificacao("tcc").temas == TEMAS_PCA
    assert obter_especificacao("tcc").ancoras == ANCORAS_SINAL
    assert all(list(e.temas) == list(TEMAS_PCA) for e in ESPECIFICACOES.values())
    assert variaveis_pca() == variaveis_pca("tcc")
    with pytest.raises(ValueError, match="desconhecida"):
        obter_especificacao("inexistente")


def test_cli_nomeia_o_ajuste_da_variante() -> None:
    from novos_fatores_violencia.etl.gerar_fatores import _argumentos, cod_padrao

    assert cod_padrao(2010, None, "taxa_pea") == "pca_2010_taxa_pea"
    assert cod_padrao(2022, 2010, "taxa_pea") == "pca_2022_taxa_pea_proj2010"
    assert _argumentos(["--ano", "2010"]).especificacao is None
    assert _argumentos(["--ano", "2010", "--especificacao", "taxa_pea"]).especificacao == (
        "taxa_pea"
    )
    with pytest.raises(SystemExit):
        _argumentos(["--ano", "2010", "--especificacao", "inexistente"])

"""
Seleção de variáveis com restrição de VIF (roadmap 4.10), sem banco.

Referências: o statsmodels (OLS e variance_inflation_factor) nas variáveis brutas, em
escalas misturadas (população ~10⁶ ao lado do Gini ~0,5), para as métricas calculadas
pelas matrizes de Gram; e dados sintéticos com resposta conhecida para os métodos.
"""

from typing import Any

import numpy as np
import pytest
import statsmodels.api as sm
from scipy import stats
from scipy.special import inv_boxcox

from novos_fatores_violencia.machine_learning.particoes import particoes
from novos_fatores_violencia.machine_learning.selecao_variaveis import (
    Avaliador,
    avaliar_selecao_aninhada,
    selecionar,
)
from novos_fatores_violencia.machine_learning.temas_pca import variaveis_pca
from novos_fatores_violencia.services.pca_service import AmostraPCA
from novos_fatores_violencia.utils.statstests import teste_vif

SUBCONJUNTO = ["pop_total_residente", "gini", "rede_esgoto", "taxa_desocup_18_mais"]


@pytest.fixture(scope="module")
def X_y(amostra_bruta_2010: AmostraPCA) -> tuple[np.ndarray, np.ndarray]:
    dados = amostra_bruta_2010.dados
    return dados.select(variaveis_pca()).to_numpy(), dados["taxa_mvi"].to_numpy()


def _indices(nomes: list[str]) -> list[int]:
    return [variaveis_pca().index(n) for n in nomes]


@pytest.mark.parametrize("transformacao", ["nenhuma", "boxcox"])
def test_metricas_dentro_da_amostra_batem_com_o_statsmodels(
    X_y: tuple[Any, Any], transformacao: Any
) -> None:
    X, y = X_y
    S = _indices(SUBCONJUNTO)
    avaliador = Avaliador(X, y, transformacao, particoes(y.size))

    metricas = avaliador.metricas(S)

    y_ajuste = y if transformacao == "nenhuma" else stats.boxcox(y + 1)[0]
    ols = sm.OLS(y_ajuste, sm.add_constant(X[:, S])).fit()
    assert metricas["r_quadrado"] == pytest.approx(ols.rsquared, rel=1e-9)
    assert metricas["r_quadrado_ajustado"] == pytest.approx(ols.rsquared_adj, rel=1e-9)
    assert metricas["aic"] == pytest.approx(ols.aic, rel=1e-9)
    assert metricas["bic"] == pytest.approx(ols.bic, rel=1e-9)


@pytest.mark.parametrize("transformacao", ["nenhuma", "boxcox"])
def test_rmse_fora_da_amostra_bate_com_o_statsmodels_fold_a_fold(
    X_y: tuple[Any, Any], transformacao: Any
) -> None:
    X, y = X_y
    S = _indices(SUBCONJUNTO)
    folds = particoes(y.size)

    metricas = Avaliador(X, y, transformacao, folds).metricas(S)

    rmse = []
    for treino, teste in folds:
        if transformacao == "boxcox":
            y_treino, lam = stats.boxcox(y[treino] + 1)  # λ só do treino
        else:
            y_treino, lam = y[treino], None
        ols = sm.OLS(y_treino, sm.add_constant(X[np.ix_(treino, S)])).fit()
        z = ols.predict(sm.add_constant(X[np.ix_(teste, S)], has_constant="add"))
        previsto = z if lam is None else inv_boxcox(z, lam) - 1
        rmse.append(np.sqrt(np.mean((y[teste] - previsto) ** 2)))
    assert metricas["rmse_cv"] == pytest.approx(np.mean(rmse), rel=1e-9)


def test_vif_e_o_usual_com_intercepto(X_y: tuple[Any, Any]) -> None:
    X, y = X_y
    S = _indices(SUBCONJUNTO)

    vif = Avaliador(X, y, "nenhuma", particoes(y.size)).vif(S)

    referencia = teste_vif(sm.add_constant(X[:, S]), ["Intercepto", *SUBCONJUNTO])
    assert vif.tolist() == pytest.approx([referencia[n] for n in SUBCONJUNTO], rel=1e-9)


def _sinteticos() -> tuple[np.ndarray, np.ndarray, list[str]]:
    # y depende de x0 e x3; x5 é quase cópia de x0 (VIF enorme com ele); o resto é ruído
    rng = np.random.default_rng(21)
    X = rng.normal(size=(200, 6))
    X[:, 5] = X[:, 0] + rng.normal(scale=0.05, size=200)
    y = 30 + 6 * X[:, 0] - 4 * X[:, 3] + rng.normal(scale=2, size=200)
    return X, y, [f"x{i}" for i in range(6)]


@pytest.mark.parametrize("metodo", ["exaustivo", "forward", "backward", "substituicao"])
def test_metodos_acham_o_par_verdadeiro_e_respeitam_o_vif(metodo: Any) -> None:
    X, y, nomes = _sinteticos()

    resultado = selecionar(X, y, nomes, k=2, vif_maximo=10.0, metodo=metodo)

    melhor = resultado["ranking"][0]
    assert set(melhor["variaveis"]) in ({"x0", "x3"}, {"x5", "x3"})
    assert all(c["atende_vif"] and c["vif_max"] <= 10 for c in resultado["ranking"])
    assert not any({"x0", "x5"} <= set(c["variaveis"]) for c in resultado["ranking"])


def test_exaustivo_conta_as_rejeitadas_e_ordena_pelo_criterio() -> None:
    X, y, nomes = _sinteticos()

    resultado = selecionar(X, y, nomes, k=2, vif_maximo=10.0, metodo="exaustivo", top=50)

    # De 15 pares, só (x0, x5) passa de VIF 10
    assert (resultado["n_avaliadas"], resultado["n_rejeitadas_vif"]) == (15, 1)
    rmse = [c["rmse_cv"] for c in resultado["ranking"]]
    assert rmse == sorted(rmse) and len(rmse) == 14


def test_backward_poda_primeiro_pelo_vif() -> None:
    X, y, nomes = _sinteticos()

    caminho = selecionar(X, y, nomes, k=2, vif_maximo=10.0, metodo="backward")["caminho"]

    assert caminho[0]["acao"] == "sai_vif"
    assert caminho[0]["variavel"] in {"x0", "x5"}


@pytest.mark.parametrize("criterio", ["aic", "bic", "r2_ajustado"])
def test_criterios_dentro_da_amostra_tambem_acham_o_par(criterio: Any) -> None:
    X, y, nomes = _sinteticos()

    melhor = selecionar(X, y, nomes, 2, 10.0, "exaustivo", criterio)["ranking"][0]

    assert "x3" in melhor["variaveis"]


def test_limites_do_exaustivo_e_de_k() -> None:
    rng = np.random.default_rng(0)
    X, y = rng.normal(size=(100, 30)), rng.normal(size=100)
    nomes = [f"v{i}" for i in range(30)]

    with pytest.raises(ValueError, match="limite"):
        selecionar(X, y, nomes, k=6, vif_maximo=10.0)  # C(30, 6) = 593.775
    with pytest.raises(ValueError, match="fora de"):
        selecionar(X, y, nomes, k=31, vif_maximo=10.0)


def test_avaliacao_aninhada_refaz_a_selecao_em_cada_fold() -> None:
    X, y, nomes = _sinteticos()

    aninhada = avaliar_selecao_aninhada(X, y, nomes, 2, 10.0, "forward", "rmse_cv", "nenhuma")

    assert len(aninhada["por_fold"]) == 5
    assert all("x3" in f["variaveis"] for f in aninhada["por_fold"])
    assert aninhada["r_quadrado_media"] > 0.8


def test_selecao_nas_18_variaveis_de_2010(X_y: tuple[Any, Any]) -> None:
    X, y = X_y

    exaustivo = selecionar(X, y, variaveis_pca(), 5, 10.0, "exaustivo")
    forward = selecionar(X, y, variaveis_pca(), 5, 10.0, "forward")
    aninhada = avaliar_selecao_aninhada(
        X, y, variaveis_pca(), 5, 10.0, "forward", "rmse_cv", "nenhuma"
    )

    # Valores de 06/12 (protegem contra mudança silenciosa; não são referência externa)
    assert (exaustivo["n_avaliadas"], exaustivo["n_rejeitadas_vif"]) == (8568, 3848)
    assert set(exaustivo["ranking"][0]["variaveis"]) == {
        "pop_agua_encanada", "rede_esgoto", "prop_vulneraveis_pobreza",
        "prop_extrem_pobres", "taxa_desocup_18_mais",
    }
    assert exaustivo["ranking"][0]["r_quadrado_cv"] == pytest.approx(0.270, abs=1e-3)
    assert forward["ranking"][0]["r_quadrado_cv"] == pytest.approx(0.257, abs=1e-3)
    # O otimismo da seleção: a estimativa aninhada fica abaixo da do critério
    assert aninhada["r_quadrado_media"] == pytest.approx(0.187, abs=1e-3)

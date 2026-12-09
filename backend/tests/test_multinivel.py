"""
Regressão multinível (RLMM-BC do TCC): motor em machine_learning/mixed_models_regression.py
e ajuste pelo MixedModels.jl (workers/multinivel_workers.py, multinivel.jl).

Referências:
- notebook legado `modelos_parametricos.ipynb`, célula 17 (summary do MixedLM, REML) e
  célula 16 (diagnósticos de nível 1 e dos BLUPs);
- ESTUDO_2010.pdf: ICC (p. 25), Tabela 9 (MSE, RMSE, pseudo-R²) e Tabela 10 (replicação).

Os testes sem Julia usam o MixedLM do statsmodels como função de ajuste (o do TCC) e
validam tudo o que o motor calcula a partir do ajuste. Os marcados `julia` exigem o Julia
e o projeto `backend/julia` instanciado; sem eles, são pulados.
"""

from typing import Any

import numpy as np
import polars as pl
import pytest
from auxiliares import ajustar_misto_statsmodels
from scipy import stats

from novos_fatores_violencia.machine_learning.mixed_models_regression import (
    SEM_SUPERIOR,
    AjusteMisto,
    MultinivelEngine,
    TermoAleatorio,
    codificar_grupos,
    icc,
    matriz_aleatoria,
    prever,
    r2_nakagawa,
    validacao_cruzada,
)
from novos_fatores_violencia.machine_learning.regression_models import (
    replicacao_tcc,
    transformar_y,
)
from novos_fatores_violencia.schemas.schema_multinivel import ResultadoMultinivel

# Ordem dos fatores na fórmula do TCC (célula 6 do notebook)
FATORES = [
    "fator_pobreza_desigualdade",
    "fator_infraestrutura",
    "fator_educacao",
    "fator_emprego",
    "fator_populacao",
]
# Célula 17: efeitos fixos (intercepto primeiro), Σ e σ² do MixedLM com REML
BETA_NOTEBOOK = [5.293, -0.098, 0.173, -0.157, -0.928, 0.583]
COV_RE_NOTEBOOK = [[0.553, -0.012], [-0.012, 0.040]]
ESCALA_NOTEBOOK = 0.9707
LOGVEROSS_REML_NOTEBOOK = -425.6082
# PDF, Tabela 10 (RLMM-BC): inv_boxcox(β arredondado a 3 casas, λ) − 1
TABELA_10_RLMM_BC = [33.473, -0.094, 0.185, -0.148, -0.645, 0.732]


def _dados_2010(fatores_2010: pl.DataFrame) -> dict[str, Any]:
    df = fatores_2010.sort("cod")
    return {
        "X": df.select(FATORES).to_numpy().astype(np.float64),
        "y": df.get_column("taxa_violencia").to_numpy().astype(np.float64),
        "ufs": df.get_column("uf").to_list(),
        "codigos": df.get_column("cod").to_list(),
    }


@pytest.fixture(scope="module")
def payload_statsmodels(fatores_2010: pl.DataFrame) -> dict[str, Any]:
    """Payload do motor com o ajuste do statsmodels (o procedimento do TCC)."""
    d = _dados_2010(fatores_2010)
    return (
        MultinivelEngine(ajustar_misto_statsmodels)
        .fit(d["X"], d["y"], FATORES, d["ufs"], labels=[str(c) for c in d["codigos"]],
             codigos=d["codigos"])
        .extract_api_metrics()
    )


# ==============================================================================
# Funções do motor (numpy puro)
# ==============================================================================


def test_codificar_grupos_em_ordem_alfabetica_a_partir_de_1() -> None:
    codigos, niveis = codificar_grupos(["SP", "AC", "SP", "BA"])

    assert niveis == ["AC", "BA", "SP"]
    assert codigos.tolist() == [3, 1, 3, 2]


def _termo(blups: list[list[float]], niveis: list[int]) -> TermoAleatorio:
    k = len(blups[0])
    return TermoAleatorio(
        cov=np.eye(k), niveis=np.array(niveis), blups=np.array(blups),
        var_condicional=np.zeros((len(niveis), k, k)),
    )


def _ajuste_fixo(
    beta: list[float], blups: list[list[float]], niveis: list[int],
    superior: TermoAleatorio | None = None,
) -> AjusteMisto:
    termos = {"grupo": _termo(blups, niveis)}
    if superior is not None:
        termos["superior"] = superior
    return AjusteMisto(
        beta=np.array(beta), erros_padrao=np.ones(len(beta)), vcov=np.eye(len(beta)),
        sigma2=1.0, termos=termos, ajustado=np.zeros(0), objetivo=0.0,
        singular=False, convergencia="", n_avaliacoes=0,
    )


def test_prever_soma_o_blup_do_grupo_e_usa_so_os_fixos_no_grupo_novo() -> None:
    # y = 1 + 2x; grupo 1: u0 = 10, u1 = 3; grupo 2 ausente do ajuste
    ajuste = _ajuste_fixo([1.0, 2.0], [[10.0, 3.0]], [1])
    X = np.array([[1.0], [1.0]])

    marginal, condicional, conhecido = prever(X, np.array([1, 2]), [0], ajuste)

    assert marginal.tolist() == [3.0, 3.0]
    assert condicional.tolist() == [3.0 + 10.0 + 3.0, 3.0]
    assert conhecido.tolist() == [True, False]


def test_prever_com_tres_niveis_soma_o_blup_da_regiao_mesmo_na_uf_nova() -> None:
    # UF 1 (região 1): u = 10; região 1: u = 4. A UF 2 não está no ajuste, mas a região 1 está
    ajuste = _ajuste_fixo([1.0], [[10.0]], [1], superior=_termo([[4.0], [-2.0]], [1, 2]))
    X = np.empty((3, 0))

    _, condicional, conhecido = prever(
        X, np.array([1, 2, 3]), [], ajuste, superiores=np.array([1, 1, 2])
    )

    assert condicional.tolist() == [1.0 + 10.0 + 4.0, 1.0 + 4.0, 1.0 - 2.0]
    assert conhecido.tolist() == [True, False, False]


def test_nakagawa_so_com_intercepto_aleatorio_usa_tau00() -> None:
    rng = np.random.default_rng(1)
    X = np.column_stack([np.ones(50), rng.standard_normal(50)])
    beta = np.array([1.0, 0.5])

    r2 = r2_nakagawa(X, beta, [(np.ones((50, 1)), np.array([[0.7]]))], 1.3)

    var_fixa = np.var(X @ beta, ddof=1)
    assert r2["variancia_aleatoria"] == pytest.approx(0.7)
    assert r2["marginal"] == pytest.approx(var_fixa / (var_fixa + 0.7 + 1.3))
    assert r2["condicional"] == pytest.approx((var_fixa + 0.7) / (var_fixa + 0.7 + 1.3))


def test_nakagawa_com_inclinacao_usa_a_media_de_z_sigma_z() -> None:
    # Johnson (2014): σ²_a = média de zᵢ'Σzᵢ (diagonal de ZΣZ', calculada densa)
    rng = np.random.default_rng(2)
    X = rng.standard_normal((40, 3))
    Z = matriz_aleatoria(X, [1])
    sigma = np.array([[0.5, 0.1], [0.1, 0.2]])

    r2 = r2_nakagawa(np.column_stack([np.ones(40), X]), np.ones(4), [(Z, sigma)], 1.0)

    assert r2["variancia_aleatoria"] == pytest.approx(np.mean(np.diag(Z @ sigma @ Z.T)))


def test_nakagawa_com_tres_niveis_soma_os_termos() -> None:
    rng = np.random.default_rng(5)
    X = rng.standard_normal((30, 2))
    Z = matriz_aleatoria(X, [0])
    sigma_uf = np.array([[0.5, 0.1], [0.1, 0.2]])

    r2 = r2_nakagawa(
        np.column_stack([np.ones(30), X]), np.ones(3),
        [(Z, sigma_uf), (np.ones((30, 1)), np.array([[0.3]]))], 1.0,
    )

    assert r2["variancia_aleatoria"] == pytest.approx(
        np.mean(np.diag(Z @ sigma_uf @ Z.T)) + 0.3
    )


def test_icc_e_a_razao_entre_tau00_e_a_variancia_total() -> None:
    assert icc(0.664, 1.232) == pytest.approx(
        {"tau00": 0.664, "sigma2": 1.232, "total": 1.896, "icc": 0.664 / 1.896,
         "tau00_superior": None, "icc_superior": None}
    )


def test_icc_de_tres_niveis() -> None:
    # Mesma UF: (região + UF) / total; mesma região e UFs diferentes: região / total
    resultado = icc(0.4, 1.0, tau00_superior=0.6)

    assert resultado["total"] == pytest.approx(2.0)
    assert resultado["icc"] == pytest.approx(0.5)
    assert resultado["icc_superior"] == pytest.approx(0.3)


def test_inclinacao_aleatoria_sem_efeito_fixo_e_recusada(fatores_2010: pl.DataFrame) -> None:
    d = _dados_2010(fatores_2010)

    with pytest.raises(ValueError, match="fator_x"):
        MultinivelEngine(ajustar_misto_statsmodels).fit(
            d["X"], d["y"], FATORES, d["ufs"], aleatorias=["fator_x"], validar=False
        )


# ==============================================================================
# Motor com o ajuste do statsmodels contra o notebook legado e o PDF
# ==============================================================================


def test_motor_reproduz_efeitos_fixos_e_variancias_do_notebook(
    payload_statsmodels: dict[str, Any],
) -> None:
    parametros = payload_statsmodels["parametros"]
    beta = list(parametros["coeficientes"].values())
    componentes = parametros["componentes_variancia"]

    assert beta == pytest.approx(BETA_NOTEBOOK, abs=1e-3)
    assert componentes["covariancia"] == pytest.approx(
        [pytest.approx(linha, abs=1e-3) for linha in COV_RE_NOTEBOOK]
    )
    assert componentes["variancia_residual"] == pytest.approx(ESCALA_NOTEBOOK, abs=1e-4)
    assert payload_statsmodels["qualidade_ajuste"]["log_verossimilhanca"] == pytest.approx(
        LOGVEROSS_REML_NOTEBOOK, abs=1e-3
    )


def test_icc_do_modelo_nulo_e_do_final_batem_com_o_pdf(
    payload_statsmodels: dict[str, Any],
) -> None:
    # PDF, p. 25: "0,664 de 1,896 (...) no modelo nulo, e 0,553 de 1,524 (...) no final"
    icc_ = payload_statsmodels["qualidade_ajuste"]["icc"]

    assert icc_["nulo"]["tau00"] == pytest.approx(0.664, abs=1e-3)
    assert icc_["nulo"]["total"] == pytest.approx(1.896, abs=1e-3)
    assert icc_["final"]["tau00"] == pytest.approx(0.553, abs=1e-3)
    # 0,5525 + 0,9707 = 1,5232; o PDF somou os valores já arredondados
    assert icc_["final"]["total"] == pytest.approx(1.524, abs=1e-3)
    assert icc_["nulo"]["icc"] == pytest.approx(0.35, abs=5e-3)
    assert icc_["final"]["icc"] == pytest.approx(0.363, abs=1e-3)


def test_pseudo_r2_e_erro_da_tabela_9(payload_statsmodels: dict[str, Any]) -> None:
    condicional = payload_statsmodels["qualidade_ajuste"]["escala_taxa"]["condicional"]

    # Tabela 9: pseudo-R² 0,617 = corr²(y, ŷ condicional revertido), dentro da amostra
    assert condicional["corr_quadrado"] == pytest.approx(0.6173, abs=1e-4)
    # Tabela 9: MSE 207,00 e RMSE 14,39. O ajuste reproduzido dá 206,93 em todos os
    # otimizadores do statsmodels e nos dois parquets do legado (diferença de 0,03%)
    assert condicional["mse"] == pytest.approx(206.93, abs=0.01)
    assert condicional["mse"] == pytest.approx(207.00, abs=0.1)
    # 1 − SQR/SQT na escala da taxa (ESTADO §4.6: 0,593)
    assert condicional["r_quadrado"] == pytest.approx(0.593, abs=1e-3)


def test_replicacao_da_tabela_10(payload_statsmodels: dict[str, Any]) -> None:
    beta = np.array(list(payload_statsmodels["parametros"]["coeficientes"].values()))
    lambda_bc = payload_statsmodels["metadados"]["lambda_boxcox"]

    # O PDF arredondou o β a 3 casas antes de reverter (como no Log-RLM, §4.3)
    assert replicacao_tcc(np.round(beta, 3), "boxcox", lambda_bc) == pytest.approx(
        TABELA_10_RLMM_BC, abs=1e-3
    )
    replicacao = list(payload_statsmodels["parametros"]["replicacao_tcc"].values())
    assert replicacao == pytest.approx(TABELA_10_RLMM_BC, abs=7e-3)


def test_diagnosticos_de_nivel_1_e_2_batem_com_o_notebook(
    payload_statsmodels: dict[str, Any],
) -> None:
    diagnosticos = payload_statsmodels["diagnosticos"]
    sf = diagnosticos["normalidade_nivel1"]["shapiro_francia"]
    bp = diagnosticos["heterocedasticidade"]
    nivel2 = diagnosticos["normalidade_nivel2"]

    # Célula 16, nível 1: Shapiro-Francia W' = 0,9447, p = 6,7281e-08; BP 0,620, p 0,4309
    assert sf["estatistica"] == pytest.approx(0.9447, abs=1e-4)
    assert sf["p_valor"] == pytest.approx(6.7281e-08, rel=1e-3)
    assert bp["estatistica"] == pytest.approx(0.620, abs=1e-3)
    assert bp["p_valor"] == pytest.approx(0.4309, abs=1e-4)
    # Célula 16, nível 2 (BLUPs): intercepto SW p = 0,16027, SF p = 0,11980;
    # Emprego SW p = 0,071126, SF p = 0,061972. O PDF (p. 25) cita "W = 0,949, p = 0,160":
    # o W é o dos resíduos de nível 1 (célula 16), o p é o dos BLUPs
    assert nivel2["Intercepto"]["shapiro_wilk"]["p_valor"] == pytest.approx(0.16027, abs=1e-4)
    assert nivel2["Intercepto"]["shapiro_francia"]["p_valor"] == pytest.approx(0.1198, abs=1e-4)
    assert nivel2["fator_emprego"]["shapiro_wilk"]["p_valor"] == pytest.approx(0.071126, abs=1e-4)
    assert nivel2["fator_emprego"]["shapiro_francia"]["p_valor"] == pytest.approx(
        0.061972, abs=1e-4
    )


def test_payload_respeita_o_schema_da_api(payload_statsmodels: dict[str, Any]) -> None:
    metadados = {"ano": 2010, "ajuste_pca": "legado_2010", "grupo": "uf",
                 "versoes": {"julia": "-", "mixedmodels": "-"}}
    dados = {**payload_statsmodels,
             "metadados": {**payload_statsmodels["metadados"], **metadados}}

    resultado = ResultadoMultinivel.model_validate(dados)

    assert resultado.metadados.n_grupos == 27
    assert resultado.metadados.tamanho_grupos.minimo == 1
    assert len(resultado.efeitos_grupo) == 27
    assert resultado.fora_amostra is not None
    assert resultado.fora_amostra.particoes.n == 282


# ==============================================================================
# Validação cruzada
# ==============================================================================


def test_validacao_estima_lambda_e_modelo_so_no_treino() -> None:
    chamadas: list[tuple[int, float]] = []

    def _espiao(
        y: Any, X: Any, grupos: Any, aleatorias: Any, reml: bool, superiores: Any = SEM_SUPERIOR
    ) -> AjusteMisto:
        chamadas.append((y.size, float(y.mean())))
        return ajustar_misto_statsmodels(y, X, grupos, aleatorias, reml, superiores)

    rng = np.random.default_rng(3)
    n = 100
    grupos = np.arange(n, dtype=np.int64) % 10 + 1
    X = rng.standard_normal((n, 2))
    y = np.exp(1 + 0.3 * X[:, 0] + rng.normal(0, 0.5, 10)[grupos - 1] + rng.normal(0, 0.3, n))

    validacao_cruzada(_espiao, X, y, grupos, [], "boxcox", True, n_folds=5, n_repeticoes=1)

    # Cada fold ajusta só nas 80 linhas do treino, já transformadas com o λ do treino
    from novos_fatores_violencia.machine_learning.particoes import particoes

    for (treino, _), (tamanho, media) in zip(particoes(n, 5, 1), chamadas, strict=True):
        y_treino, _ = transformar_y(y[treino], "boxcox")
        assert tamanho == 80
        assert media == pytest.approx(float(y_treino.mean()))


def test_validacao_com_efeito_de_grupo_forte_favorece_o_condicional() -> None:
    # Dado sintético: o grupo explica a maior parte da variância de y, X quase nada
    rng = np.random.default_rng(4)
    n, n_grupos = 200, 20
    grupos = np.arange(n, dtype=np.int64) % n_grupos + 1
    X = rng.standard_normal((n, 1))
    y = 50 + 20 * rng.standard_normal(n_grupos)[grupos - 1] + 0.1 * X[:, 0] + rng.normal(0, 2, n)
    y = np.maximum(y, 0)

    resultado = validacao_cruzada(
        ajustar_misto_statsmodels, X, y, grupos, [], "nenhuma", True, n_repeticoes=1
    )

    assert resultado["fracao_teste_sem_grupo_no_treino"] == 0
    assert resultado["condicional"]["oof"]["r_quadrado"] > 0.9
    assert resultado["marginal"]["oof"]["r_quadrado"] < 0.05


# ==============================================================================
# MixedModels.jl (exige o Julia)
# ==============================================================================


@pytest.fixture(scope="module")
def julia() -> Any:
    """Carrega o Julia neste processo uma vez; sem Julia ou sem o projeto, pula."""
    from novos_fatores_violencia.workers import multinivel_workers

    try:
        multinivel_workers.modulo_julia()
    except Exception as erro:  # JuliaIndisponivel, juliacall ausente ou pacote faltando
        pytest.skip(f"Julia indisponível: {type(erro).__name__}: {erro}")
    return multinivel_workers


@pytest.mark.julia
def test_mixedmodels_reproduz_o_notebook(julia: Any, fatores_2010: pl.DataFrame) -> None:
    d = _dados_2010(fatores_2010)
    y, lambda_bc = transformar_y(d["y"], "boxcox")
    grupos, _ = codificar_grupos(d["ufs"])

    ajuste = julia.ajustar_julia(y, d["X"], grupos, np.array([4]), True)

    assert lambda_bc == pytest.approx(0.2138, abs=1e-4)
    assert ajuste.beta == pytest.approx(BETA_NOTEBOOK, abs=1e-3)
    # Σ e σ² do statsmodels com mais casas (mesmo ajuste da célula 17): o ótimo do
    # MixedModels.jl difere em ~2×10⁻⁵
    assert ajuste.grupo.cov.ravel() == pytest.approx(
        [0.55252, -0.01236, -0.01236, 0.04018], abs=1e-4
    )
    assert ajuste.sigma2 == pytest.approx(0.97067, abs=1e-4)
    assert -ajuste.objetivo / 2 == pytest.approx(LOGVEROSS_REML_NOTEBOOK, abs=1e-3)
    assert ajuste.grupo.niveis.tolist() == list(range(1, 28))
    assert ajuste.grupo.blups.shape == (27, 2)
    assert ajuste.grupo.var_condicional.shape == (27, 2, 2)
    assert ajuste.superior is None
    assert not ajuste.singular


@pytest.mark.julia
def test_erros_padrao_do_mixedmodels_sao_os_do_gls(
    julia: Any, fatores_2010: pl.DataFrame
) -> None:
    # Cov(β̂) = (X'V⁻¹X)⁻¹, V = ZΣZ' + σ²I em blocos por UF (calculado denso, n = 282).
    # O statsmodels da célula 17 usa a inversa da Hessiana: 0,181; 0,078; 0,072; 0,053;
    # 0,145; 0,095 (maiores; a ordem de grandeza e as conclusões a 5% se mantêm)
    d = _dados_2010(fatores_2010)
    y, _ = transformar_y(d["y"], "boxcox")
    grupos, _ = codificar_grupos(d["ufs"])
    ajuste = julia.ajustar_julia(y, d["X"], grupos, np.array([4]), True)

    X_const = np.column_stack([np.ones(y.size), d["X"]])
    Z = matriz_aleatoria(d["X"], [3])
    mesmo_grupo = grupos[:, None] == grupos[None, :]
    V = (Z @ ajuste.grupo.cov @ Z.T) * mesmo_grupo + ajuste.sigma2 * np.eye(y.size)
    cov_beta = np.linalg.inv(X_const.T @ np.linalg.solve(V, X_const))

    assert ajuste.vcov == pytest.approx(cov_beta, rel=1e-6, abs=1e-12)
    assert ajuste.erros_padrao == pytest.approx(np.sqrt(np.diag(cov_beta)), rel=1e-6)


@pytest.mark.julia
def test_mixedmodels_e_statsmodels_dao_o_mesmo_payload(
    julia: Any, fatores_2010: pl.DataFrame, payload_statsmodels: dict[str, Any]
) -> None:
    d = _dados_2010(fatores_2010)

    payload = julia.worker_multinivel(
        d["X"], d["y"], FATORES, d["ufs"], ["fator_emprego"], [str(c) for c in d["codigos"]],
        d["codigos"], "boxcox", True, "shapiro-francia",
    )

    qualidade, referencia = payload["qualidade_ajuste"], payload_statsmodels["qualidade_ajuste"]
    assert payload["metadados"]["versoes"]["mixedmodels"]
    assert qualidade["icc"]["nulo"]["icc"] == pytest.approx(
        referencia["icc"]["nulo"]["icc"], abs=1e-4
    )
    assert qualidade["icc"]["final"]["icc"] == pytest.approx(
        referencia["icc"]["final"]["icc"], abs=1e-4
    )
    for chave in ("marginal", "condicional"):
        assert qualidade["r2_nakagawa"][chave] == pytest.approx(
            referencia["r2_nakagawa"][chave], abs=1e-4
        )
    assert qualidade["escala_taxa"]["condicional"]["corr_quadrado"] == pytest.approx(
        0.6173, abs=1e-4
    )
    # Fora da amostra, os dois ajustes dão as mesmas previsões (mesmas partições)
    fora, fora_ref = payload["fora_amostra"], payload_statsmodels["fora_amostra"]
    assert fora["condicional"]["oof"]["r_quadrado"] == pytest.approx(
        fora_ref["condicional"]["oof"]["r_quadrado"], abs=1e-3
    )
    # Nível 2: BLUPs do MixedModels.jl com o mesmo Shapiro-Wilk da célula 16
    nivel2 = payload["diagnosticos"]["normalidade_nivel2"]
    assert nivel2["Intercepto"]["shapiro_wilk"]["p_valor"] == pytest.approx(0.16027, abs=1e-3)
    assert stats.shapiro(
        [g["efeitos"]["fator_emprego"]["blup"] for g in payload["efeitos_grupo"]]
    ).pvalue == pytest.approx(0.071126, abs=1e-3)


@pytest.mark.julia
def test_mixedmodels_so_intercepto_e_ml(julia: Any, fatores_2010: pl.DataFrame) -> None:
    # Sem inclinação aleatória e por ML, o ajuste bate com o statsmodels nas mesmas opções
    d = _dados_2010(fatores_2010)
    y, _ = transformar_y(d["y"], "boxcox")
    grupos, _ = codificar_grupos(d["ufs"])
    sem_inclinacao = np.empty(0, dtype=np.int64)

    ajuste = julia.ajustar_julia(y, d["X"], grupos, sem_inclinacao, False)
    referencia = ajustar_misto_statsmodels(y, d["X"], grupos, sem_inclinacao, False)

    assert ajuste.beta == pytest.approx(referencia.beta, abs=1e-4)
    assert ajuste.grupo.cov == pytest.approx(referencia.grupo.cov, abs=1e-4)
    assert ajuste.sigma2 == pytest.approx(referencia.sigma2, abs=1e-4)
    assert -ajuste.objetivo / 2 == pytest.approx(-referencia.objetivo / 2, abs=1e-3)


@pytest.mark.julia
def test_tres_niveis_recupera_componentes_de_variancia_conhecidos(julia: Any) -> None:
    # Dado sintético: 12 regiões × 15 UFs × 20 municípios; τ_região = 0,5, τ_UF = 0,3,
    # σ² = 1 e β = (1; 0,5). Com 3.600 linhas, o REML recupera os componentes de perto
    rng = np.random.default_rng(42)
    n_reg, uf_por_reg, mun_por_uf = 12, 15, 20
    regiao = np.repeat(np.arange(n_reg), uf_por_reg * mun_por_uf)
    uf = np.repeat(np.arange(n_reg * uf_por_reg), mun_por_uf)
    x = rng.standard_normal(uf.size)
    y = (1 + 0.5 * x + rng.normal(0, np.sqrt(0.5), n_reg)[regiao]
         + rng.normal(0, np.sqrt(0.3), n_reg * uf_por_reg)[uf] + rng.standard_normal(uf.size))

    ajuste = julia.ajustar_julia(
        y, x[:, None], uf.astype(np.int64) + 1, np.empty(0, dtype=np.int64), True,
        regiao.astype(np.int64) + 1,
    )

    assert ajuste.superior is not None
    # O intercepto vem de só 12 regiões: EP ≈ √(0,5/12) ≈ 0,21 (tolerância de 3 EP); a
    # inclinação é bem identificada pelos 3.600 municípios
    assert ajuste.beta[0] == pytest.approx(1.0, abs=0.65)
    assert ajuste.beta[1] == pytest.approx(0.5, abs=0.05)
    assert float(ajuste.superior.cov[0, 0]) == pytest.approx(0.5, rel=0.6)
    assert float(ajuste.grupo.cov[0, 0]) == pytest.approx(0.3, rel=0.35)
    assert ajuste.sigma2 == pytest.approx(1.0, rel=0.06)
    assert ajuste.superior.blups.shape == (12, 1)
    assert ajuste.grupo.blups.shape == (180, 1)


@pytest.mark.julia
def test_tres_niveis_em_2010_da_payload_valido(julia: Any, fatores_2010: pl.DataFrame) -> None:
    d = _dados_2010(fatores_2010)
    regioes = fatores_2010.sort("cod").get_column("regiao").to_list()

    payload = julia.worker_multinivel(
        d["X"], d["y"], FATORES, d["ufs"], ["fator_emprego"], [str(c) for c in d["codigos"]],
        d["codigos"], "boxcox", True, "shapiro-francia", None, 5, regioes,
    )

    metadados = {"ano": 2010, "ajuste_pca": "legado_2010", "grupo": "regiao_uf"}
    resultado = ResultadoMultinivel.model_validate(
        {**payload, "metadados": {**payload["metadados"], **metadados}}
    )
    assert resultado.metadados.niveis == 3
    assert resultado.metadados.n_grupos_superior == 5
    assert resultado.efeitos_grupo_superior is not None
    assert len(resultado.efeitos_grupo_superior) == 5
    icc_final = resultado.qualidade_ajuste.icc.final
    assert icc_final.icc_superior is not None
    assert 0 <= icc_final.icc_superior <= icc_final.icc <= 1


@pytest.mark.julia
def test_worker_de_comparacao_do_multinivel_com_o_julia(
    julia: Any, amostra_bruta_2010: Any
) -> None:
    from novos_fatores_violencia.machine_learning.temas_pca import ESPECIFICACOES

    dados = amostra_bruta_2010.dados
    espec = ESPECIFICACOES["tcc"]
    colunas = list(espec.variaveis())

    resultado = julia.worker_comparar_multinivel(
        dados.select(colunas).to_numpy().astype(np.float64),
        dados.get_column("taxa_mvi").to_numpy().astype(np.float64),
        colunas,
        {"tcc": {"temas": espec.temas_como_listas(), "ancoras": dict(espec.ancoras)}},
        ["rlmm_bc", "rlmm_bc_intercepto"],
        dados.get_column("uf").to_list(),
        dados.get_column("cod_ibge").to_list(),
        dados.get_column("nome_municipio").to_list(),
    )

    tcc, intercepto = resultado["resultados"]
    assert (tcc["modelo"], intercepto["modelo"]) == ("rlmm_bc", "rlmm_bc_intercepto")
    assert resultado["particoes"]["n"] == 282
    # Com a PCA de cada fold, o ganho da UF continua: bem acima da RLM (0,110, §4.6)
    assert tcc["fora_amostra"]["r_quadrado"]["media"] > 0.25
    assert intercepto["fora_amostra"]["r_quadrado"]["media"] > 0.25
    assert len(tcc["observado_previsto"]) == 282

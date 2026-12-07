"""
I de Moran (machine_learning/autocorrelacao_espacial.py) contra referências: exemplo
calculado à mão, a fórmula densa do I, a álgebra densa dos traços de Cliff e Ord, a
variância clássica sob normalidade (X só com a constante) e Monte Carlo com resposta
conhecida.
"""

import numpy as np
import polars as pl
import pytest

from novos_fatores_violencia.machine_learning.autocorrelacao_espacial import (
    RAIO_TERRA_KM,
    _permutacoes,
    diagnostico_espacial,
    distancias_haversine,
    estatistica_moran,
    momentos_moran_residuos,
    pesos_knn,
    teste_moran_permutacao,
    teste_moran_residuos,
)
from novos_fatores_violencia.machine_learning.regression_models import transformar_y


def _coordenadas(n: int, semente: int) -> tuple[np.ndarray, np.ndarray]:
    gerador = np.random.default_rng(semente)
    return gerador.uniform(-30, 0, n), gerador.uniform(-60, -35, n)


def _residuos_ols(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    return np.asarray(y - X @ beta)


def test_haversine_de_um_grau_de_latitude() -> None:
    d = distancias_haversine(
        np.array([-10.0]), np.array([-50.0]), np.array([-11.0]), np.array([-50.0])
    )

    assert d[0, 0] == pytest.approx(RAIO_TERRA_KM * np.pi / 180, abs=1e-9)


def test_moran_calculado_a_mao() -> None:
    # 4 pontos no equador, k = 1; empates (pontos 1 e 2) ficam com o vizinho de menor
    # índice: 0→1, 1→0, 2→1, 3→2. z centrado = (−1,5; −0,5; 0,5; 1,5), Wz =
    # (−0,5; −1,5; −0,5; 0,5): z'Wz = 2 e z'z = 5, I = 0,4
    lat = np.zeros(4)
    lon = np.array([0.0, 1.0, 2.0, 3.0])
    pesos = pesos_knn(lat, lon, k=1)

    assert pesos.vizinhos.ravel().tolist() == [1, 0, 1, 2]
    assert estatistica_moran(np.array([1.0, 2.0, 3.0, 4.0]), pesos) == pytest.approx(0.4)


def test_estatistica_igual_a_formula_densa() -> None:
    lat, lon = _coordenadas(80, 1)
    pesos = pesos_knn(lat, lon, k=6)
    W = pesos.matriz().toarray()
    z = np.random.default_rng(2).normal(size=80)
    c = z - z.mean()

    densa = (80 / W.sum()) * (c @ W @ c) / (c @ c)

    assert np.allclose(W.sum(axis=1), 1.0)
    assert estatistica_moran(z, pesos) == pytest.approx(densa, rel=1e-12)


def test_tracos_iguais_a_algebra_densa() -> None:
    n = 70
    lat, lon = _coordenadas(n, 3)
    pesos = pesos_knn(lat, lon, k=4)
    W = pesos.matriz().toarray()
    gerador = np.random.default_rng(4)
    X = np.column_stack([np.ones(n), gerador.normal(size=(n, 3))])
    M = np.eye(n) - X @ np.linalg.solve(X.T @ X, X.T)
    MW = M @ W
    gl = n - X.shape[1]
    esperado = np.trace(MW) / gl
    segundo = (np.trace(MW @ M @ W.T) + np.trace(MW @ MW) + np.trace(MW) ** 2) / (
        gl * (gl + 2)
    )

    e, v = momentos_moran_residuos(X, pesos.matriz())

    assert e == pytest.approx(esperado, rel=1e-10)
    assert v == pytest.approx(segundo - esperado**2, rel=1e-10)


def test_so_constante_reproduz_o_moran_classico_sob_normalidade() -> None:
    # Cliff e Ord: E[I] = −1/(n − 1) e
    # Var[I] = (n²S1 − nS2 + 3S0²) / ((n² − 1)S0²) − E[I]²
    n = 90
    lat, lon = _coordenadas(n, 5)
    W = pesos_knn(lat, lon, k=5).matriz().toarray()
    s0 = W.sum()
    s1 = 0.5 * np.sum((W + W.T) ** 2)
    s2 = np.sum((W.sum(axis=1) + W.sum(axis=0)) ** 2)
    classica = (n**2 * s1 - n * s2 + 3 * s0**2) / ((n**2 - 1) * s0**2) - 1 / (n - 1) ** 2

    e, v = momentos_moran_residuos(np.ones((n, 1)), pesos_knn(lat, lon, k=5).matriz())

    assert e == pytest.approx(-1 / (n - 1), rel=1e-12)
    assert v == pytest.approx(classica, rel=1e-10)


def test_momentos_dos_residuos_batem_com_monte_carlo() -> None:
    # Sob H0 (erros iid normais), média e variância do I dos resíduos simulados devem
    # bater com os momentos analíticos. 20 mil réplicas: erro-padrão da média ≈ 7e-4
    n, replicas = 60, 20_000
    lat, lon = _coordenadas(n, 6)
    pesos = pesos_knn(lat, lon, k=5)
    gerador = np.random.default_rng(7)
    X = np.column_stack([np.ones(n), gerador.normal(size=(n, 2))])
    Q, _ = np.linalg.qr(X)
    eps = gerador.normal(size=(replicas, n))
    residuos = eps - (eps @ Q) @ Q.T
    simulados = np.einsum("rn,rn->r", residuos, pesos.defasagem(residuos)) / np.einsum(
        "rn,rn->r", residuos, residuos
    )

    e, v = momentos_moran_residuos(X, pesos.matriz())

    assert simulados.mean() == pytest.approx(e, abs=3e-3)
    assert simulados.var(ddof=1) == pytest.approx(v, rel=0.05)


def test_permutacao_detecta_campo_espacial_e_nao_ruido() -> None:
    n = 150
    lat, lon = _coordenadas(n, 8)
    pesos = pesos_knn(lat, lon, k=5)
    gerador = np.random.default_rng(9)
    suave = lat + 0.5 * lon + gerador.normal(scale=0.5, size=n)
    ruido = gerador.normal(size=n)

    teste_suave = teste_moran_permutacao(suave, pesos)
    teste_ruido = teste_moran_permutacao(ruido, pesos)

    assert teste_suave["estatistica_i"] > 0.5
    assert teste_suave["p_valor_permutacao"] == pytest.approx(1 / 1000)
    assert teste_ruido["p_valor_permutacao"] > 0.05
    # Média das permutações perto do esperado sob H0, −1/(n − 1)
    assert _permutacoes(ruido, pesos, 999, 42).mean() == pytest.approx(-1 / (n - 1), abs=0.01)


def test_permutacao_e_deterministica_pela_semente() -> None:
    lat, lon = _coordenadas(50, 10)
    pesos = pesos_knn(lat, lon, k=4)
    z = np.random.default_rng(11).normal(size=50)

    assert teste_moran_permutacao(z, pesos) == teste_moran_permutacao(z, pesos)


def test_residuos_trazem_teste_analitico_e_permutacao() -> None:
    n = 100
    lat, lon = _coordenadas(n, 12)
    pesos = pesos_knn(lat, lon, k=5)
    gerador = np.random.default_rng(13)
    X = np.column_stack([np.ones(n), gerador.normal(size=n)])
    # Erro espacialmente estruturado: resíduos autocorrelacionados
    y = X @ np.array([1.0, 2.0]) + lat / 5 + gerador.normal(scale=0.5, size=n)

    teste = teste_moran_residuos(_residuos_ols(X, y), X, pesos)

    assert teste["inferencia"] == "analitica"
    assert teste["z"] > 3
    assert teste["p_valor_normal"] < 0.01
    assert teste["p_valor_permutacao"] < 0.01


@pytest.mark.parametrize(
    ("lat", "lon", "k"),
    [
        (np.zeros(3), np.arange(3.0), 3),
        (np.array([0.0, np.nan, 1.0]), np.arange(3.0), 1),
        (np.zeros(3), np.arange(2.0), 1),
    ],
)
def test_pesos_recusam_entradas_invalidas(lat: np.ndarray, lon: np.ndarray, k: int) -> None:
    with pytest.raises(ValueError):
        pesos_knn(lat, lon, k)


def test_ols_de_2010_com_os_centroides_do_ibge(
    fatores_2010: pl.DataFrame, centroides_ibge: pl.DataFrame
) -> None:
    df = fatores_2010.join(
        centroides_ibge, left_on=pl.col("cod").cast(pl.Int32), right_on="cod_ibge"
    ).sort("cod")
    fatores = [c for c in df.columns if c.startswith("fator_")]
    X = np.column_stack([np.ones(df.height), df.select(fatores).to_numpy()])
    y = df.get_column("taxa_violencia").to_numpy()
    z, _ = transformar_y(y, "boxcox")

    bloco = diagnostico_espacial(
        df.get_column("latitude").to_numpy(),
        df.get_column("longitude").to_numpy(),
        _residuos_ols(X, z),
        y,
        X,
    )

    assert df.height == 282
    assert bloco["pesos"]["n"] == 282
    assert bloco["pesos"]["k"] == 5
    assert bloco["residuos"]["esperado"] < 0
    assert np.isfinite(bloco["residuos"]["z"])
    assert 0 < bloco["y"]["p_valor_permutacao"] <= 1

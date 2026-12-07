"""
Autocorrelação espacial global (I de Moran) nos resíduos dos modelos e na taxa.

Os municípios da amostra (pop ≥ 100 mil em 2010) não são contíguos entre si, então a
vizinhança é a dos k vizinhos mais próximos (kNN) pela distância de grande círculo entre
os centroides do IBGE, com pesos padronizados na linha (cada vizinho pesa 1/k). A matriz
W é assimétrica e guardada como esparsa (memória O(nk)).

Com W padronizada na linha (S0 = n), I = z'Wz / z'z, com z centrado na média.

Inferência:
- resíduos de OLS (`teste_moran_residuos`): momentos exatos de Cliff e Ord para
  e = Mε, M = I − X(X'X)⁻¹X', sob ε normal e independente:
  E[I] = tr(MW)/(n − p) e
  E[I²] = [tr(MWMW') + tr(MWMW) + tr(MW)²] / [(n − p)(n − p + 2)].
  Os traços saem da QR de X (Q, n × p) e de produtos esparsos, sem matriz n × n. Com X
  só com a constante, os momentos coincidem com os do I clássico sob normalidade;
- qualquer vetor (`teste_moran_permutacao`): permutação aleatória dos valores entre as
  posições (semente fixa), com p-valor unilateral na direção do valor observado. É a
  inferência para a taxa (assimétrica, longe da normal) e para resíduos fora da amostra
  do Random Forest, que não são uma projeção linear de ε. Para resíduos de OLS, a
  permutação é aproximada (os resíduos não são permutáveis: Var(e) = σ²M).

Funções puras sobre numpy/scipy: rodam dentro dos workers.
"""

from dataclasses import dataclass
from typing import Any, Final

import numpy as np
import numpy.typing as npt
from scipy import sparse, stats
from scipy.sparse.csgraph import connected_components

Vetor = npt.NDArray[np.float64]
Matriz = npt.NDArray[np.float64]

# Raio médio da Terra (IUGG), em km
RAIO_TERRA_KM: Final = 6371.0088
K_VIZINHOS_PADRAO: Final = 5
N_PERMUTACOES: Final = 999
SEMENTE_MORAN: Final = 42
# Linhas da matriz de distâncias calculadas por vez (memória O(bloco × n))
BLOCO_DISTANCIAS: Final = 256
# Permutações avaliadas por vez (memória O(bloco × n × k))
BLOCO_PERMUTACOES: Final = 100


def distancias_haversine(
    lat_a: Vetor, lon_a: Vetor, lat_b: Vetor, lon_b: Vetor
) -> Matriz:
    """Distância de grande círculo (km) entre cada ponto de `a` e cada ponto de `b`."""
    fa, fb = np.radians(lat_a)[:, None], np.radians(lat_b)[None, :]
    dlat = fb - fa
    dlon = np.radians(lon_b)[None, :] - np.radians(lon_a)[:, None]
    h = np.sin(dlat / 2) ** 2 + np.cos(fa) * np.cos(fb) * np.sin(dlon / 2) ** 2
    return np.asarray(2 * RAIO_TERRA_KM * np.arcsin(np.sqrt(np.clip(h, 0.0, 1.0))))


@dataclass(frozen=True, slots=True)
class PesosKNN:
    """Os k vizinhos de cada unidade (índices e distâncias em km), por ordem de distância."""

    vizinhos: npt.NDArray[np.intp]
    distancias_km: Matriz

    @property
    def n(self) -> int:
        return int(self.vizinhos.shape[0])

    @property
    def k(self) -> int:
        return int(self.vizinhos.shape[1])

    def matriz(self) -> sparse.csr_array:
        """W esparsa, padronizada na linha (wᵢⱼ = 1/k para os vizinhos de i)."""
        linhas = np.repeat(np.arange(self.n), self.k)
        valores = np.full(self.n * self.k, 1.0 / self.k)
        return sparse.csr_array(
            (valores, (linhas, self.vizinhos.ravel())), shape=(self.n, self.n)
        )

    def defasagem(self, z: npt.NDArray[np.float64]) -> npt.NDArray[np.float64]:
        """Wz: média dos vizinhos. Aceita z com as unidades no último eixo."""
        return np.asarray(z[..., self.vizinhos].mean(axis=-1))


def pesos_knn(latitude: Vetor, longitude: Vetor, k: int = K_VIZINHOS_PADRAO) -> PesosKNN:
    """
    k vizinhos mais próximos de cada unidade pela distância haversine, sem ela mesma.
    Empates são resolvidos pela ordem das linhas (ordenação estável), o que torna W
    determinística para a mesma ordem de entrada (as amostras vêm ordenadas por código
    IBGE).
    """
    lat = np.asarray(latitude, dtype=np.float64)
    lon = np.asarray(longitude, dtype=np.float64)
    n = lat.size
    if lon.size != n or not (np.isfinite(lat).all() and np.isfinite(lon).all()):
        raise ValueError("Coordenadas ausentes ou de tamanhos diferentes.")
    if not 1 <= k < n:
        raise ValueError(f"k = {k} vizinhos exige entre 1 e n − 1 = {n - 1}.")

    vizinhos = np.empty((n, k), dtype=np.intp)
    distancias = np.empty((n, k))
    for inicio in range(0, n, BLOCO_DISTANCIAS):
        fim = min(inicio + BLOCO_DISTANCIAS, n)
        d = distancias_haversine(lat[inicio:fim], lon[inicio:fim], lat, lon)
        d[np.arange(fim - inicio), np.arange(inicio, fim)] = np.inf  # exclui a própria
        ordem = np.argsort(d, axis=1, kind="stable")[:, :k]
        vizinhos[inicio:fim] = ordem
        distancias[inicio:fim] = np.take_along_axis(d, ordem, axis=1)
    return PesosKNN(vizinhos=vizinhos, distancias_km=distancias)


def resumo_pesos(pesos: PesosKNN) -> dict[str, Any]:
    """Descrição de W para o painel: k, n, distâncias aos vizinhos e componentes conexas."""
    n_componentes, _ = connected_components(pesos.matriz(), directed=True, connection="weak")
    return {
        "tipo": "knn",
        "k": pesos.k,
        "n": pesos.n,
        "padronizacao": "linha",
        "distancia_vizinho_km": {
            "mediana": float(np.median(pesos.distancias_km)),
            "maxima": float(pesos.distancias_km.max()),
        },
        "componentes_conexas": int(n_componentes),
    }


def estatistica_moran(z: Vetor, pesos: PesosKNN) -> float:
    """I = z'Wz / z'z com z centrado (W padronizada na linha, S0 = n)."""
    c = np.asarray(z, dtype=np.float64) - float(np.mean(z))
    denominador = float(c @ c)
    if denominador == 0:
        raise ValueError("Vetor constante: o I de Moran não é definido.")
    return float(c @ pesos.defasagem(c)) / denominador


def momentos_moran_residuos(X: Matriz, W: sparse.csr_array) -> tuple[float, float]:
    """
    E[I] e Var[I] de Cliff e Ord para resíduos de OLS com regressores X (que precisam
    incluir a constante), sob erros normais e independentes. W qualquer (o fator n/S0
    corrige a escala quando W não é padronizada na linha).
    """
    n, p = X.shape
    Q, _ = np.linalg.qr(X)
    WQ = np.asarray(W @ Q)
    WtQ = np.asarray(W.T @ Q)
    B = Q.T @ WQ
    tr_mw = float(W.diagonal().sum() - np.trace(B))
    tr_ww = float(W.multiply(W.T).sum())
    tr_qtwwq = float(np.sum(Q * np.asarray(W @ WQ)))
    tr_mwmw = tr_ww - 2 * tr_qtwwq + float(np.trace(B @ B))
    tr_mwmwt = (
        float(W.multiply(W).sum())
        - float(np.sum(WQ**2))
        - float(np.sum(WtQ**2))
        + float(np.sum(B**2))
    )
    gl = n - p
    fator = n / float(W.sum())
    esperado = tr_mw / gl
    segundo = (tr_mwmwt + tr_mwmw + tr_mw**2) / (gl * (gl + 2))
    return fator * esperado, fator**2 * (segundo - esperado**2)


def _permutacoes(
    z: Vetor, pesos: PesosKNN, n_permutacoes: int, semente: int
) -> Vetor:
    """I de cada permutação de z entre as posições (o denominador não muda)."""
    c = np.asarray(z, dtype=np.float64) - float(np.mean(z))
    denominador = float(c @ c)
    gerador = np.random.default_rng(semente)
    resultados = np.empty(n_permutacoes)
    for inicio in range(0, n_permutacoes, BLOCO_PERMUTACOES):
        fim = min(inicio + BLOCO_PERMUTACOES, n_permutacoes)
        bloco = gerador.permuted(np.broadcast_to(c, (fim - inicio, c.size)), axis=1)
        resultados[inicio:fim] = np.einsum("rn,rn->r", bloco, pesos.defasagem(bloco))
    return resultados / denominador


def teste_moran_permutacao(
    z: Vetor,
    pesos: PesosKNN,
    n_permutacoes: int = N_PERMUTACOES,
    semente: int = SEMENTE_MORAN,
) -> dict[str, Any]:
    """
    I de Moran com inferência por permutação. p = (1 + nº de permutações tão ou mais
    extremas na direção do observado) / (R + 1). O esperado é o da hipótese nula,
    −1/(n − 1); o z é o padronizado pela média e pelo desvio das permutações.
    """
    observado = estatistica_moran(z, pesos)
    simulados = _permutacoes(z, pesos, n_permutacoes, semente)
    media = float(simulados.mean())
    extremos = simulados >= observado if observado >= media else simulados <= observado
    dp = float(simulados.std(ddof=1))
    return {
        "estatistica_i": observado,
        "esperado": -1.0 / (pesos.n - 1),
        "variancia": None,
        "z": None,
        "p_valor_normal": None,
        "z_permutacao": (observado - media) / dp if dp > 0 else None,
        "p_valor_permutacao": float((1 + extremos.sum()) / (n_permutacoes + 1)),
        "n_permutacoes": n_permutacoes,
        "semente": semente,
        "inferencia": "permutacao",
    }


def teste_moran_residuos(
    residuos: Vetor,
    X: Matriz,
    pesos: PesosKNN,
    n_permutacoes: int = N_PERMUTACOES,
    semente: int = SEMENTE_MORAN,
) -> dict[str, Any]:
    """
    I de Moran nos resíduos de um OLS com regressores X (com a constante): teste
    analítico de Cliff e Ord (z e p bilateral pela normal), mais a permutação como
    referência.
    """
    resultado = teste_moran_permutacao(residuos, pesos, n_permutacoes, semente)
    esperado, variancia = momentos_moran_residuos(np.asarray(X, dtype=np.float64), pesos.matriz())
    z = (resultado["estatistica_i"] - esperado) / np.sqrt(variancia)
    resultado.update(
        esperado=esperado,
        variancia=variancia,
        z=float(z),
        p_valor_normal=float(2 * stats.norm.sf(abs(z))),
        inferencia="analitica",
    )
    return resultado


def diagnostico_espacial(
    latitude: Vetor,
    longitude: Vetor,
    residuos: Vetor,
    y: Vetor,
    X: Matriz | None = None,
    k: int = K_VIZINHOS_PADRAO,
) -> dict[str, Any]:
    """
    Bloco da resposta: descrição de W, I dos resíduos (analítico se vier X, a matriz de
    regressores do OLS com a constante; senão, permutação) e I da taxa (permutação).
    """
    pesos = pesos_knn(latitude, longitude, k)
    teste_residuos = (
        teste_moran_residuos(residuos, X, pesos)
        if X is not None
        else teste_moran_permutacao(residuos, pesos)
    )
    return {
        "pesos": resumo_pesos(pesos),
        "residuos": teste_residuos,
        "y": teste_moran_permutacao(y, pesos),
    }

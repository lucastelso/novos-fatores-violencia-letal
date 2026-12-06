"""Workers da PCA temática. Contrato em workers/__init__.py."""

from typing import Any

import numpy as np
import numpy.typing as npt
import polars as pl
import sklearn

from novos_fatores_violencia.machine_learning.pca_extractor import (
    ExtratorPCATematico,
    projetar_tema,
)
from novos_fatores_violencia.utils.statstests import teste_vif

COLUNA_LINHA = "_linha"


def worker_ajustar_pca(
    X: npt.NDArray[np.float64],
    colunas: list[str],
    temas: dict[str, list[str]],
    ancoras: dict[str, str],
) -> dict[str, Any]:
    """
    Função PURA. Ajusta a PCA temática sobre X (linhas = municípios, colunas na ordem de
    `colunas`) e devolve os escores e os artefatos de cada tema:

    - `escores`: matriz n × temas, na ordem de `temas`;
    - `temas`: por tema, `autovalor` (da matriz de correlação: variância explicada × nº
      de variáveis, igual à variância populacional dos escores), `variancia_explicada`,
      `sinal_invertido` (a âncora inverteu o componente do scikit-learn) e, por variável,
      `coeficientes`, `medias` e `desvios` (StandardScaler, ddof = 0);
    - `versao_sklearn`.
    """
    df = pl.DataFrame(X, schema=colunas, orient="row").with_row_index(COLUNA_LINHA)
    extrator = ExtratorPCATematico(temas, ancoras, id_col=COLUNA_LINHA)
    escores = extrator.fit_transform(df).drop(COLUNA_LINHA).to_numpy()

    artefatos: list[dict[str, Any]] = []
    for tema, variaveis in temas.items():
        proporcao = extrator.variancia_explicada_[tema]
        scaler = extrator.scalers_[tema]
        artefatos.append(
            {
                "tema": tema,
                "autovalor": proporcao * len(variaveis),
                "variancia_explicada": proporcao,
                "sinal_invertido": extrator.sinais_[tema] < 0,
                "variaveis": list(variaveis),
                "coeficientes": list(extrator.loadings_[f"fator_{tema}"].values()),
                "medias": scaler.mean_.tolist(),
                "desvios": scaler.scale_.tolist(),
            }
        )
    return {"escores": escores, "temas": artefatos, "versao_sklearn": sklearn.__version__}


def worker_projetar_pca(
    X: npt.NDArray[np.float64],
    colunas: list[str],
    temas: dict[str, list[str]],
    artefatos: dict[str, dict[str, list[float]]],
) -> npt.NDArray[np.float64]:
    """
    Função PURA. Projeta X nos artefatos de um ajuste gravado (`coeficientes`, `medias`,
    `desvios` por tema, alinhados a `temas`). Devolve a matriz n × temas.
    """
    posicao = {coluna: i for i, coluna in enumerate(colunas)}
    escores = np.empty((X.shape[0], len(temas)), dtype=np.float64)
    for j, (tema, variaveis) in enumerate(temas.items()):
        indices = [posicao[v] for v in variaveis]
        escores[:, j] = projetar_tema(
            X[:, indices],
            artefatos[tema]["coeficientes"],
            artefatos[tema]["medias"],
            artefatos[tema]["desvios"],
        )
    return escores


def _finito(valor: float) -> float | None:
    """VIF infinito (colinearidade perfeita) não cabe no JSON: vira None."""
    return valor if np.isfinite(valor) else None


def _vif_com_constante(X: npt.NDArray[np.float64], colunas: list[str]) -> dict[str, float]:
    """VIF usual (centrado): cada coluna regredida nas demais com intercepto."""
    constante = np.ones((X.shape[0], 1))
    return teste_vif(np.hstack([constante, X]), ["Intercepto", *colunas])


def worker_diagnostico_pca(
    X: npt.NDArray[np.float64],
    colunas: list[str],
    F: npt.NDArray[np.float64],
    fatores: list[str],
) -> dict[str, Any]:
    """
    Função PURA. Multicolinearidade antes e depois da PCA, nos mesmos municípios (linhas
    de X e F alinhadas):

    - `vif_bruto`: por variável, o VIF usual (com intercepto) e o `vif_sem_constante`,
      que é o da Tabela 4 do TCC. Sem intercepto, o R² auxiliar é não centrado e o VIF
      fica inflado nas variáveis de média alta em relação ao desvio (gini: 3.849 contra
      54), o que exagera a colinearidade bruta;
    - `vif_fatores`: VIF dos escores (Tabela 7). Escores de um ajuste recalculado têm
      média zero, e as duas versões coincidem;
    - `correlacao_bruta` e `correlacao_fatores`: matrizes de Pearson, na ordem de
      `variaveis` e `fatores`.
    """
    if X.shape[0] != F.shape[0]:
        raise ValueError("X e F precisam ter as mesmas linhas (municípios).")
    centrado = _vif_com_constante(X, colunas)
    sem_constante = teste_vif(X, colunas)
    vif_fatores = _vif_com_constante(F, fatores)
    return {
        "n": int(X.shape[0]),
        "vif_bruto": [
            {
                "variavel": c,
                "vif": _finito(centrado[c]),
                "vif_sem_constante": _finito(sem_constante[c]),
            }
            for c in colunas
        ],
        "vif_fatores": [{"fator": f, "vif": _finito(vif_fatores[f])} for f in fatores],
        "variaveis": colunas,
        "correlacao_bruta": np.corrcoef(X, rowvar=False).tolist(),
        "fatores": fatores,
        "correlacao_fatores": np.corrcoef(F, rowvar=False).tolist(),
    }

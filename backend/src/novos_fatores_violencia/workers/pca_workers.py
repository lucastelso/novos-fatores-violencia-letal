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

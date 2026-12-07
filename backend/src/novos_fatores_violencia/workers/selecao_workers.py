"""Workers da seleção de variáveis (roadmap 4.10). Contrato em workers/__init__.py."""

from typing import Any

import numpy as np
import numpy.typing as npt

from novos_fatores_violencia.machine_learning.regression_models import (
    TRANSFORMATIONS,
    LinearRegressionEngine,
)
from novos_fatores_violencia.machine_learning.ressalvas import RESSALVAS_GERAIS
from novos_fatores_violencia.machine_learning.selecao_variaveis import (
    CriterioSelecao,
    MetodoSelecao,
    avaliar_selecao_aninhada,
    selecionar,
)

RESSALVAS_SELECAO = (
    *RESSALVAS_GERAIS,
    "Inferência pós-seleção: o subconjunto foi escolhido olhando y, então os p-valores e "
    "os intervalos de confiança do modelo escolhido são otimistas, e o critério do "
    "vencedor (inclusive o RMSE fora da amostra) é enviesado a seu favor. A estimativa "
    "honesta do procedimento é a avaliação aninhada.",
    "Variáveis escolhidas por desempenho preditivo não são as 'causas' da violência: "
    "entre candidatas correlacionadas, a escolha pode mudar com pequenas variações da "
    "amostra (compare as escolhas dos folds externos).",
)


def worker_selecao_variaveis(
    X: npt.NDArray[np.float64],
    y: npt.NDArray[np.float64],
    nomes: list[str],
    k: int,
    vif_maximo: float,
    metodo: MetodoSelecao,
    criterio: CriterioSelecao,
    transformacao: TRANSFORMATIONS,
    top: int,
    aninhada: bool,
    codigos: list[int],
    rotulos: list[str],
) -> dict[str, Any]:
    """
    Função PURA. Seleção (`selecionar`), avaliação aninhada opcional e o OLS completo
    (diagnósticos, IC, AME, y × ŷ) do melhor subconjunto, nas variáveis brutas.
    """
    resultado = selecionar(X, y, nomes, k, vif_maximo, metodo, criterio, transformacao, top)
    S = resultado.pop("indices_melhor")
    resultado["aninhada"] = (
        avaliar_selecao_aninhada(X, y, nomes, k, vif_maximo, metodo, criterio, transformacao)
        if aninhada and S
        else None
    )
    resultado["ols_melhor"] = None
    if S:
        engine = LinearRegressionEngine().fit(
            X[:, S],
            y,
            [nomes[j] for j in S],
            labels=rotulos,
            transformation=transformacao,
            cov_type="HC3",
            codigos=codigos,
        )
        resultado["ols_melhor"] = engine.extract_api_metrics()
    resultado["ressalvas"] = list(RESSALVAS_SELECAO)
    return resultado

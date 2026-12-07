"""Workers da validação cruzada comum (roadmap 4.8). Contrato em workers/__init__.py."""

from typing import Any

import numpy as np
import numpy.typing as npt

from novos_fatores_violencia.machine_learning.ressalvas import RESSALVAS_GERAIS
from novos_fatores_violencia.machine_learning.validacao import (
    Especificacao,
    ModeloComparado,
    comparar_modelos,
)

RESSALVAS_COMPARACAO = (
    *RESSALVAS_GERAIS,
    "Os hiperparâmetros do Random Forest do TCC foram escolhidos com a amostra inteira; "
    "a estimativa sem esse viés vem da otimização com validação cruzada aninhada.",
    "Com ln ou Box-Cox, a reversão exponencial amplifica erros em municípios com fatores "
    "extremos (em 2010, São Paulo, com fator População perto de 27 desvios-padrão do "
    "treino): R² negativo fora da amostra é previsão pior que a média do fold.",
)


def worker_comparar_modelos(
    X_bruto: npt.NDArray[np.float64],
    y: npt.NDArray[np.float64],
    colunas: list[str],
    especificacoes: dict[str, dict[str, Any]],
    modelos: list[ModeloComparado],
    codigos: list[int],
    rotulos: list[str],
) -> dict[str, Any]:
    """
    Função PURA. Compara os modelos nas mesmas partições (ver `comparar_modelos`).
    `especificacoes`: nome → {"temas": {tema: [variáveis]}, "ancoras": {tema: variável}}.
    Devolve o payload da API, com o y × ŷ fora da amostra de cada modelo.
    """
    resultado = comparar_modelos(
        X_bruto,
        y,
        colunas,
        {
            nome: Especificacao(temas=e["temas"], ancoras=e["ancoras"])
            for nome, e in especificacoes.items()
        },
        modelos,
    )
    observado = y.tolist()
    for item in resultado["resultados"]:
        previsto = item.pop("previsto_oof")
        item["observado_previsto"] = [
            {"cod_ibge": c, "unidade": u, "observado": o, "previsto": p}
            for c, u, o, p in zip(codigos, rotulos, observado, previsto, strict=True)
        ]
    resultado["ressalvas"] = list(RESSALVAS_COMPARACAO)
    return resultado

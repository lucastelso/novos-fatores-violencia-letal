"""Workers do Random Forest e da sua otimização. Contrato em workers/__init__.py."""

from collections.abc import Mapping
from typing import Any

import numpy as np
import numpy.typing as npt
import sklearn

from novos_fatores_violencia.machine_learning.autocorrelacao_espacial import (
    K_VIZINHOS_PADRAO,
    diagnostico_espacial,
)
from novos_fatores_violencia.machine_learning.otimizacao_rf import (
    Contexto,
    avaliar_configuracoes,
    avaliar_escolha,
    montar_contextos,
)
from novos_fatores_violencia.machine_learning.particoes import Particoes
from novos_fatores_violencia.machine_learning.random_forest import avaliar_random_forest
from novos_fatores_violencia.machine_learning.ressalvas import RESSALVA_MORAN, RESSALVAS_GERAIS
from novos_fatores_violencia.machine_learning.validacao import Especificacao

RESSALVAS_RF = (
    *RESSALVAS_GERAIS,
    "Importância de variáveis no Random Forest não tem direção nem é efeito causal, e se "
    "divide entre fatores correlacionados; a dependência parcial (PDP) mostra a forma da "
    "associação, mas também supõe fatores independentes.",
    "A validação temporal usa os mesmos municípios e o X fixo do ano dos dados: o R² "
    "contra outros anos mede sobretudo a persistência da taxa de cada município (em 2010, "
    "os anos anteriores, 2008 e 2009, têm R² parecido com 2011), não previsão para o futuro.",
    "A partição 94/6 do TCC testa em 17 municípios; o desempenho fora da amostra mais "
    "estável é o das partições comuns (5×3).",
)


def worker_random_forest(
    F: npt.NDArray[np.float64],
    y: npt.NDArray[np.float64],
    nomes: list[str],
    hiperparametros: dict[str, Any],
    series_y: dict[int, npt.NDArray[np.float64]],
    codigos: list[int],
    rotulos: list[str],
    coordenadas: tuple[npt.NDArray[np.float64], npt.NDArray[np.float64]] | None = None,
    k_vizinhos: int = K_VIZINHOS_PADRAO,
) -> dict[str, Any]:
    """
    Função PURA. Avalia o RF (`avaliar_random_forest`) e monta o payload da API, com os
    pontos y × ŷ da partição do TCC e das previsões fora da amostra. Com `coordenadas`
    (latitude, longitude), acrescenta o I de Moran dos resíduos fora da amostra
    (y − média das previsões das repetições), por permutação.
    """
    resultado = avaliar_random_forest(F, y, nomes, hiperparametros, series_y)
    observado = y.tolist()
    particao = resultado["particao_tcc"]
    particao["observado_previsto"] = [
        {"cod_ibge": c, "unidade": u, "observado": o, "previsto": p, "conjunto": k}
        for c, u, o, p, k in zip(
            codigos, rotulos, observado, particao.pop("previsto"), particao.pop("conjunto"),
            strict=True,
        )
    ]
    fora = resultado["fora_amostra"]
    fora["autocorrelacao_espacial"] = (
        diagnostico_espacial(
            coordenadas[0], coordenadas[1], y - np.asarray(fora["previsto"]), y, k=k_vizinhos
        )
        if coordenadas is not None
        else None
    )
    fora["observado_previsto"] = [
        {"cod_ibge": c, "unidade": u, "observado": o, "previsto": p}
        for c, u, o, p in zip(codigos, rotulos, observado, fora.pop("previsto"), strict=True)
    ]
    resultado["ressalvas"] = list(RESSALVAS_RF)
    if fora["autocorrelacao_espacial"] is not None:
        resultado["ressalvas"].append(RESSALVA_MORAN)
    resultado["versao_sklearn"] = sklearn.__version__
    return resultado


def worker_contextos_otimizacao(
    X_bruto: npt.NDArray[np.float64],
    y: npt.NDArray[np.float64],
    colunas: list[str],
    temas: dict[str, list[str]],
    ancoras: dict[str, str],
    semente: int,
) -> list[Contexto]:
    """Função PURA. Contextos da CV aninhada (PCA ajustada no treino de cada um)."""
    return montar_contextos(X_bruto, y, colunas, Especificacao(temas, ancoras), semente)


def worker_avaliar_configuracoes(
    F: npt.NDArray[np.float64],
    y: npt.NDArray[np.float64],
    configuracoes: list[dict[str, Any]],
    folds: Particoes,
    semente: int,
) -> dict[str, npt.NDArray[np.float64]]:
    """Função PURA. RMSE e R² de um lote de configurações nos folds dados."""
    return avaliar_configuracoes(F, y, configuracoes, folds, semente)


def worker_avaliar_escolha(
    contexto: Contexto, configuracao: Mapping[str, Any], semente: int
) -> dict[str, float]:
    """Função PURA. Configuração escolhida, ajustada no treino externo, medida no teste."""
    return avaliar_escolha(contexto, configuracao, semente)

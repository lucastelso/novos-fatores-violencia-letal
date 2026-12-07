"""
Comparação de modelos nas mesmas partições de validação cruzada (roadmap 4.8).

Monta a matriz das variáveis brutas do ano (a união das especificações pedidas, para
que todas usem a mesma amostra e as mesmas partições) e despacha a validação ao pool.
"""

import asyncio
from collections.abc import Sequence
from typing import Any, Final

import numpy as np
import numpy.typing as npt
import polars as pl

from novos_fatores_violencia.core.erros_http import EntradaInvalida, NaoEncontrado
from novos_fatores_violencia.core.process_pool import executar_no_pool
from novos_fatores_violencia.machine_learning.temas_pca import INDICADOR_Y, obter_especificacao
from novos_fatores_violencia.machine_learning.validacao import ModeloComparado
from novos_fatores_violencia.services.linear_models_service import rotulos_municipios
from novos_fatores_violencia.services.pca_service import PCAService
from novos_fatores_violencia.workers.validacao_workers import worker_comparar_modelos

# Com 5 folds, cada treino precisa de folga sobre os 5 fatores + intercepto
MIN_AMOSTRA_CV: Final = 50


class ComparacaoModelosService:
    def __init__(self, pca: PCAService) -> None:
        self.pca = pca

    async def comparar(
        self,
        ano: int,
        pop_minima: int,
        especificacoes: Sequence[str],
        modelos: Sequence[ModeloComparado],
    ) -> dict[str, Any]:
        especs = {nome: obter_especificacao(nome) for nome in especificacoes}
        colunas = list(dict.fromkeys(v for e in especs.values() for v in e.variaveis()))
        amostra = await self.pca.matriz_de_variaveis(ano, pop_minima, colunas)
        n = amostra.dados.height
        if n == 0:
            raise NaoEncontrado(f"Nenhum município com todas as variáveis em {ano}.")
        if n < MIN_AMOSTRA_CV:
            raise EntradaInvalida(
                f"Amostra de {n} municípios: a validação cruzada exige pelo menos "
                f"{MIN_AMOSTRA_CV}. Reduza a população mínima."
            )

        def _matrizes() -> tuple[
            npt.NDArray[np.float64], npt.NDArray[np.float64], list[int], list[str]
        ]:
            dados = amostra.dados
            return (
                dados.select(colunas).to_numpy().astype(np.float64),
                dados.get_column(INDICADOR_Y).to_numpy().astype(np.float64),
                dados.get_column("cod_ibge").cast(pl.Int64).to_list(),
                rotulos_municipios(dados),
            )

        X, y, codigos, rotulos = await asyncio.to_thread(_matrizes)
        resultado: dict[str, Any] = await executar_no_pool(
            worker_comparar_modelos,
            X,
            y,
            colunas,
            {
                nome: {"temas": e.temas_como_listas(), "ancoras": dict(e.ancoras)}
                for nome, e in especs.items()
            },
            list(modelos),
            codigos,
            rotulos,
        )
        resultado["amostra"] = {
            "ano": ano,
            "pop_minima": pop_minima,
            "n": n,
            "n_pop_minima": amostra.n_pop_minima,
            "n_sem_y": amostra.n_sem_y,
            "n_x_incompleto": amostra.n_x_incompleto,
        }
        return resultado

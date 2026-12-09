"""
Comparação de modelos nas mesmas partições de validação cruzada (roadmap 4.8).

Monta a matriz das variáveis brutas do ano (a união das especificações pedidas, para
que todas usem a mesma amostra e as mesmas partições) e despacha a validação ao pool.
"""

import asyncio
from collections.abc import Sequence
from concurrent.futures.process import BrokenProcessPool
from typing import Any, Final, cast

import numpy as np
import numpy.typing as npt
import polars as pl

from novos_fatores_violencia.core.erros_http import EntradaInvalida, Indisponivel, NaoEncontrado
from novos_fatores_violencia.core.process_pool import executar_no_pool, executar_no_pool_julia
from novos_fatores_violencia.machine_learning.temas_pca import INDICADOR_Y, obter_especificacao
from novos_fatores_violencia.machine_learning.validacao import ModeloComparado
from novos_fatores_violencia.services.linear_models_service import rotulos_municipios
from novos_fatores_violencia.services.pca_service import PCAService
from novos_fatores_violencia.workers.multinivel_workers import worker_comparar_multinivel
from novos_fatores_violencia.workers.validacao_workers import worker_comparar_modelos

# Com 5 folds, cada treino precisa de folga sobre os 5 fatores + intercepto
MIN_AMOSTRA_CV: Final = 50

# Rodam no pool Julia (MixedModels.jl), em paralelo aos demais
MODELOS_MULTINIVEL: Final = frozenset({"rlmm_bc", "rlmm_bc_intercepto"})

AVISO_SEM_JULIA: Final = (
    "Os modelos multinível ficaram de fora desta comparação: o motor Julia não está disponível."
)


class ComparacaoModelosService:
    def __init__(self, pca: PCAService) -> None:
        self.pca = pca

    async def comparar(
        self,
        ano: int,
        pop_minima: int,
        especificacoes: Sequence[str],
        modelos: Sequence[str],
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
            npt.NDArray[np.float64], npt.NDArray[np.float64], list[int], list[str], list[str]
        ]:
            dados = amostra.dados
            return (
                dados.select(colunas).to_numpy().astype(np.float64),
                dados.get_column(INDICADOR_Y).to_numpy().astype(np.float64),
                dados.get_column("cod_ibge").cast(pl.Int64).to_list(),
                rotulos_municipios(dados),
                dados.get_column("uf").cast(pl.String).to_list(),
            )

        X, y, codigos, rotulos, ufs = await asyncio.to_thread(_matrizes)
        espec_args = {
            nome: {"temas": e.temas_como_listas(), "ancoras": dict(e.ancoras)}
            for nome, e in especs.items()
        }
        comuns = [m for m in modelos if m not in MODELOS_MULTINIVEL]
        multinivel = [m for m in modelos if m in MODELOS_MULTINIVEL]

        # Os dois pools trabalham ao mesmo tempo; o multinível pode faltar (sem Julia)
        tarefas: dict[str, Any] = {}
        if comuns:
            tarefas["comuns"] = executar_no_pool(
                worker_comparar_modelos, X, y, colunas, espec_args,
                cast(list[ModeloComparado], comuns), codigos, rotulos,
            )
        if multinivel:
            tarefas["multinivel"] = executar_no_pool_julia(
                worker_comparar_multinivel, X, y, colunas, espec_args, multinivel, ufs,
                codigos, rotulos,
            )
        concluidas = await asyncio.gather(*tarefas.values(), return_exceptions=True)
        respostas = dict(zip(tarefas, concluidas, strict=True))
        for nome, resposta in respostas.items():
            if isinstance(resposta, BaseException) and not (
                nome == "multinivel" and isinstance(resposta, BrokenProcessPool) and comuns
            ):
                if isinstance(resposta, BrokenProcessPool):
                    raise Indisponivel(AVISO_SEM_JULIA) from None
                raise resposta
        validos = [r for r in respostas.values() if not isinstance(r, BaseException)]
        resultado: dict[str, Any] = dict(validos[0])
        pares = [(e, m) for e in especificacoes for m in modelos]
        ordem = {par: i for i, par in enumerate(pares)}
        resultado["resultados"] = sorted(
            (item for r in validos for item in r["resultados"]),
            key=lambda item: ordem[(item["especificacao"], item["modelo"])],
        )
        resultado["ressalvas"] = list(dict.fromkeys(x for r in validos for x in r["ressalvas"]))
        if isinstance(respostas.get("multinivel"), BaseException):
            resultado["ressalvas"].append(AVISO_SEM_JULIA)
        resultado["amostra"] = {
            "ano": ano,
            "pop_minima": pop_minima,
            "n": n,
            "n_pop_minima": amostra.n_pop_minima,
            "n_sem_y": amostra.n_sem_y,
            "n_x_incompleto": amostra.n_x_incompleto,
        }
        return resultado

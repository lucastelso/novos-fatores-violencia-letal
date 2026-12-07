"""
Seleção de variáveis para a regressão (roadmap 4.10): valida as candidatas contra o
catálogo, monta a amostra do ano e despacha a seleção ao pool.
"""

import asyncio
import math
from collections.abc import Sequence
from typing import Any

import numpy as np
import numpy.typing as npt
import polars as pl

from novos_fatores_violencia.core.erros_http import EntradaInvalida, NaoEncontrado
from novos_fatores_violencia.core.process_pool import executar_no_pool
from novos_fatores_violencia.machine_learning.regression_models import TRANSFORMATIONS
from novos_fatores_violencia.machine_learning.selecao_variaveis import (
    LIMITE_EXAUSTIVO,
    LIMITE_EXAUSTIVO_ANINHADO,
    CriterioSelecao,
    MetodoSelecao,
)
from novos_fatores_violencia.machine_learning.temas_pca import (
    INDICADOR_Y,
    INDICADORES_DO_DESFECHO,
)
from novos_fatores_violencia.services.linear_models_service import rotulos_municipios
from novos_fatores_violencia.services.pca_service import AmostraPCA, PCAService
from novos_fatores_violencia.workers.selecao_workers import worker_selecao_variaveis


def validar_pedido(
    candidatas: Sequence[str], k: int, metodo: MetodoSelecao, aninhada: bool
) -> None:
    """Regras que não dependem do banco (EntradaInvalida → 422)."""
    desfecho = sorted(set(candidatas) & INDICADORES_DO_DESFECHO)
    if desfecho:
        raise EntradaInvalida(f"{desfecho} são o próprio desfecho e não podem ser candidatas.")
    if k > len(candidatas):
        raise EntradaInvalida(f"n_variaveis = {k} maior que as {len(candidatas)} candidatas.")
    if metodo == "exaustivo":
        total = math.comb(len(candidatas), k)
        limite = LIMITE_EXAUSTIVO_ANINHADO if aninhada else LIMITE_EXAUSTIVO
        if total > limite:
            raise EntradaInvalida(
                f"{total} combinações passam do limite de {limite} do método exaustivo"
                f"{' com avaliação aninhada' if aninhada else ''}: use forward, backward "
                "ou substituicao, ou menos candidatas."
            )


class SelecaoVariaveisService(PCAService):
    async def candidatas_no_catalogo(self, candidatas: Sequence[str]) -> None:
        df = await self.fetch_as_polars(
            "SELECT cod_indicador FROM dim_indicadores WHERE cod_indicador = ANY(:codigos)",
            params={"codigos": list(candidatas)},
        )
        conhecidos = set(df.get_column("cod_indicador").to_list()) if not df.is_empty() else set()
        desconhecidos = sorted(set(candidatas) - conhecidos)
        if desconhecidos:
            raise EntradaInvalida(f"Indicadores desconhecidos: {desconhecidos}.")

    async def amostra(self, ano: int, pop_minima: int, candidatas: list[str]) -> AmostraPCA:
        return await self.matriz_de_variaveis(ano, pop_minima, candidatas)

    async def selecionar(
        self,
        ano: int,
        pop_minima: int,
        candidatas: Sequence[str],
        k: int,
        vif_maximo: float,
        metodo: MetodoSelecao,
        criterio: CriterioSelecao,
        transformacao: TRANSFORMATIONS,
        top: int,
        aninhada: bool,
    ) -> dict[str, Any]:
        candidatas = list(dict.fromkeys(candidatas))
        validar_pedido(candidatas, k, metodo, aninhada)
        await self.candidatas_no_catalogo(candidatas)
        amostra = await self.amostra(ano, pop_minima, candidatas)
        n = amostra.dados.height
        if n == 0:
            raise NaoEncontrado(f"Nenhum município com todas as candidatas em {ano}.")
        if n < 50:
            raise EntradaInvalida(f"Amostra de {n} municípios: a seleção exige pelo menos 50.")

        def _matrizes() -> tuple[
            npt.NDArray[np.float64], npt.NDArray[np.float64], list[int], list[str]
        ]:
            dados = amostra.dados
            X = dados.select(candidatas).to_numpy().astype(np.float64)
            return (
                X,
                dados.get_column(INDICADOR_Y).to_numpy().astype(np.float64),
                dados.get_column("cod_ibge").cast(pl.Int64).to_list(),
                rotulos_municipios(dados),
            )

        X, y, codigos, rotulos = await asyncio.to_thread(_matrizes)
        constantes = [c for c, desvio in zip(candidatas, X.std(axis=0), strict=True) if desvio == 0]
        if constantes:
            raise EntradaInvalida(f"Candidatas constantes na amostra: {constantes}.")
        resultado: dict[str, Any] = await executar_no_pool(
            worker_selecao_variaveis,
            X, y, candidatas, k, vif_maximo, metodo, criterio, transformacao, top, aninhada,
            codigos, rotulos,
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

"""
Regressão multinível (roadmap 4.4): coleta os escores de um ajuste da PCA com o grupo
(UF ou região) e o centroide de cada município e despacha o ajuste ao pool Julia.
"""

import asyncio
from collections.abc import Sequence
from concurrent.futures.process import BrokenProcessPool
from typing import Any, Final

import numpy as np
import numpy.typing as npt
import polars as pl

from novos_fatores_violencia.core.erros_http import EntradaInvalida, Indisponivel, NaoEncontrado
from novos_fatores_violencia.core.process_pool import executar_no_pool_julia
from novos_fatores_violencia.machine_learning.autocorrelacao_espacial import K_VIZINHOS_PADRAO
from novos_fatores_violencia.machine_learning.mixed_models_regression import GrupoMultinivel
from novos_fatores_violencia.machine_learning.regression_models import (
    TESTS_NORMALIDADE,
    TRANSFORMATIONS,
)
from novos_fatores_violencia.services.consulta_indicadores import IndicadoresBase
from novos_fatores_violencia.services.linear_models_service import (
    coordenadas_municipios,
    rotulos_municipios,
)
from novos_fatores_violencia.workers.multinivel_workers import worker_multinivel

# Abaixo disso a variância entre grupos não tem como ser estimada (5 = as regiões)
MIN_GRUPOS: Final = 5


class MultinivelService:
    def __init__(self, db_repo: IndicadoresBase) -> None:
        self.db = db_repo

    async def ajustar(
        self,
        ano_referencia: int,
        features_x: Sequence[str],
        efeitos_aleatorios: Sequence[str] = ("fator_emprego",),
        grupo: GrupoMultinivel = "uf",
        transformacao: TRANSFORMATIONS = "boxcox",
        reml: bool = True,
        test_norm: TESTS_NORMALIDADE = "shapiro-francia",
        ajuste_pca: str | None = None,
        k_vizinhos: int = K_VIZINHOS_PADRAO,
    ) -> dict[str, Any]:
        df = await self.db.get_fatores(
            ano_referencia=ano_referencia,
            get_nome_municipio=True,
            get_uf=True,
            get_regiao=grupo in ("regiao", "regiao_uf"),
            ajuste_pca=ajuste_pca,
            get_coordenadas=True,
        )
        # 3 níveis: municípios em UFs (o grupo, com as inclinações) e UFs em regiões
        coluna_grupo = "uf" if grupo == "regiao_uf" else grupo
        coluna_superior = "regiao" if grupo == "regiao_uf" else None
        exigidas = [*features_x, "taxa_violencia", "nome_municipio", coluna_grupo]
        # Ordem fixa (código IBGE): partições da validação e permutações do I de Moran
        df = df.drop_nulls(exigidas + ([coluna_superior] if coluna_superior else [])).sort(
            "cod_ibge"
        )
        if df.is_empty():
            alvo = f"o ajuste {ajuste_pca}" if ajuste_pca else "o ajuste padrão"
            raise NaoEncontrado(f"Nenhum dado de modelagem para {alvo} no ano {ano_referencia}.")
        n_grupos = df.get_column(coluna_grupo).n_unique()
        if n_grupos < MIN_GRUPOS:
            raise EntradaInvalida(
                f"{n_grupos} grupos: o modelo multinível exige pelo menos {MIN_GRUPOS}."
            )

        def _matrizes() -> tuple[
            npt.NDArray[np.float64],
            npt.NDArray[np.float64],
            list[str],
            list[str],
            list[int],
            tuple[npt.NDArray[np.float64], npt.NDArray[np.float64]] | None,
            list[str] | None,
        ]:
            return (
                df.select(features_x).to_numpy().astype(np.float64),
                df.get_column("taxa_violencia").to_numpy().astype(np.float64),
                df.get_column(coluna_grupo).cast(pl.String).to_list(),
                rotulos_municipios(df),
                df.get_column("cod_ibge").cast(pl.Int64).to_list(),
                coordenadas_municipios(df),
                (
                    df.get_column(coluna_superior).cast(pl.String).to_list()
                    if coluna_superior
                    else None
                ),
            )

        X, y, grupos, rotulos, codigos, coordenadas, superiores = await asyncio.to_thread(_matrizes)
        try:
            resultado: dict[str, Any] = await executar_no_pool_julia(
                worker_multinivel,
                X,
                y,
                list(features_x),
                grupos,
                list(efeitos_aleatorios),
                rotulos,
                codigos,
                transformacao,
                reml,
                test_norm,
                coordenadas,
                k_vizinhos,
                superiores,
            )
        except BrokenProcessPool:
            raise Indisponivel(
                "O motor do modelo multinível (Julia) não está disponível. Tente mais tarde."
            ) from None
        resultado["metadados"].update(
            ano=ano_referencia,
            ajuste_pca=str(df.get_column("ajuste_pca")[0]),
            grupo=grupo,
        )
        return resultado

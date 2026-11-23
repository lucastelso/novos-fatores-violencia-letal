from collections.abc import Sequence
from typing import Any

from novos_fatores_violencia.core.erros_http import NaoEncontrado
from novos_fatores_violencia.core.process_pool import executar_no_pool
from novos_fatores_violencia.machine_learning.regression_models import (
    COV_TYPES,
    TESTS_NORMALIDADE,
    TRANSFORMATIONS,
)
from novos_fatores_violencia.services.consulta_indicadores import IndicadoresBase
from novos_fatores_violencia.workers.regressao_workers import worker_ols_treinamento


class LinearModelService:
    """
    Serviço que orquestra a coleta de dados (I/O) e delega o cálculo pesado
    a um worker do pool de processos (executar_no_pool).
    """

    def __init__(self, db_repo: IndicadoresBase) -> None:
        self.db = db_repo

    async def get_resultado_regressao(
        self,
        ano_referencia: int,
        features_x: Sequence[str],
        transformacao: TRANSFORMATIONS = "boxcox",
        cov_type: COV_TYPES = "HC3",
        test_norm: TESTS_NORMALIDADE = "shapiro-francia",
    ) -> dict[str, Any]:
        # 1. Coleta assíncrona no banco (I/O bound)
        df = await self.db.get_fatores(ano_referencia=ano_referencia, get_nome_municipio=True)

        # Limpeza de nulos apenas nas colunas que usaremos
        colunas_alvo = [*features_x, "taxa_violencia", "nome_municipio"]
        df_clean = df.drop_nulls(subset=colunas_alvo)

        # Depois do drop_nulls: um ano só com nulos também não tem dados de modelagem
        if df_clean.is_empty():
            raise NaoEncontrado(f"Nenhum dado de modelagem para o ano {ano_referencia}.")

        # 2. Separação de matrizes (Polars -> NumPy)
        X_matrix = df_clean.select(features_x).to_numpy()
        y_matrix = df_clean.get_column("taxa_violencia").to_numpy()

        # Rótulos para o frontend plotar os gráficos
        labels = df_clean.get_column("nome_municipio").to_list()

        # 3. CPU bound: o OLS roda num worker do pool, liberando o event loop
        return await executar_no_pool(
            worker_ols_treinamento,
            X_matrix,
            y_matrix,
            list(features_x),
            labels,
            transformacao,
            cov_type,
            test_norm,
        )

import asyncio
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from typing import Any

from novos_fatores_violencia.machine_learning.regression_models import (
    COV_TYPES,
    TESTS_NORMALIDADE,
    TRANSFORMATIONS,
)
from novos_fatores_violencia.services.consulta_indicadores import IndicadoresBase
from novos_fatores_violencia.services.ml_workers import worker_ols_treinamento


class LinearModelService:
    """
    Serviço que orquestra a coleta de dados I/O e delega
    o cálculo pesado para um núcleo de CPU separado (ProcessPool).
    """
    def __init__(self, db_repo: IndicadoresBase, process_pool: ProcessPoolExecutor) -> None:
        self.db = db_repo
        self.process_pool = process_pool

    async def get_resultado_regressao(
        self,
        ano_referencia: int,
        features_x: Sequence[str],
        transformacao: TRANSFORMATIONS = 'boxcox',
        cov_type: COV_TYPES = 'HC3',
        test_norm: TESTS_NORMALIDADE = 'shapiro-francia'
    ) -> dict[str, Any]:

        # 1. Coleta Assíncrona no Banco (I/O Bound - Muito rápido)
        df = await self.db.get_fatores(ano_referencia=ano_referencia, get_nome_municipio=True)

        # Limpeza de nulos apenas nas colunas que usaremos
        colunas_alvo = [*features_x, 'taxa_violencia', 'nome_municipio']
        df_clean = df.drop_nulls(subset=colunas_alvo)

        if df_clean.is_empty():
            raise LookupError(f"Nenhum dado de modelagem para o ano {ano_referencia}.")

        # 2. Separação de Matrizes (Polars -> NumPy)
        X_matrix = df_clean.select(features_x).to_numpy()
        y_matrix = df_clean.get_column('taxa_violencia').to_numpy()

        # Coletamos os labels para que o frontend consiga plotar os gráficos bonitos
        labels = df_clean.get_column('nome_municipio').to_list()

        # Delegação para o ProcessPoolExecutor (CPU Bound)
        # Isso joga o cálculo da Regressão para OUTRO NÚCLEO do processador,
        # deixando a API FastAPI livre para atender outras requisições.
        loop = asyncio.get_running_loop()

        # Assinatura: run_in_executor(pool, funcao, *argumentos_da_funcao)
        resultados_json: dict[str, Any] = await loop.run_in_executor(
            self.process_pool,
            worker_ols_treinamento,
            X_matrix,
            y_matrix,
            list(features_x),
            labels,
            transformacao,
            cov_type,
            test_norm
        )

        return resultados_json

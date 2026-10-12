import polars as pl
from novos_fatores_violencia.core.repository import FetchFromDB
from novos_fatores_violencia.machine_learning.regression_models import LinearRegressionEngine

class LinearModelService(FetchFromDB, LinearRegressionEngine):

    async def get_resultado_regressao(self, transformacao: str = 'nenhuma'):
        query = """
            SELECT
                taxa_violencia,
                fator_populacao,
                fator_educacao,
                fator_infraestrutura,
                fator_pobreza_desigualdade,
                fator_emprego
                -- recomendo trazer aqui o nome dos municípios se quiser popular o self.labels do seu fit()
            FROM consolidado_modelagem
            """

        df = await self.fetch_as_polars(query)

        x_columns = [
            "fator_populacao", 
            "fator_educacao", 
            "fator_infraestrutura", 
            "fator_pobreza_desigualdade", 
            "fator_emprego"
        ]

        X_matrix = df.select(x_columns).to_numpy()
        y_matrix = df.get_column('taxa_violencia').to_numpy()

        model = await self.fit(
            X=X_matrix,
            y=y_matrix,
            feature_names=x_columns,
            transformation=transformacao
        )

        return {
            'status': 'sucesso',
            'dados': self.extract_api_metrics()
        }
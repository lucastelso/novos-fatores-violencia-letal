import polars as pl
import numpy as np
from scipy import stats
from typing import Dict, Any, Optional, Union, List

# Inicializa a Máquina Virtual da Julia silenciosamente no Python
# A importação direta de `Main` pode ser reportada como "unknown import symbol"
# por ferramentas de análise estática quando a biblioteca não está disponível
# no ambiente de desenvolvimento. Importamos o módulo e acessamos `Main` em
# runtime de forma segura.
try:
    import juliacall
except ImportError:
    juliacall = None

if juliacall is not None:
    jl = juliacall.Main
else:
    jl = None

if jl is not None:
    # Instala/Carrega os pacotes necessários na Julia
    jl.seval('import Pkg; Pkg.add(["MixedModels", "DataFrames", "Arrow"])')
    jl.seval("using MixedModels")
    jl.seval("using DataFrames")
    jl.seval("using Arrow")

class MixedModelEngine:
    """
    Motor Híbrido Python/Julia para Modelagem Multinível (Hierárquica).
    """
    def __init__(self):
        self.modelo_treinado = None
        self.lambda_bc: Optional[float] = None
        self.feature_names: list[str] = []
        
    def _preparar_dados_polars(self, df: pl.DataFrame, target_col: str) -> pl.DataFrame:
        """
        Método privado. Realiza a transformação da variável dependente
        por boxcox e retorna uma série do polars. 
        """
        # get_column retorna uma pl.Series, garantindo array 1D no numpy
        y_array = df.get_column(target_col).to_numpy() + 1

        y_transf, lambda_bc = stats.boxcox(y_array)
        self.lambda_bc = float(lambda_bc)

        return df.with_columns(pl.Series("y_bc", y_transf))

    def fit(
            self, 
            df: pl.DataFrame, 
            target_col: str, 
            efeitos_fixos: Optional[List[str]] = None,
            efeitos_aleatorios: Optional[Union[List[str], str]] = None,
            grupo: str = 'uf'
        ):
        """
        Ajusta o modelo usando MixedModels.jl via Zero-Copy PyArrow.
        """
        df_pronto = self._preparar_dados_polars(df, target_col)
        
        # Ponte Python -> Julia  (via Arrow)
        # Convertemos o Polars para PyArrow Table nativa
        tabela_arrow = df_pronto.to_arrow()
        
        # Injetamos a tabela no ambiente global da Julia
        jl.tabela_python = tabela_arrow
        
        # A Julia lê a tabela Arrow instantaneamente como um DataFrame dela
        # Isso é particularmente eficiente por, teoricamente, não copiar memoria
        # mas apenas passar o endereço do array para que Julia acesse
        jl.seval("df_julia = DataFrame(Arrow.Table(tabela_python))")

        # A sintaxe do MixedModels.jl é idêntica à do pacote lme4 do R:
        # "Y ~ X1 + X2 + (1 | Grupo)" -> Intercepto aleatório
        # "Y ~ X1 + X2 + (1 + X1 | Grupo)" -> Intercepto e Inclinação aleatórios
        
        # ==========================================
        # Montagem dinâmica da fórmula
        # ==========================================
        if efeitos_fixos:
            _efeitos_fixos = " + ".join(efeitos_fixos)
            self.feature_names = efeitos_fixos
        else:
            _efeitos_fixos = "fator_educacao + fator_emprego + fator_infraestrutura + fator_pobreza_desigualdade + fator_populacao"
            self.feature_names = _efeitos_fixos.split(" + ")

        if efeitos_aleatorios:
            if isinstance(efeitos_aleatorios, list):
                str_aleatorios = " + ".join(efeitos_aleatorios)
            else:
                str_aleatorios = efeitos_aleatorios
            _efeitos_aleatorios = f"(1 + {str_aleatorios} | {grupo})"
        else:
            _efeitos_aleatorios = f"(1 | {grupo})"

        formula_julia = f"y_bc ~ {_efeitos_fixos} + {_efeitos_aleatorios}"
        
        jl.formula_str = formula_julia

        # Estimação dos parâmetros por máxima verossimilhança restrita por Julia (mais rápido e estável do que o python)
        # Compila a fórmula e treina o modelo na máquina virtual
        jl.seval("modelo_hierarquico = fit(MixedModel, @formula($formula_str), df_julia)")
        
        # Salva o objeto do modelo Julia no estado da classe Python
        self.modelo_treinado = jl.modelo_hierarquico
        
        return self
    
    def r2_nakagawa_schielzeth(self) -> tuple[float, float]:
        """
        Calcula o R² de Nakagawa para Modelos Mistos usando os componentes 
        de variância extraídos nativamente do MixedModels.jl.
        """
        if self.modelo_treinado is None:
            raise ValueError("O modelo precisa ser treinado antes do R².")
            
        # Variância Residual Pura (Nível 1)
        # varest() retorna a variância sigma^2 do erro no MixedModels.jl
        var_residual = float(jl.seval("varest(modelo_hierarquico)"))
        
        # Variância dos Efeitos Aleatórios (Nível 2 - Grupos)
        # Para evitar problemas com tensores 3D na extração do VarCorr,
        # pedimos a Julia para somar a variância dos blocos de efeitos aleatórios.
        # Em MixedModels.jl, 'modelo.reterms' guarda os tensores de cov.
        # A forma mais estável via FFI é:
        jl.seval("var_aleatoria = sum([sum(abs2, t.λ) * varest(modelo_hierarquico) for t in modelo_hierarquico.reterms])")
        var_aleatoria = float(jl.var_aleatoria)
        
        # Variância dos Efeitos Fixos (Apenas X_beta)
        # Extraímos a matriz de predição fixa: modelmatrix * coeficientes
        jl.seval("predicao_fixa = modelmatrix(modelo_hierarquico) * coef(modelo_hierarquico)")
        pred_fixa = np.array(jl.predicao_fixa) # Convertendo para vetor numpy
        
        # ddof=1 para estimador não-viesado da variância no numpy
        var_fixa = float(np.var(pred_fixa, ddof=1)) 
        
        # A Matemática de Nakagawa
        var_total = var_fixa + var_aleatoria + var_residual
        
        r2_marginal = var_fixa / var_total
        r2_condicional = (var_fixa + var_aleatoria) / var_total
        
        return r2_marginal, r2_condicional

    def extract_api_metrics(self) -> Dict[str, Any]:
        if self.modelo_treinado is None:
            raise ValueError("O modelo multinível não foi treinado.")

        nomes_fixos = list(jl.seval("coefnames(modelo_hierarquico)"))
        valores_fixos = list(jl.seval("coef(modelo_hierarquico)"))
        erros_padrao = list(jl.seval("stderror(modelo_hierarquico)"))
        
        coeficientes = dict(zip(nomes_fixos, valores_fixos))
        stderrs = dict(zip(nomes_fixos, erros_padrao))
        
        # Computando o R² de Nakagawa e Schielzeth
        r2_marg, r2_cond = self.r2_nakagawa_schielzeth()

        payload = {
            "metadados": {
                "transformacao_y": "boxcox",
                "lambda_boxcox": float(self.lambda_bc),
                "n_observacoes": int(jl.seval("nobs(modelo_hierarquico)")),
            },
            "qualidade_ajuste": {
                "r2_marginal": round(r2_marg, 4),      # Efeito fixo puro
                "r2_condicional": round(r2_cond, 4),   # Modelo completo (Fixos + Grupos)
                "aic": float(jl.seval("aic(modelo_hierarquico)")),
                "bic": float(jl.seval("bic(modelo_hierarquico)")),
                "log_verossimilhanca": float(jl.seval("loglikelihood(modelo_hierarquico)"))
            },
            "efeitos_fixos": {
                "coeficientes": {k: float(v) for k, v in coeficientes.items()},
                "erros_padrao": {k: float(v) for k, v in stderrs.items()}
            },
            "efeitos_aleatorios": {
                "matriz_variancia": str(jl.seval("VarCorr(modelo_hierarquico)"))
            }
        }
        
        return payload



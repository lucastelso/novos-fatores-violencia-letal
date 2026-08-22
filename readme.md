

```plaintext
novos-fatores-violencia-letal/
├── .github/workflows/         # CI/CD futuro
├── legado/                    # (Ignorado no .gitignore) Código antigo (Python 3.11, Notebooks)
├── backend/fatores-violencia  # Diretório do projeto Python
│   ├── src/                   # Source code
│   │   ├── api/               # Rotas (endpoints), dependências do FastAPI e middlewares
│   │   ├── core/              # Configurações globais (Pydantic BaseSettings, logging)
│   │   ├── db/                # Modelos SQLAlchemy, migrações (Alembic) e sessões async
│   │   ├── etl/               # Pipelines Polars de carga e limpeza de dados
│   │   ├── ml/                # Classes encapsuladas: PCA, Random Forest, Multilevel Models
│   │   ├── schemas/           # Pydantic models para validação de in/out
│   │   └── main.py            # Ponto de entrada do FastAPI
│   ├── Dockerfile             # Dockerfile otimizado e multi-stage para o backend
│   ├── pyproject.toml         # Configuração moderna gerenciada via uv
│   ├── requirements.in        # Dependências top-level explícitas
│   ├── requirements.txt       # Lockfile gerado pelo `uv pip compile`
│   └── uv.lock                # Lockfile de estado do ambiente do uv
├── frontend/                  # Diretório do projeto React
│   ├── src/
│   │   ├── components/        # Componentes UI reutilizáveis
│   │   ├── hooks/             # Custom hooks (e.g., chamadas de rede com TanStack Query)
│   │   ├── pages/             # Telas do Dashboard
│   │   └── App.tsx
│   ├── package.json
│   ├── vite.config.ts
│   └── Dockerfile             # Dockerfile para buildar React e expor via Nginx
├── infra/                     # Arquivos de infraestrutura e deployment
│   ├── nginx/
│   │   └── nginx.conf         # Configuração do Proxy Reverso
│   └── postgres/
│       └── init.sql           # Setup inicial do banco e usuários de restrição
├── docker-compose.yml         # Orquestração do banco, backend e frontend/proxy
├── .gitignore
└── README.md
```


## Plano de ação


### Banindo o Pandas das regressões normais do statsmodels e statstests

O `statsmodels` possui duas APIs distintas:

1. Formula API (`statsmodels.formula.api`): Usa o pacote patsy por baixo dos panos para ler strings como y ~ x1 + x2. Essa API exige DataFrames do Pandas.Array API (`statsmodels.api`): 

2. A API matricial base. Ela aceita matrizes brutas (np.ndarray).

Para banir o Pandas, será necessario usar a Array API. O único "trabalho" adicional é que, sem as fórmulas, será necessário construir a Matriz de Desenho (Design Matrix) $X$ manualmente. Em álgebra linear, para que o modelo calcule o intercepto ($\beta_0$), será necessário adicionar uma coluna de uns (1) à matriz $X$ (_representando o y ~ X1, X2, X3 ... Xn + 1_)


Exemplo disso sem Pandas:

```python
import polars as pl
import numpy as np
import statsmodels.api as sm
from scipy import stats

def analisar_violencia_letal(df: pl.DataFrame):
    y_col = "taxa_homicidios"
    x_cols = ["desigualdade_gini", "densidade_policial", "idhm"]

    # Conversão Zero-Copy (ou quase) para NumPy
    y = df.select(y_col).to_numpy().ravel()
    X_raw = df.select(x_cols).to_numpy()

    X = sm.add_constant(X_raw)

    modelo = sm.OLS(y, X).fit(cov_type='HC3')
    
    # Substituindo o statstests: Teste de normalidade dos resíduos direto do SciPy
    estatistica_sw, p_valor_sw = stats.shapiro(modelo.resid)
    
    return modelo.summary(), p_valor_sw
```
### Substituíndo o Mixed Model do statsmodels por Julia

A implementação de MixedLM no Python (statsmodels) é notoriamente lenta, frágil e frequentemente falha ao convergir em matrizes muito grandes ou com estruturas de covariância complexas. O Python simplesmente envelopa código C/Fortran, mas a ponte entre eles (o overhead do GIL e da API C do Python) cria gargalos massivos em otimização iterativa (como a maximização do REML).

Por que Julia destrói o Python aqui?

Julia foi projetada com Multiple Dispatch e compilada via LLVM JIT (Just-In-Time). Em Julia, não há a "linguagem lenta de alto nível" chamando a "linguagem rápida de baixo nível". É tudo Julia.

O pacote MixedModels.jl em Julia foi escrito por Douglas Bates — o mesmo estatístico brilhante que criou o lendário lme4 do R. É matematicamente mais robusto, numericamente mais estável e ordens de magnitude mais rápido que o statsmodels.

---
#### Combinação dos coeficientes de inclinação da Regressão para modelos com 2 niveis

$$Y_{ij} = \gamma_{00} + \gamma_{01}W_{1j} + \gamma_{02}W_{2j} + \gamma_{10}X_{1ij} + \gamma_{20}X_{2ij} + \gamma_{30}X_{3ij} + u_{0j} + e_{ij}$$


#### Máxima verossimilhança Restrita para estimação de gamma em modelos com 2 niveis

$$\ln L_{\text{REML}} = -\frac{1}{2} \ln |V| - \frac{1}{2} \ln |X^T V^{-1} X| - \frac{1}{2} (Y - X\hat{\gamma})^T V^{-1} (Y - X\hat{\gamma}) - \frac{n - p}{2} \ln(2\pi)$$

---

Para não jogar o restante do projeto fora, é melhor fazer a integração de sistemas usando a interoperabilidade de memória (FFI).

No Pyton, é possivel usaro `juliacall`, que roda a máquina virtual (runtime) do Julia dentro do processo do Python, compartilhando espaço de memória.


Exemplo do Código de Integração:

```python
import polars as pl
from juliacall import Main as jl
import pyarrow as pa

# Inicializa e carrega pacotes no ambiente Julia
jl.seval('import Pkg; Pkg.add(["MixedModels", "DataFrames", "Arrow"])')
jl.seval("using MixedModels, DataFrames, Arrow")

def ajustar_modelo_multinivel_julia(df_polars: pl.DataFrame):
    # Exporta Polars para a interface PyArrow em memória (sem cópias)
    arrow_table = df_polars.to_arrow()
    
    # Passa a tabela Arrow para o runtime do Julia
    jl.arrow_table_py = arrow_table
    
    codigo_julia = """
    # Consome o objeto Arrow nativamente pelo DataFrames.jl
    df = DataFrame(Arrow.Table(arrow_table_py))
    
    # Modelo RLMM-BC com variância de intercepto para a UF
    modelo = fit(MixedModel, @formula(TAXA_VIOLENCIA ~ POBREZA_DESIGUALDADE + EMPREGO + POPULACAO + EDUCACAO + INFRAESTRUTURA + (1 | UF)), df)
    
    return modelo
    """
    return jl.seval(codigo_julia)
``` 


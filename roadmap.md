Roadmap de Entregas (Sprints)Dividiremos o desenvolvimento em pequenas entregas granulares para manter a sua esteira de commits organizada no Git, mantendo o diretório legado/ isolado.

**Sprint 1**: Fundação, Infraestrutura e Modelagem de Dados (Backend)Inicialização do repositório, configuração do .gitignore, formatação com ruff e tipagem estrita com mypy.Definição do docker-compose.yml base (PostgreSQL + PgAdmin/DBeaver + Backend FastAPI).Modelagem do banco de dados relacional via SQLAlchemy 2.0 (tabelas para variáveis dependentes, socioeconômicas, unidades federativas e metadados do IBGE 2010/2022).Configuração do banco com psycopg 3 (suporte assíncrono nativo de alta performance e suporte a prepared statements).

**Sprint 2**: Engenharia de Dados e Migração (ETL Assíncrono)Desenvolvimento de rotinas assíncronas de carga de dados (Polars -> asyncpg / psycopg via COPY ou bulk inserts).Migração dos dados em formato .parquet do projeto original para o banco de dados PostgreSQL estruturado.Criação de rotinas para ingestão padronizada dos futuros dados do Censo IBGE 2022.

**Sprint 3**: Refatoração Estatística e API (Core da Ciência de Dados)Refatoração dos algoritmos de PCA (Pobreza, Infraestrutura, Educação, Emprego, População).  Reescrita do treinamento dos modelos (RLMM-BC e Random Forest Regressor) em classes modulares orientadas a objetos.Criação de dependências (Depends no FastAPI) para gerenciar o ciclo de vida dos modelos na memória.Construção dos endpoints RESTful assíncronos que devolverão testes de hipótese e predições formatadas em JSON.

**Sprint 4**: Frontend Interativo (React + TypeScript)Configuração do Vite com TypeScript e React.Implementação do gerenciamento de estado (ex: Zustand ou React Query para cache das chamadas HTTP).Criação de componentes isolados para o Dashboard (gráficos com Chart.js ou Recharts, tabelas de coeficientes, mapas cloropléticos dos municípios).

**Sprint 5**: Integração, Proxy Reverso e SegurançaConfiguração do Nginx como proxy reverso para servir o frontend estático e rotear tráfego de /api para o FastAPI.Ajustes finais de segurança em containers (usuários não-root dentro do Docker, read-only file systems nos containers onde for possível).Testes de integração.


### Para o Docker

Base OS: Evitar o Alpine Linux. O Alpine usa musl libc, que causa problemas severos de compatibilidade e lentidão extrema ao compilar dependências em C/Rust (como Polars e NumPy) e binários do Julia. A escolha correta é debian-slim.

Multi-stage Build: Compilaremos as dependências e o sysimage do Julia em uma etapa Builder, transferindo apenas os binários finais para o container de produção.

Isolamento de Privilégios: O serviço rodará sob um usuário non-root, com permissões restritas ao diretório da aplicação e montagens LUKS se necessário na infraestrutura, minimizando a superfície de ataque em caso de brechas na API.



### O que entregar de cada parte



- Nas análises exploratória dos dados, vamos simplesmente disponibilizar os daods do polars coletados no banco para o endpoint externo. No frontend, deve ter 


1. Primeira aba do frontend: estatísticas descritivas de violência e de indicadores socioeconômicos. Se for viável, podemos criar um mapa onde selecionários a variável e ela preenche no mapa, mas aí é foda que precisa do shape de todos os municipios, o que é bem pesado, mas ainda assim é possivel e viável. 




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





### Fazendo Queries no banco



```SQL

SELECT 

    m.cod_ibge, m.uf, c.taxa_violencia, 

    c.fator_populacao, c.fator_educacao, c.fator_infraestrutura, 

    c.fator_pobreza_desigualdade, c.fator_emprego

FROM consolidado_modelagem c

JOIN dim_municipios m ON c.id_dim_municipio = m.id_dim_municipio

WHERE c.ano_referencia = :ano

```

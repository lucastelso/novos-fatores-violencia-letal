# [Novos] Fatores Socioeconômicos da Violência Letal Urbana: uma abordagem multinível e de aprendizado de máquina em municipios brasileiros 

## Resumo

Esse projeto é um remake do meu trabalho de conclusão de curso da especialização em Data Science & Analytics (USP/ESALQ). Contém os resultados da pesquisa feita em 2025 (usando dados de 2010) e da pesquisa atual, utilizando dados do censo de 2022.

## Por que esse projeto é muito superior?

O antigo projeto era excelente como pesquisa acadêmica, mas deficitário como sistema, isto é, ele respondia as perguntas e objetivos propostos, mas sem otimizações dinamicidades. Abaixo, estão as principais melhorias desta versão:

#### 1. Banco de Dados 
O antigo projeto não possuia um banco de dados _stricto senso_, mas uma coleção de tabelas em extensão parquet que serviam de consultas dos dados em suas diversas formas (tratados, consolidados, brutos etc.). Isso foi elimitado para dar lugar a um banco de dados de verdade: o PostgreSQL, funcionando via container docker.

#### 2. Data Wrangling

O projeto antigo fazia uso extensivo da biblioteca Pandas. Apesar da maleabilidade dessa biblioteca, ela é extremamente restrita ao GIL da máquina virtual do Python, o que lhe impede de usar mais de uma thread. Como solução, utilizou-se do Polars, uma biblioteca que, por debaixo dos panos, cria objetos DataFrame em Rust, sendo muito mais performática, controlada, permitindo uma tipagem mais estrita e com uma API mais simples de utilizar.

#### 3. Modelos Estatisticos 

O projeto antigo fazia uso extensivo da api "from_formula" do statsmodels (que esperava um objeto DataFrame do Pandas). O statsmodels ainda é usado para as Regressões Multiplas, com exceção do modelo hierarquico / multinível (MixedModels), mas com a API que recebe matrizes numpy.

A implementação de MixedLM no statsmodels é notoriamente lenta, frágil e frequentemente falha ao convergir em matrizes muito grandes ou com estruturas de covariância complexas. O Python simplesmente envelopa código C/Fortran, mas a ponte entre eles (o overhead do GIL e da API C do Python) cria gargalos massivos em otimização iterativa (como a maximização do REML). 

Para isso utilizou-se o **MixedModels.jl** em Julia, que é superior, estável, ordens de grandeza mais rápido do que o pacote python.

Além disso, a ponte entre Julia e Python é feita com quase 0 copia de memória, graças ao arrow, que passa o endereço do DataFrame Polars para a máquina virtual Julia. 

#### 4. Testes Estatísticos 

O projeto antigo, para testar as hipóteses subjascentes aos modelos estatisticos e de machine learning, fez-se uso extensivo da biblioteca **statstests**, por possuir alguns testes específicos como o Shapiro–Francia para normalidade. O problema é o de que essa biblioteca é feita para ser utilizada com o Pandas e single thread. Esses métodos de interesse foram reescritos com base na lib **scipy** e utilizando arrays numpy.

#### 5. Apresentação dos dados (Frontend)

O uso do matplotlib e seaborn é muito útil em representações estáticas em notebooks, mas para a apresentação em um sistema maior, optou-se por um frontend desacoplado e independente, com TypeScript + Vite + React, visando dinamicidade dos dados.

### Mudanças de Stack Tecnológica

- Python 3.11 --> Python 3.12
- Numpy 1.26 --> Numpy 2.5
- Pandas --> Polars
- .parquet --> PostgreSQL
- memcopy --> arrow
- sm.api.from_formula (DataFrame Pandas) --> sm.api (ndarray numpy)
- sm.mixedmodels --> juliacall 
- matplotlib + seaborn --> TypeScript + React + Vite 



### Banco de dados em outro computador

O dump do banco fica versionado em `infra/postgres/backup_fatores_violencia_*.dump` (formato custom do `pg_dump`, sem dono, privilégios, roles ou senhas).

**Carregar o banco** (máquina nova):

```bash
git clone https://github.com/lucastelso/novos-fatores-violencia-letal.git
cd novos-fatores-violencia-letal
# crie o .env na raiz com POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_DB, DB_HOST e DB_PORT
./infra/postgres/restaurar_banco.sh            # usa o dump mais recente; -y pula a confirmação
```

O script sobe o serviço `postgres_db` do docker-compose (se ainda não estiver rodando), espera o banco ficar pronto e restaura o dump com `pg_restore` em uma única transação. As tabelas do dump que já existirem são apagadas e recriadas; se algo falhar, nada é alterado. Para usar um arquivo específico: `./infra/postgres/restaurar_banco.sh caminho/arquivo.dump`.

**Gerar um novo dump** (com o container do Postgres rodando):

```bash
./infra/postgres/gerar_dump.sh
```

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



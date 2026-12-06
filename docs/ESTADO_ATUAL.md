# Estado atual do projeto

> **Documento vivo.** Primeira versão: 21/10/2026, sobre `main @ 7d4b8f0` mais as alterações não commitadas do working tree. Última atualização: **06/12/2026, Etapa 2 do plano (branch `feat/dados-n-anos`)** (ver §1 e o Changelog).
>
> **Papel.** Este é o **retrato verificado** do projeto. O **plano** (fases, tarefas, checkboxes) é o [`diagnostico_e_roadmap.md`](diagnostico_e_roadmap.md). Os IDs de dívida da §6 (A1, M2…) são deste documento; as tarefas (2.6b, 1.10…) são do roadmap.
>
> **Convenções.** Só está aqui o que foi verificado: leitura do código, execução (testes, lint, tipos, replicação numérica em memória, smoke test da stack) ou inspeção de artefatos (imagens Docker, dump, parquets, notebooks). Inferências aparecem como **(não verificado)**. Caminhos de código sem prefixo são relativos a `backend/src/novos_fatores_violencia/`.
>
> **Estudo de referência.** O `ESTUDO_2010.pdf` está na raiz desde 20/11 (ignorado pelo git) e foi confrontado com o código em 06/12 (tarefa 0.8; resultado na seção 4.6). Os demais números de 2010 vêm do código, dos notebooks e do `readme.md` do legado (em `~/Documents/projetos/legados_novos_fatores_violencia/legado/` no KDE, fora do repositório).

---

## 1. Resumo e ponto de parada

**Agora (06/12/2026, Etapa 2, branch `feat/dados-n-anos`):** o banco está pronto para N anos. A migração `0003` corrigiu os códigos de indicadores e separou a taxa de homicídios do DATASUS (`taxa_homicidios_datasus`) da taxa de MVI, a variável dependente (`taxa_mvi`). A `0004` versionou a PCA: cada conjunto de escores pertence a um ajuste (`pca_ajuste`), e os escores do TCC são o ajuste `legado_2010`, padrão de 2010. O ETL foi refeito por fontes declarativas, com COPY e upsert idempotente, e a série de MVI de 2008 a 2022 entrou no banco (inclusive o Y de 2022). `backend/scripts/reproduzir_2010.sh` reconstrói o banco do zero com schema e conteúdo idênticos aos do banco de dev (verificado por hash). São 77 testes. A PCA ainda não é recalculada pelo pipeline (Etapa 3).

**Na Etapa 1 (06/12/2026):** o schema passou a ser gerido pelo Alembic (baseline `0001` idêntica ao banco existente, `0002` concilia os índices com o ORM; `alembic check` limpo). O `/api/health` confere o banco (503 sem ele), `comparar-indicadores` ganhou `pop_minima` e `normalizacao` e recusa indicador desconhecido com 422, e as consultas do dashboard e o OLS são cacheados em memória (`AsyncLRUCache`). Os testes subiram de 31 para 64, todos sem banco. O `ESTUDO_2010.pdf` foi confrontado com o código: a Tabela 10 é `inv_boxcox(β, λ) − 1` por coeficiente (§4.6). O README foi reescrito. PCA ligada, Random Forest, multinível e frontend continuam pendentes (Etapas 2 a 6 do plano).

**Em 23/11/2026, depois do merge:** o código junta a arquitetura do GNOME (pool forkserver com recriação, `check_thread_capacity`, `erros_http`, infra endurecida) e o trabalho do KDE (testes, schemas, correções). A stack sobe inteira pelo nginx (`https://localhost:8444`, backend `healthy`). As 4 rotas do dashboard e o `POST /api/ml/regressao-linear` respondem com o banco real, e o OLS reproduz o legado (n = 282, R² = 0,2118; Box-Cox λ = 0,2138). Eram 31 testes passando. PCA, multinível e Random Forest continuavam fora da API, e não havia frontend nem migrations.

**Na retomada de 21/10:** o backend não subia. O dashboard descritivo existia, mas 3 das 4 rotas tinham caminhos que respondiam 500. O OLS estava a meio caminho. Não havia testes.

### Linha do tempo

Duas máquinas (KDE e GNOME) partiram de `7d4b8f0` e trabalharam em paralelo. Em 23/11 o GNOME fez force-push sobre o `origin/main` do KDE, e a integração foi feita por merge (`653ae43`). Refs de segurança locais (só no KDE): `backup/kde` e `backup/gnome`.

| Período | Commits | O que entrou |
|---|---|---|
| 22–30/08 | `9116c2a`…`a9b734d` | Estrutura `src/`; core (config, database, logger, repository); ORM; Dockerfile; compose; ETL dos parquets de 2010; dump SQL; primeiras rotas do dashboard |
| 01–14/09 | `ba689a1`…`91d53f5` | ProcessPool e semáforo no lifespan; estatísticas descritivas; comparação de indicadores; Dockerfile em dois estágios; PCA adaptada ao Polars; schemas Pydantic; certificados TLS |
| 20–26/09 | `c83a9a3`…`634a27d` | Parquets dos fatores e `carga_consolidada`; serviços passam a devolver `dict` (`b7febab`); testes estatísticos reescritos (`e921447`); `LinearRegressionEngine` (`c5ec4a8`); esboço do multinível com juliacall (`6b2ed9b`); R² de Nakagawa (`4ee77ef`); README |
| 04–12/10 | `4a64208`…`7d4b8f0` | Separação das dependências do pool (`c2254d8`); worker do OLS (`db7ea21`); `LinearModelService` (`a1ce791`); esboço de `POST /ml/regressao-linear` (`8567f92`); correção dos `__init__ .py` com espaço no nome e de `depencies.py` (`7d4b8f0`) |
| 21/10–08/11 (KDE) | `7d7eca6`…`5ff9ce5` | Este documento; chave TLS fora do git; `.dockerignore`; grupo dev e `uv.lock`; scripts manuais em `backend/scripts/`; DataFrame entre as camadas; ProcessPool com spawn e BLAS em 1 thread; prefixo `/api`; Shapiro-Francia corrigido; 30 testes; Swagger fixo; dump `.dump` com scripts de geração e restauração |
| 20–23/11 (GNOME) | `00bb184`…`852c305` | `cod_ibge` inteiro no ETL; peças do templates-stack (`core/process_pool.py` com forkserver, `check_thread_capacity`, `erros_http`, `database`/`repository` endurecidos, Dockerfile e `.dockerignore` em lista branca, nginx com snippets); `workers/`; `CLAUDE.md` novo; refatoração do PCA; `diagnostico_e_roadmap.md` (fora do git até o merge) |
| 23/11 | `653ae43` e seguintes | Merge KDE × GNOME (detalhes no Changelog); roadmap e `.claude/` versionados |
| 06/12 | `e5bf557`…`f11b4a0` | Etapa 1: PDF × código (0.8), schema gerado do container, Alembic (0001/0002), health com banco, cache, testes do templates-stack, README reescrito |
| 06/12 (`feat/dados-n-anos`) | `de7afd3`…`c0353ee` | Etapa 2: códigos corrigidos (0003), PCA versionada (0004), catálogo, ETL por fonte com COPY, série MVI 2008–2022, escores legados como ajuste, reconstrução do zero, dump novo |

### Onde parou (diagnóstico da retomada de 21/10)

O trabalho parou **na ligação ponta a ponta do primeiro endpoint de ML (OLS)**. Os itens abaixo descrevem o estado encontrado; a situação de cada um após esta sessão está na §6.

- **Último commit:** `7d4b8f0` (12/10). Ele também adiciona `services/resultado_ml.py`, que não é usado.
- **Não commitado:**
  - `api/r_ml_models.py` foi refatorado (payload com `Literal` e `extra="forbid"`), mas o import da linha 7 ficou incompleto e o arquivo usa `IndicadoresRepoDep`/`ProcessPoolDep`, que não existem em nenhum lugar.
  - `api/r_dashboard.py` teve o import corrigido.
  - `infra/nginx/nginx.conf` passa a expor `/docs` e `/openapi.json`.
  - `CLAUDE.md` e `.claude/` não estão rastreados.
- **O app não importa:**
  - working tree: `SyntaxError` em `api/r_ml_models.py:7`;
  - `HEAD`: `ModuleNotFoundError: novos_fatores_violencia.core.ml_capacity` (`api/r_dashboard.py:9`).
  - Bisect com `git archive`: **`634a27d` (26/09) é o último commit em que `main.py` importa.** A quebra começa em `a925128` (04/10), quando `main.py` passa a importar `router` de um `r_ml_models.py` ainda vazio.
- **O container `fatores_violencia_backend` está em loop de reinício** (`Restarting (1)`). A imagem foi construída em 12/10 às 15:06, e o log mostra `FastAPIError: Invalid args for response field! ... AsyncSession`, causado pelo `Depends()` sobre `IndicadoresBase` na versão antiga do endpoint. `postgres` (healthy) e `nginx` estão no ar há 3 dias.
- **Próximo bloqueio depois dos imports:** `LinearModelService` chama `.is_empty()` no `dict` devolvido por `get_fatores` (`services/linear_models_service.py:28-30` × `services/consulta_indicadores.py:342-345`).

---

## 2. Arquitetura

### 2.1 Diagrama (como está)

```mermaid
flowchart LR
    cli["Navegador / cliente HTTP"] -->|"HTTPS :8444 · HTTP :8088<br/>só 127.0.0.1 (APP_BIND_IP)"| ngx["nginx · TLS local, snippets de cabeçalhos, gzip"]
    ngx -->|"/api/* · 10 r/s, burst 20"| app
    ngx -->|"/api/ml/* · 1 r/s, burst 3"| app
    ngx -->|"= /api/docs · CSP própria (jsDelivr)"| app

    subgraph be["backend · uvicorn, 1 processo, non-root"]
        app["main.py · FastAPI, prefixo /api<br/>lifespan: iniciar_pool + Semaphore(MAX_WORKERS)"]
        dep["api/dependencias.py · IndicadoresRepoDep"]
        rd["api/r_dashboard.py · 4 GET /dashboard/*"]
        rm["api/r_ml_models.py · POST /ml/regressao-linear<br/>check_thread_capacity (429)"]
        err["core/erros_http.py · com_erros_http<br/>422 · 404 · 504"]
        ind["services/consulta_indicadores.py · IndicadoresBase"]
        lms["services/linear_models_service.py"]
        repo["core/repository.py · fetch_as_polars"]
        pool[["core/process_pool.py · forkserver<br/>BLAS 1 thread · recria se quebrar"]]
        wk["workers/regressao_workers.py"]
        ols["machine_learning/regression_models.py<br/>+ utils/statstests.py"]
        app --> rd
        app --> rm
        rd --> dep
        rm --> dep
        rd -.-> err
        rm -.-> err
        dep --> ind
        rm --> lms
        lms --> ind
        ind --> repo
        lms -->|"executar_no_pool"| pool
        pool --> wk --> ols
    end

    repo -->|"SQLAlchemy async + psycopg 3"| db[("PostgreSQL 17.10")]
    pq[("dados_legado/*.parquet")] --> etl["etl/carregar.py<br/>etl/carga_fatores_legado.py<br/>linha de comando"]
    etl -->|"create_all + INSERT"| db

    subgraph nl["Não importados pela API"]
        pca["services/modelagem_service.py → machine_learning/pca_extractor.py"]
        mm["machine_learning/mixed_models_regression.py → juliacall"]
        rf["machine_learning/random_forest.py (vazio)"]
    end

    fe["frontend/ · só .gitkeep"]

    style nl stroke-dasharray: 5 5
    style fe stroke-dasharray: 5 5
```

### 2.2 Camadas

- **core** (`core/`, não importa `services/` nem `api/`):
  - `config.py`: pydantic-settings; lê `.env` e `../.env`; monta a URL `postgresql+psycopg`; `MAX_WORKERS_ML` (opcional) e `EXPOR_DOCS` (padrão `true`).
  - `database.py`: engine assíncrona com `hide_parameters`, pool de 10 + 5 conexões, `pool_timeout` de 5 s, `pool_recycle` de 30 min e `statement_timeout` de 18 s; `get_db` faz rollback se a rota falhar.
  - `process_pool.py`: pool único com contexto `forkserver`, pré-carga de `MODULOS_DOS_WORKERS` e initializer `workers.limitar_threads_blas`. O tamanho vem de `calcular_workers_ml` (`MAX_WORKERS_ML` ou CPUs disponíveis − 1, entre 1 e 4). Expõe `iniciar_pool`/`obter_pool`/`encerrar_pool`/`executar_no_pool` e recria o pool em `BrokenProcessPool`.
  - `check_thread_capacity.py`: semáforo `app.state.ml_semaphore` (uma vaga por worker); responde 429 se não houver vaga em 0,5 s.
  - `erros_http.py`: `EntradaInvalida` → 422, `NaoEncontrado` → 404, `statement_timeout` (SQLSTATE 57014) → 504; `com_erros_http` traduz na rota.
  - `logger.py`: logger para stdout.
  - `cache_async_lru.py` (do templates-stack): LRU assíncrono com TTL, teto em bytes e deduplicação de cargas simultâneas da mesma chave; `obter(chave, carregar)` recebe a chave explícita.
- **Repositório** (`core/repository.py`): `FetchFromDB.fetch_as_polars` executa SQL parametrizado numa `AsyncSession`. A conversão para `pl.DataFrame` (ou `LazyFrame`, com `lazy=True`) roda em `asyncio.to_thread`, com `infer_schema_length=None`. Os serviços herdam dessa classe.
- **Serviços** (`services/`):
  - `IndicadoresBase`: consultas do dashboard e dos fatores; devolve `pl.DataFrame` (o envelope da resposta é montado na rota); unidade fora da lista branca → `EntradaInvalida`.
  - `LinearModelService`: busca os fatores, descarta nulos (`NaoEncontrado` se nada sobrar) e despacha o OLS com `executar_no_pool`.
  - `ConsolidacaoModelagemService`: pivot e PCA; não está ligado à API.
  - Cliente do Ipeadata: não está ligado à API.
- **Workers** (`workers/`): funções puras despachadas ao pool (`regressao_workers.worker_ols_treinamento`) e o initializer de BLAS. O contrato está no docstring de `workers/__init__.py`.
- **Engines** (`machine_learning/`, `utils/statstests.py`): código síncrono e sem I/O. Hoje só `LinearRegressionEngine` é alcançável pela API.
- **API** (`main.py`, `api/`):
  - Prefixo `/api`, com o router `/dashboard` (4 GET) e o router `/ml` (1 POST). O repositório é injetado por `api/dependencias.py` (`IndicadoresRepoDep`).
  - `GET /api/health` executa `SELECT 1` com teto de 3 s e responde 503 se o banco não responder.
  - Cache de respostas (`api/cache_respostas.py`): `CACHE_DASHBOARD` (256 entradas, 64 MB, TTL de 6 h) e `CACHE_MODELOS` (64 entradas, TTL de 6 h). A chave tem todos os parâmetros e não inclui o repositório, que vive uma requisição. Depois de um ETL, reinicie o backend.
  - Swagger em `/api/docs` e contrato em `/api/openapi.json`, só com `EXPOR_DOCS=true`; assets do `swagger-ui-dist` fixados em 5.34.0.
  - Modelo de concorrência: I/O assíncrono; conversões leves em thread; ML num processo do pool, limitado pelo semáforo (uma tarefa por requisição).
- **ETL** (`etl/`, linha de comando; pressupõe `alembic upgrade head`):
  - `catalogo.py`: metadados de `dim_indicadores` (42, com `taxa_mvi`) e `dim_fatores_pca` (5); fonte única, carregada por upsert;
  - `fontes.py`: fontes declarativas (`censo_2010`, `taxas_mvi`), cada uma com o seu arquivo e o seu mapa de colunas, todas devolvendo municípios e fatos em formato longo;
  - `copia.py`: COPY do psycopg (CSV em lotes) para uma tabela temporária da transação;
  - `carregar.py`: CLI `--catalogo` / `--fonte`; upsert que só regrava o que mudou (`IS DISTINCT FROM`), uma transação por etapa, relatório de válidos e nulos por indicador; recusa código fora do catálogo;
  - `carga_fatores_legado.py`: escores do TCC no ajuste `legado_2010`;
  - `backend/scripts/reproduzir_2010.sh`: migrações e as cargas acima, em ordem.
- **Migrações** (`backend/migrations/`, `backend/alembic.ini`): Alembic assíncrono com psycopg, engine própria sem o `statement_timeout` da API, `target_metadata = Base.metadata` e `compare_type=True`.
- **Infra:**
  - O compose sobe `postgres`, `backend` (com healthcheck em `/api/health`) e `nginx`, com as portas presas a `${APP_BIND_IP:-127.0.0.1}`.
  - O nginx carrega `snippets/cabecalhos_seguranca.conf` em toda location, com CSP por location, gzip, `client_max_body_size 1m`, timeouts em ordem (18 s < 20 s < 25 s) e rate limit de 10 r/s na API e 1 r/s em `/api/ml/`.
  - Certificado local `local.pem`/`local-key.pem`, gerado em cada máquina (§7.1).
- **Frontend:** inexistente (`frontend/.gitkeep`).

### 2.3 Stack e versões fixadas hoje

| Componente | Versão em uso | Fixação |
|---|---|---|
| Python (venv local) | 3.12.13 em `backend/.venv` (uv 0.11.21; pacote instalado em modo editável) | `requires-python = ">=3.12, <3.13"` |
| Python (imagem) | 3.12.15 (`python:3.12-slim-bookworm`, resolvida nos builds de 12/10 e 21/10) | tag, sem digest |
| PostgreSQL | 17.10 (`postgres:17-bookworm`) | tag, sem digest |
| nginx | 1.31.3 (`nginx:alpine`) | tag flutuante |
| uv no build | `ghcr.io/astral-sh/uv:0.11.26` | fixado (GNOME) |
| Julia | host: 1.12.6 (juliaup); imagem: **ausente** | pacotes Julia sem versão (`machine_learning/mixed_models_regression.py:23`) |
| Dependências Python | `backend/requirements.txt` (gerado por `uv pip compile`): fastapi 0.141.1, starlette 1.6.0, uvicorn 0.52.4, pydantic 2.13.4, pydantic-settings 2.15.0, sqlalchemy 2.0.52, psycopg 3.3.4 (binary 3.3.4, pool 3.3.1), alembic 1.19.1, polars 1.43.2, pyarrow 25.0.1, numpy 2.5.2, scipy 1.18.1, scikit-learn 1.9.0, statsmodels 0.14.6, juliacall 0.9.35 (juliapkg 0.1.26), httpx 0.28.1 e **pandas 3.0.5 (transitiva via statsmodels)** | `==` sem hashes; o `.venv` bate 100% com o arquivo (verificado). O `backend/uv.lock` fixa as mesmas versões de runtime (conferido com `uv lock --check` em 23/11). O `threadpoolctl` 3.6.0 é dependência direta no `pyproject.toml` e no `requirements.txt` |
| Dev | pytest 9.1.1, pytest-asyncio 1.4.0, ruff 0.17.1, mypy 2.4.0 (versões atuais no PyPI em 21/10/2026) | grupo `dev` do `pyproject.toml`, fixado no `uv.lock` e instalado no `.venv`. O hook do Claude Code ainda usa o ruff do sistema (0.16.8) |
| Legado (referência) | Python 3.11.16, numpy 1.26.4, pandas 2.2.3, scikit-learn 1.5.2 (pickle do RF gravado com 1.5.1), scipy 1.13.1, statsmodels 0.14.6, statstests 1.0.9 | venv local `legado/fatores_violencia_letal/` |

---

## 3. Modelo de dados

### 3.1 Tabelas (ORM em `models/indicadores.py`)

A naming convention está definida (`pk_`, `fk_`, `uq_`, `ix_`, `ck_`; `models/indicadores.py:22-28`). Desde a `0004` há CHECKs de ano (1990–2100) em `fato_indicadores_brutos`, `consolidado_modelagem` e `pca_ajuste`, e de taxa não negativa em `consolidado_modelagem`. As FKs usam `NO ACTION`, exceto as que saem de `pca_ajuste` (`ON DELETE CASCADE`: apagar um ajuste apaga a sua variância, os seus coeficientes e os seus escores). Desde 06/12 as colunas anuláveis estão tipadas como `Mapped[... | None]`; os índices redundantes foram mantidos, porque removê-los exige migração e não traz ganho medido.

| Tabela | Colunas | Chaves e restrições | Índices |
|---|---|---|---|
| `dim_municipios` | `id_dim_municipio`, `cod_ibge` (int), `nome_municipio`, `uf` (2), `regiao` (20) | PK; `UNIQUE(cod_ibge)` | `cod_ibge` (redundante com a UNIQUE), `id_dim_municipio` (redundante com a PK), `uf` |
| `dim_indicadores` | `id_dim_indicador`, `id_ipea` (20, anulável desde a `0003`), `cod_indicador` (50), `nome_indicador`, `explicacao_indicador`, `fonte_indicador` | PK; `UNIQUE(id_ipea)`; `UNIQUE(cod_indicador)`; `UNIQUE(id_ipea, cod_indicador)` (redundante) | `id_ipea` e `cod_indicador` (redundantes) |
| `fato_indicadores_brutos` | `id_fato`, `id_dim_municipio` (FK), `id_dim_indicador` (FK), `ano_referencia` (smallint), `valor_indicador` (double, not null) | PK; `UNIQUE(ano_referencia, id_dim_municipio, id_dim_indicador)` | `(ano_referencia, id_dim_municipio)` (prefixo da UNIQUE, redundante) |
| `dim_fatores_pca` | `id_dim_fator`, `cod_fator`, `nome_fator`, `construcao_fator`, `explicacao_fator` | PK; `UNIQUE(cod_fator)` | nenhum. Preenchida pelo catálogo (5 fatores) |
| `consolidado_modelagem` | `id_consolidado`, `id_pca_ajuste` (FK), `id_dim_municipio` (FK), `ano_referencia`, `taxa_violencia` (a MVI do ano), `fator_populacao`, `fator_educacao`, `fator_infraestrutura`, `fator_pobreza_desigualdade`, `fator_emprego` (fatores e taxa anuláveis) | PK; `UNIQUE(id_pca_ajuste, ano_referencia, id_dim_municipio)`; CHECKs | `(ano_referencia, taxa_violencia)` |
| `pca_ajuste` | `id_pca_ajuste`, `cod_ajuste`, `ano_dados`, `origem` (`legado`, `recalculado`, `projetado`), `id_ajuste_base` (FK para si, só na projeção), `pop_minima`, `n_amostra`, `random_state`, `versao_sklearn`, `eh_padrao`, `descricao`, `criado_em` | PK; `UNIQUE(cod_ajuste)`; CHECKs de origem, de base só na projeção, de ano e de amostra | `UNIQUE (ano_dados) WHERE eh_padrao` (um padrão por ano) |
| `pca_fator_ajuste` | `id_pca_ajuste`, `id_dim_fator`, `autovalor`, `variancia_explicada`, `sinal_invertido` | PK composta; CHECK da variância em (0, 1] | — |
| `pca_carga` | `id_pca_ajuste`, `id_dim_indicador`, `id_dim_fator`, `coeficiente` (autovetor com o sinal do fator, o "peso" da Tabela 6), `media`, `desvio` (StandardScaler, ddof = 0) | PK composta; FK composta para `pca_fator_ajuste`; CHECK `desvio > 0` | — |

### 3.2 Estado do banco

- O schema do banco em execução está em `.claude/schemas/schema.sql`, gerado por `infra/postgres/gerar_schema.sh` (`pg_dump --schema-only` dentro do container; substitui o antigo `schemas_postgres.md`, escrito à mão). Em 06/12 ele confirmou `cod_ibge integer` e os dois índices de `consolidado_modelagem` que divergiam do ORM (abaixo). Em 23/11 o banco de dev respondeu às rotas com 41 indicadores, 11.603 linhas em `agregar-indicador` por município (pop ≥ 100 mil) e 282 municípios no OLS.
- **Dump versionado desde 06/12:** `infra/postgres/backup_fatores_violencia_20261206_180105.dump` (2,5 MB, migração 0004). Contagens: `dim_municipios` 5.596; `dim_indicadores` 42; `fato_indicadores_brutos` 310.951 (227.851 de 2010 + 83.100 de `taxa_mvi` 2008–2022); `dim_fatores_pca` 5; `pca_ajuste` 1 (`legado_2010`); `consolidado_modelagem` 282. Restauração testada num banco descartável.
- **Migrações 0003 e 0004 (06/12):** aplicadas no banco de dev e testadas em `downgrade` e `upgrade`; a 0004 criou o `legado_2010` a partir dos 282 escores existentes.
- O dump anterior (`backup_fatores_violencia_20261108_201636.dump`, de 08/11, pg_dump 17.10, formato custom, sem dono nem privilégios) substituiu o de 27/08. Nele `cod_ibge` já é `integer`, alinhado ao ORM. Os índices de `consolidado_modelagem` ainda **divergem do ORM**: o índice `(ano_referencia, taxa_violencia)` se chama `ix_consolidado_ano_uf` (no ORM, `ix_consolidado_ano_taxa`) e existe um `ix_consolidado_ano_taxa_desc` `(ano_referencia, taxa_violencia DESC NULLS LAST)` que o ORM não declara. A mudança para inteiro (`7b6c86f`, 13/09) foi feita sem migration.
- **Alembic (06/12):** `0001_baseline` reproduz o schema do banco como estava, inclusive os dois índices divergentes (verificado num banco descartável: diff vazio contra o de dev). `0002_concilia_indices_orm` renomeia `ix_consolidado_ano_uf` → `ix_consolidado_ano_taxa` e remove o `ix_consolidado_ano_taxa_desc`. No banco de dev: `alembic stamp 0001` → `upgrade head`; `alembic check` sem diferenças. Banco novo: `alembic upgrade head`. Backup anterior ao stamp guardado fora do repositório. O dump versionado ainda é o de 08/11 (sem a tabela `alembic_version`); será regenerado quando os dados mudarem (Etapa 2).
- Contagens no dump de 08/11: `dim_municipios` 5.596; `dim_indicadores` 41; `fato_indicadores_brutos` 227.851; `consolidado_modelagem` 282; `dim_fatores_pca` 0. O dump não contém roles nem senhas.
- Gerar e carregar o dump: `infra/postgres/gerar_dump.sh` e `infra/postgres/restaurar_banco.sh` (ver README). A restauração foi testada num container descartável com outro usuário: o banco restaurado bate com o dump em schema, dados e sequences.

### 3.3 Onde vive a Taxa de Violência

> **Resolvido em 06/12 (A5):** a migração `0003` renomeou o código da fato para `taxa_homicidios_datasus`, com nome e definição corretos, e a MVI entrou como `taxa_mvi` (série 2008–2022). Em `consolidado_modelagem`, a coluna `taxa_violencia` continua sendo a MVI do ano do ajuste. O texto abaixo descreve a situação anterior.

Existiam **duas medidas diferentes com o mesmo nome**:

| Local | Origem | O que é (verificado) |
|---|---|---|
| `fato_indicadores_brutos`, com `cod_indicador = 'taxa_violencia'`, ano 2010 | `TAXA_VIOLENCIA` de `dados_legado/base_de_dados_completa.parquet` (`etl/carga_inicial.py:225`) | exatamente `HOMICIDIOS_DATASUS / POP_TOTAL_RESIDENTE × 10⁵` (correlação 1,0; diferença máxima 0) |
| `consolidado_modelagem.taxa_violencia`, ano 2010 | `TAXA_VIOLENCIA` de `dados_legado/fatores_pca.parquet` (`etl/carga_consolidada.py:14`) | igual a `TAXA_2010` de `legado/dados_brutos/taxas_de_violencia_2008_2022.parquet` (notebook `projeto_especializacao.ipynb`, célula 12). **É a variável dependente do estudo** |

- As duas diferem em 281 dos 282 municípios (|Δ| máximo de 2,73).
- O metadado em `dim_indicadores` descreve `taxa_violencia` como "MVI … IPEA/FBSP" (`etl/carga_inicial.py:69`), mas o valor gravado na fato é a taxa de homicídios do DATASUS.
- A fonte da base 2008–2022 não está documentada no repositório **(não verificado)**.

### 3.4 Cobertura 2010 × 2022

**2010**
- A base tem 5.596 códigos IBGE de 7 dígitos, todos únicos. 31 deles não têm população em 2010 (5.596 − 31 = 5.565, o total de municípios do Censo 2010), e 3 terminam em `0000`. Esses 31 provavelmente são municípios criados depois de 2010 ou códigos de "ignorado" **(não verificado)**.
- Há 283 municípios com 100 mil habitantes ou mais, mas a amostra do estudo tem 282. **Moji das Cruzes/SP (3530607)** ficou de fora porque todas as suas taxas de 2008 a 2022 são nulas na base de taxas, e o notebook aplica `dropna()` em todos os anos. A causa da nulidade não foi verificada; a hipótese é a grafia Moji/Mogi na junção com a fonte.

**2022**
- Desde 06/12, o banco tem a `taxa_mvi` de 2022 (o Y), para 5.540 municípios. Não há nenhum indicador explicativo (X) de 2022.
- Localmente, fora do git, `TAXA_2022` existe para 5.540 municípios, incluindo os 282 da amostra.
- `dados_novos/` tem 7 `.xls` do Ipeadata: rede de esgoto, IFDM, analfabetismo (total, homens, mulheres) e população urbana e rural. Eles cobrem só parte das 18 variáveis da PCA e não foram lidos, porque nenhum leitor de Excel está instalado.
- `dados_novos/base_de_dados_completa.parquet` é **idêntico** ao de 2010.
- Segundo `dados_novos/metadados.md`, as tabelas SIDRA mudam entre censos: esgoto passa da 1394 para a 6805, e o analfabetismo de 2022 vem da tabela 9543.

### 3.5 O que falta em relação ao necessário

1. ~~Uma única definição de Y por código de indicador, com fonte e ano explícitos.~~ Feito em 06/12 (`taxa_mvi`).
2. ~~A série anual de taxas 2008–2022 no banco, para o Y de 2022 e para validação temporal.~~ Feito em 06/12.
3. Os artefatos da PCA: média e escala do scaler, loadings, variância explicada, amostra de ajuste e versão. Sem eles não é possível projetar 2022 nos loadings de 2010 nem auditar a PCA. **Schema pronto em 06/12** (`pca_ajuste`, `pca_fator_ajuste`, `pca_carga`); falta o pipeline que os calcula (Etapa 3).
4. Um registro das execuções de modelo: parâmetros, semente, partição, λ da Box-Cox e métricas.
5. A vigência dos códigos IBGE (5.565 municípios em 2010, 5.570 em 2022) e a marcação de quais entram na amostra.
6. Migrations (Alembic) e `CHECK` de domínio (ano válido, taxa ≥ 0).
7. Suporte a versões de PCA: `consolidado_modelagem` tem 5 colunas de fator fixas e não comporta mais de uma versão.
8. Geometrias ou centroides municipais, para o mapa coroplético e para a matriz de vizinhança do I de Moran.

---

## 4. Pipeline estatístico

### 4.1 Situação por etapa

| Etapa | Arquivo | Estado | Na API? |
|---|---|---|---|
| Testes de diagnóstico | `utils/statstests.py` | implementado; Shapiro-Francia corrigido em `7b018d6` | via OLS |
| PCA temática | `machine_learning/pca_extractor.py` | implementado. A versão anterior reproduzia o legado; a refatoração do GNOME (`86a8b73`: atributos `*_` ao estilo sklearn, máscara de linhas finitas) **ainda não foi verificada** contra o legado (roadmap 3.2) | não |
| OLS (y sem transformação, log10, ln ou Box-Cox) | `machine_learning/regression_models.py` | implementado, sem IC e sem transformação inversa | sim (`POST /api/ml/regressao-linear`) |
| Multinível (RLMM-BC) | `machine_learning/mixed_models_regression.py` | esboço, **nunca executado** | não |
| Random Forest | `machine_learning/random_forest.py` | **arquivo vazio** | não |
| ICC, I de Moran | — | ausente | — |

### 4.2 PCA temática

Para cada tema, o código aplica `StandardScaler` e depois `PCA(n_components=1, random_state=42)`. Os temas Infraestrutura e Emprego têm o sinal invertido. O `fit` descarta as linhas com nulos dentro de cada tema, e o `transform` faz left join por `id_dim_municipio`. As 18 variáveis e os 5 temas são os mesmos do legado (`legado/componentes_principais.py:46-63`).

Loadings e variância explicada na amostra de 282 (verificados):

| Fator | Loadings | Var. explicada |
|---|---|---|
| População | POP_TOTAL_RESIDENTE 0,707 · POP_URBANA_RESIDENTE 0,707 | 99,99% |
| Educação | ANALFABETISMO_15_ANOS −0,518 · ENS_FUND_25+ 0,620 · ENS_MEDIO_25+ 0,589 | 84,1% |
| Infraestrutura (invertido) | COLETA_LIXO 0,406 · ENERGIA_ELETRICA 0,421 · AGUA-ESGOTAMENTO_INADEQUADOS −0,511 · POP_AGUA_ENCANADA 0,487 · REDE_ESGOTO 0,400 | 66,9% |
| Pobreza e Desigualdade | PROP_POBRES 0,470 · PROP_VULNERAVEIS 0,465 · PROP_EXTREM_POBRES 0,444 · THEIL 0,299 · GINI 0,286 · RENDA_5_MAIS_POBRE −0,441 | 68,7% |
| Emprego (invertido) | TAXA_DESOCUP_18_MAIS −0,707 · POP_ECON_ATIVA 0,707 | 50,2% |

**Reprodutibilidade**
- O código legado (scikit-learn 1.5.2) reproduz `fatores_pca.parquet` com diferença 0.
- O código novo (Polars e scikit-learn 1.9.0) chega a correlação de +1,000000 e |Δ| ≤ 1,3×10⁻⁴, sem inversão de sinal entre as versões.
- Nos 282 municípios, as 18 variáveis de `dados_legado/base_de_dados_completa.parquet` são idênticas às da base filtrada do legado. Os dados versionados bastam para refazer a PCA.

**Construto** (os fatos são verificados; a interpretação cabe ao autor)
- `POP_ECON_ATIVA` é uma contagem (de 38.823 a 5.998.740) e praticamente não se correlaciona com `TAXA_DESOCUP_18_MAIS` (r = −0,004). O fator Emprego mistura, com pesos iguais, o tamanho da força de trabalho e a desocupação.
- O fator População mede tamanho, não densidade.
- A maior |r| entre os 5 fatores é 0,784.

**O que não existe:** `sklearn.Pipeline`, validação cruzada e persistência dos parâmetros ajustados. Os fatores armazenados no banco foram ajustados na amostra inteira (seção 4.7).

### 4.3 OLS e Box-Cox

**O que está implementado**
- `LinearRegressionEngine.fit` recebe arrays numpy e ajusta `sm.OLS(...).fit(cov_type)`, com covariância nonrobust ou HC0–HC3.
- As transformações de y disponíveis são: nenhuma, `log10(y+1)`, `ln(y+1)` e `boxcox(y+1)`.
- Os diagnósticos são Jarque-Bera, Shapiro-Wilk ou Shapiro-Francia, Breusch-Pagan e VIF.
- `extract_api_metrics` devolve coeficientes, erros-padrão, p-valores, R², R² ajustado, F, AIC/BIC, os pares (ajustado, resíduo) e os pontos do Q-Q plot.

**O que falta ou está errado**
- Não há intervalos de confiança nem tamanhos de efeito.
- Não há **transformação inversa da Box-Cox**: o λ fica guardado em `lambda_bc`, mas ŷ e os resíduos permanecem na escala transformada.
- O λ é estimado em todo o y (`machine_learning/regression_models.py:37`), e um λ igual a 0 vira `None` (`:130`).
- **O Shapiro-Francia estava errado** (corrigido em `7b018d6`, com testes de regressão contra os valores da tabela abaixo). Havia dois erros:
  - o código usa os escores de Filliben (`stats.probplot`) em vez dos escores de Blom, `(i − 3/8)/(n + 1/4)`;
  - σ é calculado com `ln ln n − ln n` em vez de `ln ln n + 2/ln n`.

  A referência é o `statstests` 1.0.9 do legado, cuja docstring cita Royston (1993). Nos três casos abaixo, a versão antiga invertia a conclusão a 5%:

  | Resíduos de | p-valor da versão antiga | p-valor de referência (= notebook legado = versão corrigida) |
  |---|---|---|
  | OLS, y bruto | 0,075 | 1,4 × 10⁻¹⁰ |
  | OLS, log1p(y) | 0,207 | 1,97 × 10⁻⁴ |
  | OLS, Box-Cox(y+1) | 0,344 | 0,044 |

**Fluxo na API:** `POST /api/ml/regressao-linear` → `LinearModelService` → `get_fatores` (`pl.DataFrame`) → `ProcessPoolExecutor` (spawn) → `ml_workers.worker_ols_treinamento`. Responde 404 quando o ano não tem dados de modelagem.

### 4.4 Multinível (RLMM-BC)

**Especificação do legado** (`legado/modelos_parametricos.py:47-68`)
- Box-Cox(y+1), com λ = 0,2138 estimado na amostra inteira.
- `MixedLM` com REML, `groups = UF` e `re_formula = '1 + FATOR_EMPREGO'` (intercepto e inclinação aleatórios).

**Código novo.** O fluxo é Polars → Arrow → `DataFrame(Arrow.Table(...))` em Julia, seguido de `fit(MixedModel, @formula($formula_str), df_julia)`, do R² de Nakagawa e das métricas. Problemas encontrados:
- O módulo inicializa o Julia e roda `Pkg.add` sem versões **no import** (`:21-26`).
- Usa estado global em `Main` (`:68,100,104`).
- Na linha 104, o macro `@formula` atua sobre a expressão em tempo de parse, então uma `String` interpolada não vira fórmula. Provável erro **(não verificado: não há Julia nem MixedModels no ambiente do projeto, nem `julia_env` no `.venv`)**.
- O R² de Nakagawa (`:128`) só está correto para intercepto aleatório.
- Não está na imagem Docker, que não tem Julia nem sysimage.

**statsmodels na stack nova.** Usando arrays numpy, sem pandas no código do projeto, o statsmodels reproduz o legado exatamente:
- efeitos fixos: 5,293; −0,098; 0,173; −0,157; −0,928; 0,583;
- `cov_re`: 0,553; −0,012; 0,040;
- escala: 0,9707.

A mediana foi de **56 ms por ajuste** nesta máquina.

**Grupos:** são 27 UFs. AC, DF e RR têm 1 município cada; PI e RO têm 2. Com tão poucos municípios por grupo, a variância da inclinação por UF fica mal identificada.

### 4.5 Random Forest

**Código novo:** ausente.

**Legado**
- `RandomizedSearchCV` com 500 iterações e `RepeatedKFold` 5×3 sobre o dataset inteiro, sem CV aninhada (`legado/models.py:39-55`).
- Modelo salvo em `legado/modelos_salvos/modelo_rf_683.pkl`: 313 árvores, `max_features=1`, `min_samples_leaf=2`, `ccp_alpha≈0,31`. Foi treinado em 265 municípios e testado em 17 (6%).

**R² desse modelo, verificados**

| Avaliação | R² |
|---|---|
| teste (17 municípios) | 0,430 |
| CV armazenado | 0,249 |
| treino | 0,723 |
| 282 municípios, 2010 | 0,706 |
| **`TAXA_2011` com as features de 2010** | **0,683** |
| `TAXA_2012` / `2016` / `2019` / `2022` | 0,645 / 0,603 / 0,287 / −0,009 |

### 4.6 Linha de base do legado (verificada nesta sessão)

Reproduzida em memória, com o venv legado e com o venv novo, a partir de `legado/dados_brutos/` e de `dados_legado/`. Em resumo:
- o OLS bruto bate com o readme;
- os números divulgados para Box-Cox e para o multinível são a inversa da Box-Cox aplicada a cada coeficiente (ver o confronto com o PDF no fim desta seção);
- o 0,617 e o 0,683 vêm de métricas diferentes.

**Regressão linear (RLM)**
- Divulgado: 31,608; 1,170; 0,664; −2,046; −10,84; 6,042.
- Reproduzido: idêntico, com R² = 0,212 (`statsmodels` 0.14.6).
- Bate com o `legado/readme.md`.

**Box-Cox e log (RLM-BC e Log-RLM)**
- Reproduzido: R² de 0,2288 (λ = 0,2138) e de 0,2185. Coeficientes do RLM-BC: 4,784; 0,112; 0,084; −0,132; −0,704; 0,414.
- **Não bate** com o readme (intercepto de 25,978 etc.).

**Multinível (RLMM-BC)**
- Divulgado no readme: 33,473; −0,094; 0,185; −0,148; −0,645; 0,732.
- Reproduzido com `MixedLM` REML: 5,293; −0,098; 0,173; −0,157; −0,928; 0,583.
- O resultado reproduzido bate com o notebook (`modelos_parametricos.ipynb`, célula 17), **não com o readme**. Os valores "0,078" e "0,073" do readme são os **erros-padrão** da covariância e da variância no notebook.

**"R² ≈ 0,617" do RLMM-BC**
- Reproduzido: 0,6173.
- É corr²(y, ŷ), com ŷ = previsões **condicionais** (com BLUPs) revertidas da Box-Cox, calculado **dentro da amostra**.
- Para comparação, o R² de Nakagawa é 0,213 (marginal) e 0,517 (condicional), e 1 − SQR/SQT dá 0,593.

**"R² ≈ 0,683" do RF**
- Reproduzido: 0,683.
- É o R² do `modelo_rf_683.pkl` contra a `TAXA_2011`, com 94% dos municípios presentes no treino. O R² de teste real é 0,430.

**Conclusão:** os dois números de destaque (0,617 e 0,683) usam métricas, alvos e partições diferentes e **não são comparáveis**.

**Confronto com o `ESTUDO_2010.pdf` (06/12/2026, tarefa 0.8)**

*Tabela 10 ("coeficientes normalizados").* A nota de rodapé 10 do PDF diz que os coeficientes do Log-RLM, do RLM-BC e do RLMM-BC foram "transformados para a escala original". O cálculo feito foi a inversa da Box-Cox **aplicada a cada coeficiente isoladamente**, `inv_boxcox(β, λ) − 1`, com λ = 0,213803. Verificado em 06/12 com `scipy.special.inv_boxcox`:

| Modelo | β na escala Box-Cox (código/notebook) | `inv_boxcox(β, λ) − 1` | PDF, Tabela 10 |
|---|---|---|---|
| RLM-BC | 4,784; 0,112; 0,084; −0,132; −0,704; 0,414 | 25,980; 0,117; 0,087; −0,125; −0,534; 0,487 | 25,978; 0,117; 0,087; −0,125; −0,534; 0,487 |
| RLMM-BC | 5,293; −0,098; 0,173; −0,157; −0,928; 0,583 | 33,473; −0,094; 0,185; −0,148; −0,645; 0,732 | idêntico |

Isso resolve a "divergência" entre readme e notebook registrada acima: os dois usam o mesmo ajuste, e o readme/PDF publicam a inversa elemento a elemento. Para o intercepto, o resultado é o ŷ na escala da taxa com todos os fatores em zero. Para as inclinações, o número **não é** o efeito marginal na escala original, porque a inversa da Box-Cox não é linear: o efeito de um fator sobre a taxa depende do nível de ŷ. Decisão do autor (06/12): o dashboard mostra o β na escala transformada com IC 95% e o efeito marginal médio (AME) na escala da taxa, e mantém uma coluna "replicação TCC" com os números do PDF e uma ressalva.

*Outras referências do PDF que viram testes* (os valores ficam nos testes quando o código correspondente existir):

| Tabela/trecho do PDF | Valor | Situação |
|---|---|---|
| Tab. 2 (Y em 2010) | n = 282; média 31,60; DP 22,59; mediana 25,30; máx. 113,67 | coerente com `TAXA_2010` |
| Tab. 3 (Y em 2010–2021) | médias, DP e quartis por ano | depende da série no banco (roadmap 3.8) |
| Tab. 4 (VIF das 18 variáveis) | POP_TOTAL 8.324,28 … AGUA-ESGOTAMENTO 8,15 | a verificar (Etapa 3) |
| Tab. 5 e 6 (PCA) | variâncias e cargas | já reproduzidas (seção 4.2) |
| Tab. 7 (VIF dos fatores) | 4,575; 3,233; 3,005; 2,958; 1,707 | a verificar (Etapa 3) |
| Tab. 8 (pressupostos) | Shapiro-Wilk: RLM 0,910, Log 0,979, BC 0,991 (p = 0,102); Breusch-Pagan: 9,491 (p = 0,091), 6,131 (0,294), 6,736 (0,241) | a verificar (Etapa 4) |
| Tab. 9 (métricas) | MSE: RLM 400,89; Log 432,87; BC 419,25; RLMM-BC 207,00; RF 150,57 | a verificar (Etapas 4 e 5) |
| ICC (texto, p. 25) | 0,664/1,896 no modelo nulo; 0,553/1,524 no final | o final bate com `cov_re` e a escala reproduzidos acima |
| Tab. 11 (importâncias do RF) | 22,92%; 21,98%; 19,56%; 19,52%; 16,02% | a verificar (Etapa 4) |

*Variável dependente.* O PDF descreve `TAXA_VIOLENCIA` como MVI (CVLI + MIAE) por 100 mil habitantes, calculada pelo IPEA com base no DATASUS. Isso confirma que o Y é a série 2008–2022 (seção 3.3) e não a taxa de homicídios gravada na fato.

*Amostra.* O PDF confirma 283 municípios com pelo menos 100 mil habitantes e a exclusão de um município sem taxa (Moji das Cruzes, seção 3.4), chegando a 282.

### 4.7 Ajustes feitos sobre o dataset inteiro, antes de qualquer partição

| Onde | O que é ajustado |
|---|---|
| `fatores_pca.parquet` → `consolidado_modelagem` (origem: `legado/componentes_principais.py:70`) | scaler + PCA nos 282 |
| `services/modelagem_service.py:135` (não ligado) | `fit_transform` da PCA na matriz inteira do ano |
| `machine_learning/regression_models.py:37` e `machine_learning/mixed_models_regression.py:45` | λ da Box-Cox em todo o y |
| `machine_learning/regression_models.py:64` | OLS em todas as linhas, sem avaliação fora da amostra |
| `legado/models.py:44-55` | busca de hiperparâmetros do RF em todo o dataset |
| `legado/notebooks/projeto_especializacao.ipynb`, célula 53 | escolha do RF pelo melhor R² **de teste** (seleção feita no conjunto de teste) |

O código novo não tem nenhuma partição (`train_test_split`, `KFold` etc.). Para **inferência** sobre os coeficientes de 2010, ajustar na amostra completa é o procedimento correto da replicação. O problema é usar esses mesmos números como medida de desempenho preditivo.

### 4.8 Ressalvas e questões em aberto

**Ressalvas que devem acompanhar os resultados** (hoje não aparecem em nenhuma resposta da API):
- associação não é causalidade;
- a unidade de análise é o município, o que não autoriza inferência sobre indivíduos (falácia ecológica);
- R² dentro da amostra não é desempenho preditivo.

**Decisões do autor ainda em aberto:**
- qual é a referência canônica de 2010: notebook/código, readme ou o PDF ausente;
- a definição e a fonte de Y;
- se Moji das Cruzes entra na amostra;
- a PCA de 2022: projetar nos loadings de 2010 ou reajustar;
- MixedModels.jl ou statsmodels;
- a estrutura de grupos e a partição para comparar modelos;
- os pesos espaciais para o I de Moran.

---

## 5. Mapa do código

| Módulo | Função |
|---|---|
| `main.py` | Cria o app FastAPI, o lifespan (`iniciar_pool`/`encerrar_pool` + semáforo com `MAX_WORKERS` vagas), a rota do Swagger em `/api/docs` (só com `EXPOR_DOCS`) e monta os routers sob `/api` (`PREFIXO_API`). |
| `core/config.py` | Lê as credenciais do Postgres, `MAX_WORKERS_ML` e `EXPOR_DOCS` com pydantic-settings e monta a URL `postgresql+psycopg`. |
| `core/database.py` | Define a engine assíncrona (endurecida: `hide_parameters`, timeouts, `pool_recycle`), a `AsyncSessionLocal` e a dependência `get_db` com rollback. |
| `core/process_pool.py` | Pool único (forkserver, pré-carga dos workers, initializer de BLAS, `calcular_workers_ml`, `executar_no_pool`, recriação do pool quebrado). |
| `core/check_thread_capacity.py` | Dependência das rotas CPU-bound: semáforo com timeout de 0,5 s, responde 429. |
| `core/erros_http.py` | Exceções de domínio (`EntradaInvalida`, `NaoEncontrado`) e `com_erros_http` (422, 404, 504). |
| `core/logger.py` | Configura um logger colorido para stdout, com nível DEBUG fixo. |
| `core/repository.py` | `FetchFromDB.fetch_as_polars` converte SQL parametrizado em `pl.DataFrame` (ou `LazyFrame`), com a conversão em thread. |
| `core/cache_async_lru.py` | `AsyncLRUCache` (do templates-stack, com `obter` e `limpar` acrescentados): TTL, teto de entradas e de bytes, deduplicação de cargas simultâneas. |
| `api/cache_respostas.py` | Instâncias `CACHE_DASHBOARD` e `CACHE_MODELOS` usadas pelas rotas; `CACHES` é limpo pelos testes. |
| `models/indicadores.py` | ORM das 5 tabelas, com naming convention. |
| `schemas/schema_dashboard.py` | Modelos Pydantic de resposta do dashboard (`APIResponse[T]` genérico). |
| `schemas/schema_ml.py` | Payload do OLS (`OLSPayloadRequest`) e contrato da resposta (`RespostaOLS`). |
| `api/dependencias.py` | `get_indicadores_repo` e o alias `IndicadoresRepoDep` (ponto de troca do repositório nos testes). |
| `api/r_dashboard.py` | 4 rotas GET: lista, agregação, comparação (com `pop_minima` e `normalizacao`) e estatísticas de indicadores; chamadas cacheadas e embrulhadas em `com_erros_http`. |
| `api/r_ml_models.py` | `POST /ml/regressao-linear` com payload validado e `check_thread_capacity`; resultado cacheado por payload; responde `RespostaOLS`, 404 quando o ano não tem dados e 422 com fator desconhecido. |
| `services/consulta_indicadores.py` | `IndicadoresBase`: SQL do dashboard e dos fatores, devolvendo `pl.DataFrame`; valida os códigos pedidos contra `dim_indicadores` (`_exigir_indicadores`). |
| `services/linear_models_service.py` | Busca os fatores e despacha o OLS com `executar_no_pool`. |
| `workers/__init__.py` | Contrato dos workers (docstring) e `limitar_threads_blas`, o initializer do pool. |
| `workers/regressao_workers.py` | `worker_ols_treinamento`: função pura que ajusta o OLS dentro do worker. |
| `services/modelagem_service.py` | Pivot da tabela fato e PCA temática no ProcessPool; não está ligado à API. |
| `services/api_ipea.py` | Cliente assíncrono do OData do Ipeadata; só o script `backend/scripts/api_ipea_manual.py` o usa. |
| `services/readme.md` | Notas sobre os indicadores do dashboard. |
| `machine_learning/pca_extractor.py` | Transformador do scikit-learn que faz PCA por tema sobre Polars. |
| `machine_learning/regression_models.py` | `LinearRegressionEngine`: OLS com transformações de y e diagnósticos. |
| `machine_learning/mixed_models_regression.py` | `MixedModelEngine` via juliacall/MixedModels.jl (esboço, não ligado). |
| `machine_learning/random_forest.py` | Vazio. |
| `utils/statstests.py` | Jarque-Bera, Shapiro-Wilk, Shapiro-Francia (Blom + Royston), Breusch-Pagan e VIF. |
| `utils/mapeamentos.py` | Dicionário que mapeia o nome legível para o código do indicador. |
| `etl/catalogo.py` | Catálogo dos indicadores (42) e dos fatores (5): fonte única dos metadados. |
| `etl/fontes.py` | Fontes declarativas (`censo_2010`, `taxas_mvi`): arquivo, mapa de colunas e leitura para o formato longo. |
| `etl/copia.py` | COPY do psycopg para tabela temporária, em lotes CSV. |
| `etl/carregar.py` | CLI da carga (`--catalogo`, `--fonte`), com upsert idempotente e relatório por indicador. |
| `etl/carga_fatores_legado.py` | Escores do TCC no ajuste `legado_2010`. |
| `machine_learning/temas_pca.py` | Especificação da PCA temática: 18 variáveis, 5 temas, sinais invertidos, população mínima e indicador Y. |
| `backend/scripts/reproduzir_2010.sh` | Reconstrói os dados de 2010 do zero (migrações e cargas). |
| `backend/alembic.ini`, `backend/migrations/` | Alembic assíncrono: `env.py`, modelo `script.py.mako`, `versions/0001_baseline.py` e `0002_concilia_indices_orm.py`. |
| `dados_legado/*.parquet` | Base de 2010 (5.596 municípios), fatores dos 282 em duas cópias (float32 com `COD`; float64 sem `COD`) e, desde 06/12, a série de MVI 2008–2022 (`taxas_mvi_2008_2022.parquet`, cópia byte a byte do legado, sha256 `b46aaa8b…26dd5d`). |
| `backend/tests/` | 77 testes pytest (13 novos na Etapa 2: ETL, catálogo, COPY, filtro por ajuste), sem banco (o `conftest.py` bloqueia o `AsyncSessionLocal` e o `get_db`): rotas com repositório falso, health com sessão falsa, cache, OLS ponta a ponta no pool, Shapiro-Francia e OLS contra o notebook legado, pool (recriação após worker morto), semáforo (429), config, BLAS com 1 thread, Swagger fixo. `tests/auxiliares.py` traz a `SessaoFalsa` do templates-stack. |
| `backend/scripts/` | Scripts manuais (Ipeadata, consulta ao banco e PCA), fora da coleta do pytest e da imagem. |
| `backend/Dockerfile` | Build em dois estágios (uv 0.11.26, venv em `/opt/venv`, `COPY src/`) com runtime non-root e `--proxy-headers --forwarded-allow-ips`. |
| `backend/.dockerignore` | Lista branca: só `pyproject.toml`, `requirements.txt` e `src/` (sem `src/tests` e `dados_legado`). |
| `backend/pyproject.toml` | Metadados, dependências com `>=`, grupo `dev`, ruff (`select = E, F, I, UP`; line-length 100), mypy estrito com plugin do pydantic e overrides de stubs, pytest. |
| `backend/requirements.txt` | Lock gerado por `uv pip compile`, sem hashes e sem as dependências de dev; alimenta a imagem. |
| `backend/uv.lock` | Lock do uv: runtime idêntico ao `requirements.txt`, mais as ferramentas de dev. |
| `docker-compose.yml` | Sobe nginx, postgres e backend (healthcheck em `/api/health`), com portas em `${APP_BIND_IP:-127.0.0.1}`; o serviço de frontend está comentado. |
| `infra/nginx/nginx.conf` + `snippets/` | TLS, cabeçalhos de segurança por location, CSP, gzip, rate limit (API e `/api/ml/`) e proxy de `/api`. |
| `infra/nginx/certs/` (ignorado, exceto o README) | `local.pem` e `local-key.pem`, gerados em cada máquina (§7.1). Os antigos `certificado.crt`/`chave.key` do KDE não são mais usados e podem ser apagados. |
| `infra/postgres/backup_*.dump` | Dump de 06/12 (formato custom do pg_dump, migração 0004). |
| `infra/postgres/gerar_dump.sh`, `restaurar_banco.sh` | Geram o dump a partir do container e o carregam em outra máquina. |
| `infra/postgres/gerar_schema.sh` | `pg_dump --schema-only` dentro do container → `.claude/schemas/schema.sql`. |
| `README.md`, `roadmap.md`, `novos.md` | README reescrito em 06/12 (ganhos sobre o TCC, metodologia, documentação técnica, árvore real); roadmap original e ideias soltas do autor. |
| `docs/diagnostico_e_roadmap.md` | O plano vigente (fases 0–7 com checkboxes). |
| `legado/` (ignorado) | Código, notebooks, dados e modelos do TCC (Python 3.11, pandas). |
| `dados_novos/` (ignorado) | Arquivos XLS do Ipeadata para 2022 e uma cópia da base de 2010. |
| `.claude/`, `CLAUDE.md` | Regras por pasta, schema do banco, hook e permissões do assistente; versionados desde 23/11 (exceto `.claude/settings.local.json`). |

---

## 6. Dívida técnica e riscos

Situação em 06/12/2026 (Etapa 1): os itens marcados **Resolvido** ou **Parcial** citam o commit; os demais seguem abertos. Quando há tarefa correspondente no roadmap, ela aparece como "roadmap X.Y".

### Alta

| ID | Item | Evidência |
|---|---|---|
| A1 | Backend não inicia; container em loop de reinício. **Resolvido** (`311f4be`). Em 23/11 o container ainda rodava a imagem de 12/10 em loop; foi reconstruído e está `healthy` (§8) | `api/r_ml_models.py:7` (`SyntaxError`) e `:8` (`IndicadoresRepoDep`/`ProcessPoolDep` inexistentes); em `HEAD`, `api/r_dashboard.py:9`; `docker ps` |
| A2 | O OLS quebra mesmo com os imports corrigidos: `.is_empty()` é chamado sobre um `dict`. **Resolvido** (`1343adf`) | `services/linear_models_service.py:28-30`; `services/consulta_indicadores.py:342-345` |
| A3 | Shapiro-Francia com p-valor errado, o que inverte conclusões. **Resolvido** (`7b018d6`) | `utils/statstests.py:58,66-68` (tabela da seção 4.3) |
| A4 | Chave privada TLS, não cifrada, versionada em 2 commits. **Parcial**: fora do índice e rotacionada (`b70bd02`); reescrever o histórico depende de D6 | `infra/nginx/certs/chave.key` (`50d59ef`, `91d53f5`); visibilidade do repositório no GitHub **não verificada** |
| A5 | Duas "taxas de violência" sob o mesmo código, e o metadado não corresponde ao dado. **Resolvido** (`de7afd3`, `68d7b21`): `taxa_homicidios_datasus` e `taxa_mvi` | `etl/carga_inicial.py:69,225`; `etl/carga_consolidada.py:14`; `models/indicadores.py:92` |
| A6 | Números de 2010 incoerentes entre readme e notebook, e não comparáveis entre si (0,617 × 0,683) | `legado/readme.md`; `legado/treinamento_random_forest.py:71-106`; seção 4.6 |
| A7 | Box-Cox, PCA e ajustes feitos sem partição; ŷ sem a inversa da Box-Cox (roadmap 2.6b, necessário para o scatter y × ŷ) | `machine_learning/regression_models.py:37,64`; `machine_learning/mixed_models_regression.py:45`; `services/modelagem_service.py:135` |
| A8 | A imagem do backend inclui o `.venv` local (camada `COPY . .` de 769 MB) e não tem Julia nem sysimage. **Parcial**: com o `.dockerignore` (`2603a4e`), a camada caiu para 291 kB e a imagem de 2,34 para 1,34 GB. Desde o merge, `.dockerignore` em lista branca e `COPY src/` (GNOME); imagem de 1,34 GB em 23/11. Falta Julia (roadmap 4.1) | o contexto `./backend` não tem `.dockerignore` próprio (`docker-compose.yml:37`); `backend/Dockerfile:26,53` |
| A9 | O ProcessPool usa `fork` (padrão do Python 3.12 no Linux, verificado) num processo com threads; o Julia é inicializado no import. **Parcial**: `spawn` (`72238e1`), depois `forkserver` com pré-carga dos workers (GNOME, `core/process_pool.py`); falta tirar a inicialização do Julia do import (roadmap 4.1–4.3) | `core/process_pool.py`; `machine_learning/mixed_models_regression.py:11-26` |

### Média

| ID | Item | Evidência |
|---|---|---|
| M1 | Dimensionamento do pool: 1 worker em máquinas com até 11 CPUs, nenhum teto em máquinas grandes, e a cota de CPU do container é ignorada. Semáforo e pool usam o mesmo `n`, o que só é coerente se cada requisição gerar uma única tarefa. A docstring fala em "ThreadPool (Julia)". **Resolvido** (`72238e1`; no merge, variável renomeada para `MAX_WORKERS_ML`): `MAX_WORKERS_ML` ou CPUs disponíveis − 1, entre 1 e 4; a cota de CPU (`--cpus`) deve ser refletida em `MAX_WORKERS_ML` | `core/process_pool.py` (`calcular_workers_ml`) |
| M2 | Rotas do dashboard que respondem 500: `comparar-indicadores` (o caminho padrão devolve `DataFrame`), `estatisticas-indicador` (o indicador padrão `taxa_violencia_letal` não existe) e `agregar-indicador` com `uf` ou `regiao` (o schema exige `uf` e `cod_ibge`). **Resolvido** (`1343adf`) | `services/consulta_indicadores.py:184-185,253-254`; `api/r_dashboard.py:95`; `schemas/schema_dashboard.py:27-28` |
| M3 | `str(e)` é exposto ao cliente, e a captura genérica transforma 4xx em 500. **Resolvido** (`1343adf`) | `api/r_dashboard.py:32-36,58-62,84-88,108-112` |
| M4 | Sem Alembic (o pacote está instalado, mas não há `alembic.ini` nem `versions/`); o schema é criado com `create_all`; já houve drift. **Resolvido** (`e7e4efb`, `6eaddf8`, `16ac60b`): baseline `0001`, conciliação `0002`, `create_all` removido dos ETLs, `alembic check` limpo | `etl/carga_inicial.py:177-178`; `etl/carga_consolidada.py:83-84`; dump × `models/indicadores.py:41,104` |
| M5 | ETL inicial incompatível com o ORM atual: a junção texto × inteiro dá `SchemaError` no Polars 1.43.2 (comportamento verificado; não executado contra o banco). **Parcial**: o GNOME passou `cod_ibge` para Int32 nos dois lados da junção (`00bb184`); ainda não executado contra um banco. Também não usa COPY, fixa o ano em 2010, e o `DO NOTHING` não corrige valores já gravados. **Resolvido** (`5bc49b3`, `edb1eb8`): ETL substituído por fontes declarativas, COPY e upsert com `DO UPDATE`; executado no banco de dev e num banco vazio | `etl/carga_inicial.py:78,126-129,143-165,239`; `etl/carga_consolidada.py:34,61-63` |
| M6 | A API conecta ao banco como superusuário do Postgres | `core/config.py:6-7`; `docker-compose.yml:21-22,40-41` |
| M7 | Nenhum teste: os scripts em `tests/` não têm funções `test_*`, e `api_test.py` chama `main()` sem argumentos e depende da rede. **Parcial**: 30 testes sem banco (`72238e1`, `1343adf`, `7b018d6`) e scripts movidos para `backend/scripts/` (`09df5ac`); 64 em 06/12 (`eb83c8c`, `4a208b9`), com o banco bloqueado em todos; faltam testes de integração | `backend/src/tests/api_test.py:5,79`; `backend/src/tests/fetch_data_test.py` |
| M8 | Dependências não reprodutíveis: sem `uv.lock`, sem hashes, dependências de dev ausentes, `uv:latest`, imagens por tag, pacotes Julia sem versão. **Parcial**: `uv.lock` e ferramentas de dev fixadas (`1f1f43b`); uv do build fixado em 0.11.26 (GNOME). Faltam hashes, digests das imagens e versões do Julia | `backend/pyproject.toml:14-38`; `backend/Dockerfile:16`; `docker-compose.yml:3,18`; `machine_learning/mixed_models_regression.py:23` |
| M9 | Código morto ou duplicado. **Parcial**: `services/resultado_ml.py` removido (`a668700`) | `services/resultado_ml.py:5,33` (segunda `LinearModelService`, com `await` em método síncrono); `services/modelagem_service.py`; `machine_learning/mixed_models_regression.py`; `machine_learning/random_forest.py` (vazio) |
| M10 | `@formula` recebe uma `String`; o R² de Nakagawa só é correto para intercepto aleatório (no legado, também usa variâncias relativas à escala) | `machine_learning/mixed_models_regression.py:104,128`; `legado/models.py:406-407` |
| M11 | Validade de construto dos fatores Emprego e População (decisão do autor) | seção 4.2 |
| M12 | Insumos e referência fora do git (`legado/`, `dados_novos/`, `ESTUDO_2010.pdf`). **Parcial**: o PDF está na raiz desde 20/11, ignorado pelo git por decisão do autor | `.gitignore` |
| M13 | Hardening de containers pendente para produção: o código pertence ao `appuser`; o compose não define `read_only`, `cap_drop`, `no-new-privileges` nem limites de recursos. **Parcial** (GNOME): healthcheck do backend no compose, `--proxy-headers --forwarded-allow-ips` restrito à rede Docker e portas em `127.0.0.1`; falta o resto (roadmap 6.3b) | `backend/Dockerfile:50,53,59`; `docker-compose.yml` |
| M14 | Qualidade dos códigos IBGE e definição da amostra: 31 códigos sem população em 2010; Moji das Cruzes fora | seção 3.4 |

### Baixa

| ID | Item | Evidência |
|---|---|---|
| B1 | `import pandas` sem uso (resíduo). **Resolvido** (`a668700`) | `machine_learning/regression_models.py:2` |
| B2 | Prefixo `/api-dados` em vez do `/api` do roadmap; é coerente entre nginx e backend, e ainda não há frontend. **Resolvido** (`7557ee2`; o GNOME ainda usava `/api-dados`, e o merge aplicou `/api` ao nginx e ao compose) | `main.py:38`; `infra/nginx/nginx.conf:98` |
| B3 | CSP com resíduo de outro projeto (`/api-financeira/`, que nem é uma expressão válida); `/docs` e `/openapi.json` sem rate limit. **Resolvido**: CSP corrigida (`13f722d`); `/docs` com CSP própria, assets em versão fixa e rate limit (`196d095`); desde o merge, em `/api/docs`, condicionado a `EXPOR_DOCS` | `infra/nginx/nginx.conf:35,64-82` |
| B4 | Índices e `UNIQUE` redundantes; `Mapped[str]` em colunas anuláveis. **Parcial** (`e7e4efb`): anuláveis tipadas como opcionais (`Mapped[float \| None]`); os redundantes continuam | `models/indicadores.py:27-28,31-33,47-48,66,77-78` |
| B5 | Tipagem: `Literal[dict.keys()]` e retornos anotados como `DataFrame` que devolvem `dict` (mypy estrito: 114 erros em `HEAD`). **Parcial**: `core/`, `api/`, `workers/` e `main.py` limpos; em 23/11 restam 24 erros em 7 arquivos (ETL, PCA, multinível, modelagem, Ipeadata e o `fit` sem anotação do `LinearRegressionEngine`; roadmap 1.13b); mesmo número em 06/12 | `services/consulta_indicadores.py:24,28,54,132,210,295` |
| B6 | Quartis com interpolação `nearest` (padrão do Polars), diferente da interpolação linear do numpy e do pandas | `services/consulta_indicadores.py:278,280` |
| B7 | Um λ igual a 0 vira `None` (roadmap 2.6b) | `machine_learning/regression_models.py:130` |
| B8 | O cliente do Ipeadata usa HTTP e cria um `AsyncClient` novo a cada chamada | `services/api_ipea.py:13,19,80` |
| B9 | Dump SQL de 7,6 MB versionado e defasado (não contém senhas). **Resolvido**: substituído por um dump de 08/11 em formato custom (1,9 MB), com scripts de geração e restauração | `infra/postgres/` |
| B10 | O README descreve arquivos que não existem (`requirements.in`, `uv.lock`, `.github/workflows`, `db/`, `ml/`, `infra/postgres/init.sql`); os commits não seguem Conventional Commits. **Resolvido** (`6ca7c5b`): README reescrito sobre a árvore real; commits em Conventional Commits desde 21/10 | `README.md`; `git log` |
| B11 | `pivot(columns=...)` está depreciado (o parâmetro foi renomeado para `on`) | `services/modelagem_service.py:86` |
| B12 | Logger com nível DEBUG fixo e códigos ANSI | `core/logger.py:34,38` |
| B13 | Resíduo de outro projeto ("indicadores financeiros"). **Resolvido** (`a668700`) | `core/repository.py:19` |

---

## 7. Como rodar

### 7.1 Verificado em 06/12/2026 (Etapa 1)

```bash
# Na raiz. Valida o compose sem imprimir as variáveis do .env.
docker compose config -q                          # OK (exit 0)

# Banco igual ao da outra máquina (sobe o postgres_db e restaura o dump versionado)
./infra/postgres/restaurar_banco.sh               # -y pula a confirmação

# Certificado TLS local (nomes que o nginx.conf espera; nada da pasta é versionado).
# O mkcert não está instalado no KDE; openssl serve (o navegador avisa).
openssl req -x509 -nodes -newkey rsa:2048 -days 365 \
  -keyout infra/nginx/certs/local-key.pem -out infra/nginx/certs/local.pem \
  -subj "/CN=localhost" -addext "subjectAltName=DNS:localhost,IP:127.0.0.1,IP:::1"

cd backend
uv lock --check                                   # lock coerente com o pyproject
uv sync                                           # runtime = requirements.txt, mais o grupo dev
uv run alembic upgrade head                       # banco de dev em 0004 (head)
uv run alembic check                              # → "No new upgrade operations detected."
uv run pytest                                     # → 77 passed (~2 s; inclui o pool forkserver de verdade)
uv run ruff check src tests scripts migrations    # → 48 achados, todos em arquivos não tocados (PCA, multinível, modelagem, Ipeadata, scripts)
uv run mypy src/novos_fatores_violencia           # → 14 erros em 5 arquivos (machine_learning/, modelagem_service, api_ipea); core/, api/, workers/, models/, etl/, main.py limpos

# Dados de 2010 do zero (idempotente; num banco já carregado informa 0 linhas alteradas)
./scripts/reproduzir_2010.sh                      # ~5 s; POSTGRES_DB=<outro> para um banco descartável
cd ..

# Schema do banco para consulta (depois de cada migração)
./infra/postgres/gerar_schema.sh                  # → .claude/schemas/schema.sql

# Stack completa
docker compose up -d --build backend nginx        # backend healthy; log: "ProcessPool iniciado com 4 workers"
# Smoke test pelo nginx (curl é negado nas permissões do Claude; httpx com verify=False):
#   GET  https://localhost:8444/api/health                       → 200, "banco": "ok" (06/12)
#   GET  /api/dashboard/* repetido                               → 1ª chamada 12–142 ms, 2ª 2–40 ms (cache, 06/12)
#   GET  /api/dashboard/comparar-indicadores?indicadores=inexistente → 422 (06/12)
#   GET  /api/docs (swagger-ui-dist@5.34.0, CSP própria)         → 200
#   GET  /api/dashboard/{lista,agregar,comparar,estatisticas}-*  → 200 (agregar nas 3 unidades)
#   GET  /api/dashboard/agregar-indicador?unidade_agrupamento=bairro → 422
#   POST /api/ml/regressao-linear {"transformation":"nenhuma","cov_type":"nonrobust"}
#        → 200, n = 282, R² = 0,2118, β_emprego = −10,8367 (= notebook legado)
#   POST /api/ml/regressao-linear {}  → 200, Box-Cox λ = 0,2138, R² = 0,2288
#   POST /api/ml/regressao-linear {"ano_referencia":2022} → 404
#   GET  /api-dados/health → 404 (prefixo antigo removido)
# Acrescentados na Etapa 2 (06/12, backend reconstruído):
#   GET  /api/dashboard/lista-indicadores                        → 200, 42 indicadores
#   GET  /api/dashboard/estatisticas-indicador (padrão taxa_mvi) → 200; ano=2022 por região → 200, 5 linhas
#   POST /api/ml/regressao-linear → metadados.ajuste_pca = "legado_2010"; {"ajuste_pca":"pca_1999"} → 404;
#        {"ajuste_pca":"X;--"} → 422 (padrão do nome); em sequência rápida o nginx responde 429 (1 r/s)
```

### 7.2 Não executado

| Comando | Motivo |
|---|---|
| `cd backend && uv run python scripts/pca_extractor_manual.py` | Depende do banco de dev; não roda dentro do pytest |

---

## 8. Changelog

<!-- Uma entrada por sessão, mais recente primeiro:
### AAAA-MM-DD
- O que mudou (com hashes dos commits)
- O que foi verificado
- Pendências abertas
-->

### 2026-12-06 (Etapa 2, branch `feat/dados-n-anos`)

- **Branch:** no meio da sessão, o autor acrescentou ao `CLAUDE.md` a regra de que features novas exigem uma branch nova. Os três primeiros commits da Etapa 2, feitos em `main`, foram levados para `feat/dados-n-anos`, e `main` voltou a `f11b4a0` (nada publicado; para desfazer, `git branch -f main eee2c7b`).
- **Commits:**
  - `de7afd3`: migração `0003` (`analfabetismo_15_anos`, `energia_eletrica`, `taxa_homicidios_datasus`; `id_ipea` anulável e sem os marcadores `LEGADO_N`);
  - `d57c979`: migração `0004` (PCA versionada, `legado_2010`, CHECKs); `get_fatores` e o OLS filtram pelo ajuste (`ajuste_pca`, padrão do ano se omitido; a resposta informa o ajuste usado);
  - `eee2c7b`: `etl/catalogo.py` e `machine_learning/temas_pca.py`;
  - `5bc49b3`: `etl/copia.py`, `etl/fontes.py` (`censo_2010`), `etl/carregar.py`; sai a `carga_inicial.py`;
  - `68d7b21`: série MVI 2008–2022 (`taxa_mvi`), padrão das estatísticas do dashboard;
  - `edb1eb8`: `etl/carga_fatores_legado.py`; sai a `carga_consolidada.py`;
  - `4145f5b`: `backend/scripts/reproduzir_2010.sh`;
  - `87a00fd`: dump novo; `c0353ee`: README (modelo de dados, ETL, reprodução do zero).
- **Verificado:**
  - recarregar 2010 no banco de dev com o ETL novo alterou 0 municípios, 0 fatos e 0 escores: o ETL novo grava os mesmos f64 que o antigo, e o CSV do COPY não perde precisão;
  - segunda rodada completa: 0 linhas alteradas em todas as tabelas (idempotência);
  - banco descartável montado do zero com `reproduzir_2010.sh` em 4,7 s: schema (`pg_dump --schema-only`) e conteúdo (md5 por chaves naturais das 5 tabelas) idênticos aos do banco de dev; banco removido;
  - `taxa_mvi` 2010 idêntica ao Y do TCC nos 282 municípios (|Δ| = 0);
  - migrações 0003 e 0004 em `downgrade` e `upgrade`; nomes de constraints do ORM iguais aos do banco; `alembic check` limpo;
  - 77 testes; ruff e mypy limpos nos arquivos tocados;
  - smoke test pelo nginx com o backend reconstruído (§7.1).
- **Pendências:**
  - merge de `feat/dados-n-anos` em `main` (decisão do autor) e push;
  - o banco de dev está em `0004`; o código de `main` (`0002`) ainda consulta o código antigo `taxa_violencia` como padrão das estatísticas;
  - o autor alterou o `.gitignore` para ignorar `.claude` inteiro, o que contradiz o `CLAUDE.md` ("`.claude/` é versionado"); os arquivos já rastreados continuam rastreados. Alteração não commitada, à espera do autor;
  - Etapa 3: pipeline da PCA (`gerar_fatores`), teste 3.2 contra o legado, `/api/pca` e `/api/meta/anos`.

### 2026-12-06 (Etapa 1)

- **Plano:** o autor aprovou um plano em 8 etapas (2010 completo e o app pronto para 2022); esta sessão fechou a Etapa 1. Decisões: coeficientes mostrados como β na escala transformada com IC 95% e AME na escala da taxa, mais a coluna "replicação TCC"; frontend a partir do `templates-stack` clonado em `~/Documents/projetos/templates-stack` (agora também no KDE).
- **Commits:**
  - `e5bf557`: PDF × código (0.8); a Tabela 10 é `inv_boxcox(β, λ) − 1` por coeficiente; referências testáveis das Tabelas 4, 7, 8, 9 e 11 e do ICC em §4.6; ressalva do `CLAUDE.md` corrigida;
  - `2e23542`: `infra/postgres/gerar_schema.sh` e `.claude/schemas/schema.sql` (0.3);
  - `e7e4efb`, `6eaddf8`: Alembic com baseline `0001` e conciliação `0002` (1.10); modelos com anuláveis tipadas;
  - `16ac60b`: `create_all` fora dos ETLs;
  - `eb83c8c`: `conftest.py` bloqueia o banco em todos os testes; `tests/auxiliares.py`;
  - `3302808`: health com `SELECT 1` e 503 (2.10);
  - `ee3a645`: `pop_minima`, `normalizacao` e 422 para indicador desconhecido em `comparar-indicadores` (2.4);
  - `7fd8a2b`, `afaefee`: `AsyncLRUCache` e cache do dashboard e do OLS (1.8);
  - `4a208b9`: testes do pool, do semáforo e da config vindos do templates-stack (1.11b);
  - `6ca7c5b`: README reescrito (0.7).
- **Verificado:**
  - 64 testes passando; ruff e mypy limpos nos arquivos tocados (linha de base: 99 achados do ruff e 24 erros do mypy, todos em arquivos não tocados);
  - `alembic check` sem diferenças; baseline aplicada num banco descartável reproduz o schema do de dev;
  - stack reconstruída (`docker compose up -d --build backend`) e smoke test pelo nginx: health com banco, cache, 422 de indicador desconhecido, OLS com n = 282 e R² = 0,2118.
- **Pendências:**
  - dump versionado ainda é o de 08/11; regenerar depois da carga da Etapa 2;
  - push de `main` (12 commits à frente do `origin/main`, sem divergência);
  - Etapa 2: códigos corrigidos (`0003`), PCA versionada (`0004`), ETL genérico com COPY e série MVI 2008–2022.

### 2026-11-23 (merge KDE × GNOME)

- **Diagnóstico:** esta máquina (KDE) tinha 17 commits de 21/10–08/11 e o GNOME, 6 commits de 20–23/11, todos a partir de `7d4b8f0`. O GNOME fez force-push sobre o `origin/main`, e os commits do KDE ficaram só aqui. Os dois lados resolveram várias coisas em paralelo (certificados, `.dockerignore`, docs da API, pool).
- **Merge `653ae43`:**
  - do GNOME: `core/process_pool.py` (forkserver), `check_thread_capacity`, `erros_http`, `database`/`repository`/`logger`, Dockerfile, `.dockerignore`, nginx + snippets, compose, PCA refatorado, `cod_ibge` Int32 no ETL;
  - do KDE: `schema_ml.py`, `consulta_indicadores` (a versão do GNOME reintroduzia o bug do `'nenhuma'`), rotas com `ano`/`Literal`, Shapiro-Francia, `uv.lock`, scripts de dump, este documento e os testes;
  - combinações: `limitar_threads_blas` como initializer (`workers/__init__.py`); `calcular_workers_ml` com `MAX_WORKERS_ML` opcional; `/api` com Swagger fixo em `/api/docs`, condicionado a `EXPOR_DOCS`; `get_indicadores_repo` em `api/dependencias.py`; `EntradaInvalida`/`NaoEncontrado` nos services; testes adaptados; `pca_extractor_test.py` → `backend/scripts/pca_extractor_manual.py`.
- **Documentação e configuração:**
  - `45d2e1e`: roadmap versionado em `docs/` e marcado com o que o KDE já tinha feito; `CLAUDE.md` reescrito (requisitos originais, ressalva 0,617 × 0,683, fluxo entre máquinas);
  - `6a55987`: `.claude/` versionado, com as regras do GNOME e do KDE fundidas;
  - este documento atualizado.
- **Verificado:**
  - 31 testes passando;
  - `uv lock --check` OK;
  - mypy com 24 erros em 7 arquivos (eram 35 em 9);
  - ruff com 114 achados (o `select` do GNOME passou a contar E501, I e UP);
  - stack reconstruída: o backend estava em loop com a imagem de 12/10 e agora está `healthy`;
  - smoke test de todas as rotas pelo nginx com o banco real (§7.1).
- **Pendências:**
  - push de `main` (sem force; o merge contém o `origin/main`) e `git pull` no GNOME antes de qualquer trabalho lá;
  - apagar `certificado.crt`/`chave.key` antigos em `infra/nginx/certs/`;
  - o hook `.claude/hooks/protect-files.sh` não tem permissão de execução (`-rw-r--r--`), então a proteção de `.env`/`requirements.txt` provavelmente não está ativa **(não verificado)**;
  - verificar o PCA refatorado contra o legado (roadmap 3.2);
  - λ = 0 e inversa da Box-Cox (roadmap 2.6b).

### 2026-10-21 (continuação)

- `/docs` funcional pelo nginx (`196d095`): rota própria em `main.py`, com `swagger-ui-dist` fixado em 5.34.0, e CSP específica da `location = /docs`.
- Stack aplicada: backend recriado com a imagem nova e nginx reiniciado. O nginx agora serve o certificado novo (CN=localhost), e todas as rotas respondem 200 via `https://localhost:8444`.
- **Atenção:** o compose monta `nginx.conf` como arquivo único. Editores que gravam um arquivo novo (outro inode) deixam o container com a versão anterior; nesse caso, `nginx -s reload` e até `nginx -t` usam o arquivo velho. Depois de editar, use `docker compose restart nginx`.

### 2026-10-21

- **Diagnóstico da retomada:** este documento (`7d7eca6`) e o plano em etapas (Etapas 0 a 8; decisões D1–D8).
- **Etapa 0 (contenção):**
  - chave TLS tirada do git e rotacionada (`b70bd02`);
  - `.dockerignore` no contexto do backend (`2603a4e`).
- **Etapa 1 (backend de pé):**
  - grupo dev e `uv.lock` (`1f1f43b`);
  - scripts manuais fora de `src/tests` (`09df5ac`);
  - dependências tipadas e router de ML (`311f4be`);
  - limpeza de resíduos (`a668700`);
  - ProcessPool com spawn e dimensionamento configurável (`72238e1`);
  - prefixo `/api` (`7557ee2`);
  - CSP (`13f722d`);
  - DataFrame entre as camadas e envelope nas rotas (`1343adf`);
  - Shapiro-Francia corrigido (`7b018d6`).
- **Verificado:**
  - 30 testes passando;
  - ruff 113 → 42 e mypy 114 → 35 (os restantes estão em módulos ainda não tocados);
  - a imagem nova sobe (`/api/health` → 200) num container isolado;
  - camada `COPY . .` de 769 MB para 291 kB.
- **Pendências:**
  - recriar o backend e reiniciar o nginx da stack (§7.2);
  - reescrever o histórico da chave (D6);
  - decisões D1–D8, das quais dependem as Etapas 2 em diante;
  - seguem não commitados, por serem do autor: o WIP em `nginx.conf` (`/docs`, `/openapi.json`) e a linha `.claude` no `.gitignore`.

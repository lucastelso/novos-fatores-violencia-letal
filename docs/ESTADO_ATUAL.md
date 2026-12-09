# Estado atual do projeto

> **Documento vivo.** Primeira versão: 21/10/2026, sobre `main @ 7d4b8f0` mais as alterações não commitadas do working tree. Última atualização: **08/12/2026, Etapa 6 do plano: frontend (branch `feat/frontend`, alterações ainda não commitadas: ver §8); a Etapa 5 (multinível) entrou em `main` no merge `a7769e7`** (ver §1 e o Changelog).
>
> **Papel.** Este é o **retrato verificado** do projeto. O **plano** (fases, tarefas, checkboxes) é o [`diagnostico_e_roadmap.md`](diagnostico_e_roadmap.md). Os IDs de dívida da §6 (A1, M2…) são deste documento; as tarefas (2.6b, 1.10…) são do roadmap.
>
> **Achados da pesquisa.** O que corrobora e o que aponta problemas no estudo de 2010 fica em [`achados_para_revisao.md`](achados_para_revisao.md), para a revisão do autor; toda sessão que produzir um resultado novo o acrescenta lá.
>
> **Convenções.** Só está aqui o que foi verificado: leitura do código, execução (testes, lint, tipos, replicação numérica em memória, smoke test da stack) ou inspeção de artefatos (imagens Docker, dump, parquets, notebooks). Inferências aparecem como **(não verificado)**. Caminhos de código sem prefixo são relativos a `backend/src/novos_fatores_violencia/`.
>
> **Estudo de referência.** O `ESTUDO_2010.pdf` está na raiz desde 20/11 (ignorado pelo git) e foi confrontado com o código em 06/12 (tarefa 0.8; resultado na seção 4.6). Os demais números de 2010 vêm do código, dos notebooks e do `readme.md` do legado (em `~/Documents/projetos/legados_novos_fatores_violencia/legado/` no KDE, fora do repositório).

---

## 1. Resumo e ponto de parada

**Agora (08/12/2026, Etapa 6, branch `feat/frontend`):** o painel público está no ar em `https://localhost:8444/app/` (a raiz redireciona para ele). É um SPA em React 19 + TypeScript + Vite 8, a partir do `templates-stack` sem as partes de autenticação, com abas de visão geral, descritivas, comparação de indicadores, PCA e modelos (OLS, multinível, random forest e comparação na validação cruzada). Cada modelo mostra o y × ŷ com a reta identidade e, ao lado, as métricas e todos os testes; todo gráfico tem uma visão em tabela. Contra corrida e inconsistência: filtros e abas na URL, validados contra o que a API informa; a troca de filtro cancela a requisição anterior; cada resultado carrega os parâmetros com que foi pedido, e a tela rotula por eles. O container do frontend (31,6 MB) é um nginx sem root. A navegação foi verificada no Firefox headless: todas as abas, sem erro no console, com os números de 2010 iguais aos dos testes do backend (§7.1). Depois do merge (`3c9eb53`), na branch `feat/selecao-e-mapa`: telas da seleção de variáveis e das otimizações do RF e a rota do mapa (`GET /api/dashboard/mapa-indicador`). Depois, a aba do mapa: malha municipal 2024 do IBGE simplificada pelo mapshaper (1% dos vértices, sem frestas entre vizinhos, TopoJSON de 1,94 MB e 643 kB com gzip), coroplético de qualquer indicador e as camadas de resíduos dos modelos. Falta só o 2010 × 2022 (depende de 2022).

**Na Etapa 5 (08/12/2026, merge `a7769e7`):** o RLMM-BC do TCC tem rota própria (`POST /api/ml/regressao-multinivel`), ajustada pelo MixedModels.jl 5.14.0 (Julia 1.12.6) num pool de processos dedicado, de um worker, que carrega o Julia na subida da API. O projeto Julia (`backend/julia`) é versionado e pré-compilado na imagem, que passou a `python:3.12-slim-trixie` (OpenSSL 3.5, exigido pelo juliacall com o Julia 1.12). O modelo reproduz o notebook legado em todas as referências (efeitos fixos, Σ, σ², log-verossimilhança, diagnósticos de nível 1 e 2) e o PDF (ICC, Tabelas 9 e 10). Achados em §4.4: fora da amostra, com o BLUP da UF, R² 0,39 (0,47 sem a inclinação aleatória de Emprego), acima do RF (0,22), mas só com os efeitos fixos, −0,05: o desempenho vem da UF, não dos fatores; o intercepto de UF leva o I de Moran dos resíduos de 0,46 para 0,13; o R² de Nakagawa é 0,215/0,513, e não 0,213/0,517 como registrado antes. São 232 testes. As alterações estão no working tree, à espera da aprovação dos commits (§8).

**Na Etapa 4, fim (07/12/2026, branch `feat/autocorrelacao-espacial`):** os centroides municipais do IBGE entraram no banco (migração `0007`, `etl.carga_centroides`), e o OLS e o Random Forest passaram a devolver o I de Moran dos resíduos (pesos kNN, k = 5 por padrão e ajustável no payload; teste analítico de Cliff e Ord nos resíduos de OLS, permutação na taxa e nos resíduos fora da amostra do RF). Achado em §4.10: a taxa de MVI de 2010 é aglomerada no espaço (I = 0,57), e os resíduos do RLM-BC quase não perdem essa estrutura (I = 0,46; z = 14): o pressuposto de erros independentes não se sustenta. Efeitos fixos de UF levam o I a 0,13, ainda significativo. São 200 testes. As alterações estão no working tree, à espera da aprovação dos commits (§8).

**Na Etapa 4, parte 3 (06/12/2026, branch `feat/selecao-variaveis`):** seleção de variáveis para a regressão com restrição de VIF (`POST /api/ml/selecao-variaveis`; roadmap 4.10): busca exaustiva, forward, backward e substituição, ranking pelo RMSE fora da amostra (ou AIC, BIC, R² ajustado), OLS completo da melhor combinação e avaliação aninhada opcional. Resultados em §4.9. São 184 testes. As 21 levas das Etapas 3b e 4 viraram commits em 07/12 e estão em `main`.

**Na Etapa 4, parte 2 (06/12/2026, branch `feat/random-forest`):** o Random Forest tem rota própria (`POST /api/ml/random-forest`), com os hiperparâmetros do TCC, de uma otimização gravada ou informados, e reproduz o `modelo_rf_683.pkl` (teste 0,430, Tabela 11, Figura 20). A otimização com CV aninhada roda pela CLI (`etl.otimizar_random_forest`), reparte o trabalho no pool e grava em `rf_otimizacao` (migração `0006`). A `rf_2010_n200` estima o procedimento em R² 0,217 ± 0,045 fora da amostra, o mesmo do RF do TCC: a otimização não melhora nada (§4.5). A "validação temporal" do TCC mede persistência (2008 e 2009 têm R² parecido com 2011). São 155 testes.

**Na Etapa 4, parte 1 (06/12/2026, branch `feat/ols-completo`):** o OLS devolve ŷ na escala da taxa (gráfico y × ŷ), métricas nessa escala, IC 95%, AME com erro-padrão pelo método delta, a replicação da Tabela 10 e as ressalvas; as Tabelas 8, 9 e 10 do PDF são reproduzidas nos testes. A validação cruzada comum (`machine_learning/validacao.py`, `POST /api/ml/comparacao-modelos`) avalia RLM, Log-RLM, RLM-BC e o RF do TCC nas mesmas partições 5×3, com PCA, padronização e λ ajustados só no treino. Achados em §4.6: o R² da Tabela 9 mistura escalas; São Paulo (distância de Cook 1,09) derruba os modelos transformados fora da amostra; o RF do TCC cai de 0,734 para 0,221. São 134 testes.

**Na Etapa 3b (06/12/2026, branch `feat/emprego-taxa-pea`):** o fator Emprego ganhou uma variante sem o efeito de tamanho (roadmap 3.10). O indicador derivado `taxa_pea` (PEA / população total × 100) é calculado no ETL para qualquer fonte que traga os dois operandos, e cada ajuste da PCA grava a sua especificação (`pca_ajuste.especificacao`, migração `0005`): `tcc` (as 18 variáveis do estudo) ou `taxa_pea` (a taxa de atividade no lugar da PEA absoluta). O serviço da PCA monta a matriz, projeta e diagnostica com as variáveis da especificação do ajuste, e a projeção herda a da base. O ajuste `pca_2010_taxa_pea` está no banco de dev e no dump; a especificação do TCC continua padrão. Resultado em §4.2. São 108 testes. As alterações estão no working tree, organizadas em levas para commit (§8).

**Na Etapa 3 (06/12/2026, branch `feat/pipeline-pca`, empilhada sobre `feat/dados-n-anos`):** a PCA temática é recalculada pelo pipeline e lida pela API. A CLI `etl.gerar_fatores --ano N` ajusta a PCA no pool de processos (ou projeta o ano nos componentes de outro ajuste, com `--projetar-com`) e grava, numa transação, o ajuste, a variância por fator, os coeficientes, as médias e os desvios do scaler e os escores. O ajuste `pca_2010` reproduz os escores do TCC (|Δ| < 2×10⁻⁴) e as Tabelas 4, 5, 6 e 7 do PDF. O sinal de cada fator passou a ser fixado por uma variável âncora, porque o scikit-learn 1.9 inverte o fator Emprego em relação à versão do TCC (§4.2). A API ganhou `GET /api/pca/ajustes`, `/api/pca/ajustes/{cod}`, `/api/pca/ajustes/{cod}/diagnostico` (VIF e correlações) e `/api/meta/anos`, por onde o frontend vai descobrir 2022. São 100 testes.

**Na Etapa 2 (06/12/2026, branch `feat/dados-n-anos`):** o banco ficou pronto para N anos. A migração `0003` corrigiu os códigos de indicadores e separou a taxa de homicídios do DATASUS (`taxa_homicidios_datasus`) da taxa de MVI, a variável dependente (`taxa_mvi`). A `0004` versionou a PCA: cada conjunto de escores pertence a um ajuste (`pca_ajuste`), e os escores do TCC são o ajuste `legado_2010`, padrão de 2010. O ETL foi refeito por fontes declarativas, com COPY e upsert idempotente, e a série de MVI de 2008 a 2022 entrou no banco (inclusive o Y de 2022). `backend/scripts/reproduzir_2010.sh` reconstrói o banco do zero com schema e conteúdo idênticos aos do banco de dev (verificado por hash). Eram 77 testes.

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
| 06/12 (`feat/dados-n-anos`) | `de7afd3`…`8cb7a70` | Etapa 2: códigos corrigidos (0003), PCA versionada (0004), catálogo, ETL por fonte com COPY, série MVI 2008–2022, escores legados como ajuste, reconstrução do zero, dump novo |
| 06/12 (`feat/pipeline-pca`) | `c984305`…`570ec52` | Etapa 3: âncoras de sinal, worker e serviço da PCA, `gerar_fatores`, rotas `/pca` e `/meta/anos`, VIF e correlações, dump com `pca_2010` |
| 06/12 (`feat/emprego-taxa-pea`) | `83ad42f`…`649e96d` | Etapa 3b: `taxa_pea` derivada, especificação da PCA (0005), `gerar_fatores --especificacao`, `pca_2010_taxa_pea`, dump |
| 06/12 (`feat/ols-completo`) | `df8b82b`…`83fce0d` | Etapa 4, parte 1: OLS na escala da taxa (IC, AME, replicação TCC, ressalvas), validação comum, `POST /ml/comparacao-modelos` |
| 06/12 (`feat/selecao-variaveis`) | `1bd9e57`…`c61f7bb` | Etapa 4, parte 3: seleção de variáveis com restrição de VIF e `POST /ml/selecao-variaveis` |
| 06/12 (`feat/random-forest`) | `fc7ed3a`…`17dfe8f` | Etapa 4, parte 2: partições comuns, RF do TCC, `rf_otimizacao` (0006), otimização com CV aninhada pela CLI, `POST /ml/random-forest`, dump |
| 07/12 (`feat/autocorrelacao-espacial`) | a commitar | Etapa 4, fim: centroides do IBGE (0007), pesos kNN, I de Moran (Cliff e Ord e permutação) no OLS e no RF, dump |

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
        dep["api/dependencias.py · IndicadoresRepoDep, PCARepoDep"]
        rd["api/r_dashboard.py · 4 GET /dashboard/*"]
        rm["api/r_ml_models.py · POST /ml/regressao-linear<br/>check_thread_capacity (429)"]
        rp["api/r_pca.py · GET /pca/ajustes[/{cod}[/diagnostico]]<br/>GET /meta/anos"]
        pcs["services/pca_service.py · PCAService"]
        err["core/erros_http.py · com_erros_http<br/>422 · 404 · 504"]
        ind["services/consulta_indicadores.py · IndicadoresBase"]
        lms["services/linear_models_service.py"]
        repo["core/repository.py · fetch_as_polars"]
        pool[["core/process_pool.py · forkserver<br/>BLAS 1 thread · recria se quebrar"]]
        wk["workers/regressao_workers.py"]
        ols["machine_learning/regression_models.py<br/>+ utils/statstests.py"]
        wp["workers/pca_workers.py"]
        pex["machine_learning/pca_extractor.py<br/>+ temas_pca.py"]
        app --> rd
        app --> rm
        app --> rp
        rd --> dep
        rm --> dep
        rp --> dep
        rd -.-> err
        rm -.-> err
        rp -.-> err
        dep --> ind
        dep --> pcs
        rm --> lms
        lms --> ind
        ind --> repo
        pcs --> repo
        lms -->|"executar_no_pool"| pool
        pcs -->|"executar_no_pool"| pool
        pool --> wk --> ols
        pool --> wp --> pex
    end

    repo -->|"SQLAlchemy async + psycopg 3"| db[("PostgreSQL 17.10")]
    pq[("dados_legado/*.parquet")] --> etl["etl/carregar.py<br/>etl/carga_fatores_legado.py<br/>linha de comando"]
    etl -->|"COPY + upsert"| db
    gf["etl/gerar_fatores.py<br/>linha de comando"] -->|"PCAService + pool"| pcs

    mls["services/multinivel_service.py"] -->|"executar_no_pool_julia"| pj["pool Julia (1 worker)"]
    pj --> wm["workers/multinivel_workers.py → juliacall → multinivel.jl (MixedModels.jl)"]

    ngx -->|"/app/* · CSP própria; /app/assets/ imutável"| fe["frontend · nginx sem root :8080<br/>SPA React (Vite) em /app/"]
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
  - `LinearModelService`: busca os fatores (com nome e UF para os rótulos "Município - UF"), descarta nulos (`NaoEncontrado` se nada sobrar) e despacha o OLS com `executar_no_pool`.
  - `SelecaoVariaveisService` (`services/selecao_service.py`): recusa o desfecho (`INDICADORES_DO_DESFECHO`: MVI e os 6 indicadores de homicídio), indicadores fora do catálogo, k maior que as candidatas e exaustivo acima do limite (422, sugerindo os métodos gulosos); amostra com todas as candidatas completas.
  - `RandomForestService` (`services/random_forest_service.py`): escores do ajuste ordenados por código IBGE (a partição do TCC depende da ordem), série de MVI de todos os anos para os mesmos municípios e hiperparâmetros (`tcc`, `otimizado` ou `manual`); recusa otimização de outra especificação (422).
  - `OtimizacaoRFService` (`services/otimizacao_rf_service.py`): leitura de `rf_otimizacao` e, só pela CLI, a otimização com CV aninhada repartida em tarefas (contexto × lote de 5 configurações) no pool; dá o mesmo resultado do procedimento sequencial (teste).
  - `ComparacaoModelosService` (`services/comparacao_service.py`): matriz das variáveis brutas do ano (união das especificações pedidas, para todas usarem a mesma amostra) e despacho da validação comum; amostra vazia → 404, menor que 50 → 422.
  - `PCAService` (`services/pca_service.py`): monta a matriz de um ano a partir da tabela fato (pivot com `on=`), aplica a regra da amostra (população ≥ `pop_minima`, Y do ano presente, as variáveis da especificação completas), despacha ajuste, projeção e diagnóstico ao pool e lê os ajustes gravados. As variáveis vêm da especificação (`temas_pca.ESPECIFICACOES`) do pedido ou, na leitura, da gravada no ajuste. Gravar é só pela CLI.
  - Cliente do Ipeadata: não está ligado à API.
- **Workers** (`workers/`): funções puras despachadas ao pool (`regressao_workers.worker_ols_treinamento`; `pca_workers.worker_ajustar_pca`, `worker_projetar_pca` e `worker_diagnostico_pca`) e o initializer de BLAS. O contrato está no docstring de `workers/__init__.py`.
- **Engines** (`machine_learning/`, `utils/statstests.py`): código síncrono e sem I/O. `LinearRegressionEngine` e `ExtratorPCATematico` (com `projetar_tema`) são alcançáveis pela API ou pela CLI.
- **API** (`main.py`, `api/`):
  - Prefixo `/api`, com os routers `/dashboard` (4 GET), `/ml` (1 POST) e o da PCA (`/pca/ajustes`, `/pca/ajustes/{cod}`, `/pca/ajustes/{cod}/diagnostico`, `/meta/anos`; só GET). Os repositórios são injetados por `api/dependencias.py` (`IndicadoresRepoDep`, `PCARepoDep`).
  - `GET /api/health` executa `SELECT 1` com teto de 3 s e responde 503 se o banco não responder.
  - Cache de respostas (`api/cache_respostas.py`): `CACHE_DASHBOARD` (256 entradas, 64 MB, TTL de 6 h) e `CACHE_MODELOS` (64 entradas, TTL de 6 h). A chave tem todos os parâmetros e não inclui o repositório, que vive uma requisição. Depois de um ETL, reinicie o backend.
  - Swagger em `/api/docs` e contrato em `/api/openapi.json`, só com `EXPOR_DOCS=true`; assets do `swagger-ui-dist` fixados em 5.34.0.
  - Modelo de concorrência: I/O assíncrono; conversões leves em thread; ML num processo do pool, limitado pelo semáforo (uma tarefa por requisição).
- **ETL** (`etl/`, linha de comando; pressupõe `alembic upgrade head`):
  - `catalogo.py`: metadados de `dim_indicadores` (42, com `taxa_mvi`) e `dim_fatores_pca` (5); fonte única, carregada por upsert;
  - `fontes.py`: fontes declarativas (`censo_2010`, `taxas_mvi`), cada uma com o seu arquivo e o seu mapa de colunas, todas devolvendo municípios e fatos em formato longo; os indicadores derivados (`DERIVADOS`: `taxa_pea`) são acrescentados a qualquer fonte que traga os dois operandos no mesmo município e ano (denominador ≤ 0 → nulo, descartado);
  - `copia.py`: COPY do psycopg (CSV em lotes) para uma tabela temporária da transação;
  - `carregar.py`: CLI `--catalogo` / `--fonte`; upsert que só regrava o que mudou (`IS DISTINCT FROM`), uma transação por etapa, relatório de válidos e nulos por indicador; recusa código fora do catálogo;
  - `carga_fatores_legado.py`: escores do TCC no ajuste `legado_2010`;
  - `gerar_fatores.py`: CLI `--ano N [--cod] [--especificacao tcc|taxa_pea] [--pop-minima] [--projetar-com <ajuste>] [--padrao] [--substituir]` (a projeção herda a especificação da base e recusa outra); ajusta ou projeta no pool e grava ajuste, variância, coeficientes, médias, desvios e escores numa transação; recusa substituir um ajuste que é base de projeções;
  - `backend/scripts/reproduzir_2010.sh`: migrações e as cargas acima, em ordem.
- **Migrações** (`backend/migrations/`, `backend/alembic.ini`): Alembic assíncrono com psycopg, engine própria sem o `statement_timeout` da API, `target_metadata = Base.metadata` e `compare_type=True`.
- **Infra:**
  - O compose sobe `postgres`, `backend` (com healthcheck em `/api/health`) e `nginx`, com as portas presas a `${APP_BIND_IP:-127.0.0.1}`.
  - O nginx carrega `snippets/cabecalhos_seguranca.conf` em toda location, com CSP por location, gzip, `client_max_body_size 1m`, timeouts em ordem (18 s < 20 s < 25 s) e rate limit de 10 r/s na API e 1 r/s em `/api/ml/`.
  - Certificado local `local.pem`/`local-key.pem`, gerado em cada máquina (§7.1).
- **Frontend** (`frontend/`, desde 08/12): SPA React 19 + TypeScript (estrito) + Vite 8 + TanStack Query 5 + ECharts 6 + Tailwind 4, servido em `/app/`.
  - `src/core/`: `config.ts` (`API_BASE_URL = '/api'`), `api/client.ts` (axios, timeout de 25 s, sem cookie nem 401), `hooks/useParametrosUrl.ts` (estado na URL, validado).
  - `src/shared/`: tema e construtores do ECharts (paleta validada pela skill de visualização: CVD, contraste e luminosidade sobre os fundos usados), `Grafico` (registro modular), `PainelGrafico` (alternância gráfico/tabela), controles, tabelas estatísticas (coeficientes, testes com leitura a 5%, métricas, ressalvas), layouts.
  - `scripts/gerar_malha.mjs` (`npm run malha`): confere o sha256 do `.shp` do IBGE (fora do git), simplifica com o mapshaper e valida a saída (5.571 municípios, códigos únicos, sem as Áreas Operacionais das lagoas); `src/shared/charts/malha.ts` carrega o TopoJSON e o registra no ECharts uma vez por sessão.
  - `src/modules/painel/`: `schemas/` (espelho dos Pydantic), `api/` (funções com `signal` e hooks de consulta que devolvem `{parametros, dados}`), `pages/PainelPage.tsx` (abas, ano e ajuste da PCA na URL) e `tabs/` (visão geral, descritivas, comparação, PCA, modelos com as vistas OLS, multinível, RF e CV). As abas com gráficos carregam sob demanda (o ECharts só baixa quando uma delas abre).

### 2.3 Stack e versões fixadas hoje

| Componente | Versão em uso | Fixação |
|---|---|---|
| Python (venv local) | 3.12.13 em `backend/.venv` (uv 0.11.21; pacote instalado em modo editável) | `requires-python = ">=3.12, <3.13"` |
| Python (imagem) | `python:3.12-slim-trixie` desde 08/12 (OpenSSL 3.5.9; a bookworm tinha 3.0.22, abaixo do OpenSSL_jll 3.5.4 do Julia 1.12, o que o juliacall não aceita); antes, 3.12.15 na bookworm | tag, sem digest |
| PostgreSQL | 17.10 (`postgres:17-bookworm`) | tag, sem digest |
| nginx | 1.31.3 (`nginx:alpine`) | tag flutuante |
| uv no build | `ghcr.io/astral-sh/uv:0.11.26` | fixado (GNOME) |
| Frontend | React 19.3, TypeScript 5.9, Vite 8.4, TanStack Query 5.108, ECharts 6.1 (echarts-for-react 3.1), Tailwind 4.3, react-router 7.18, axios 1.22, zustand 5.1, topojson-client 3.1; mapshaper 0.8.21 só no build da malha (`npm run malha`); Node 22 no build; `nginxinc/nginx-unprivileged:alpine-slim` (nginx 1.31.7) no runtime | `frontend/package-lock.json` versionado (`npm ci` no build); imagens por tag |
| Julia | 1.12.6 no host (juliaup, canal `release`) e na imagem (tarball oficial com sha256 no `Dockerfile`); MixedModels 5.14.0, StatsModels 0.7.10, PythonCall 0.9.35 (o par do juliacall 0.9.35) | `backend/julia/Project.toml` (compat) e `Manifest.toml` versionados; na imagem, pré-compilados com `JULIA_CPU_TARGET` multi-alvo em `/opt/julia_depot` (380 MB; `/opt/julia`, 1,0 GB; imagem de 1,34 para 3,21 GB) |
| Dependências Python | `backend/requirements.txt` (gerado por `uv pip compile`): fastapi 0.141.1, starlette 1.6.0, uvicorn 0.52.4, pydantic 2.13.4, pydantic-settings 2.15.0, sqlalchemy 2.0.52, psycopg 3.3.4 (binary 3.3.4, pool 3.3.1), alembic 1.19.1, polars 1.43.2, pyarrow 25.0.1, numpy 2.5.2, scipy 1.18.1, scikit-learn 1.9.0, statsmodels 0.14.6, juliacall 0.9.35 (juliapkg 0.1.26), httpx 0.28.1 e **pandas 3.0.5 (transitiva via statsmodels)** | `==` sem hashes; o `.venv` bate 100% com o arquivo (verificado). O `backend/uv.lock` fixa as mesmas versões de runtime (conferido com `uv lock --check` em 23/11). O `threadpoolctl` 3.6.0 é dependência direta no `pyproject.toml` e no `requirements.txt` |
| Dev | pytest 9.1.1, pytest-asyncio 1.4.0, ruff 0.17.1, mypy 2.4.0 (versões atuais no PyPI em 21/10/2026) | grupo `dev` do `pyproject.toml`, fixado no `uv.lock` e instalado no `.venv`. O hook do Claude Code ainda usa o ruff do sistema (0.16.8) |
| Legado (referência) | Python 3.11.16, numpy 1.26.4, pandas 2.2.3, scikit-learn 1.5.2 (pickle do RF gravado com 1.5.1), scipy 1.13.1, statsmodels 0.14.6, statstests 1.0.9 | venv local `legado/fatores_violencia_letal/` |

---

## 3. Modelo de dados

### 3.1 Tabelas (ORM em `models/indicadores.py`)

A naming convention está definida (`pk_`, `fk_`, `uq_`, `ix_`, `ck_`; `models/indicadores.py:22-28`). Desde a `0004` há CHECKs de ano (1990–2100) em `fato_indicadores_brutos`, `consolidado_modelagem` e `pca_ajuste`, e de taxa não negativa em `consolidado_modelagem`. As FKs usam `NO ACTION`, exceto as que saem de `pca_ajuste` (`ON DELETE CASCADE`: apagar um ajuste apaga a sua variância, os seus coeficientes e os seus escores). Desde 06/12 as colunas anuláveis estão tipadas como `Mapped[... | None]`; os índices redundantes foram mantidos, porque removê-los exige migração e não traz ganho medido.

| Tabela | Colunas | Chaves e restrições | Índices |
|---|---|---|---|
| `dim_municipios` | `id_dim_municipio`, `cod_ibge` (int), `nome_municipio`, `uf` (2), `regiao` (20), `latitude` e `longitude` (double, anuláveis, centroide do IBGE, desde a `0007`) | PK; `UNIQUE(cod_ibge)`; CHECKs de coordenadas completas (as duas ou nenhuma) e válidas | `cod_ibge` (redundante com a UNIQUE), `id_dim_municipio` (redundante com a PK), `uf` |
| `dim_indicadores` | `id_dim_indicador`, `id_ipea` (20, anulável desde a `0003`), `cod_indicador` (50), `nome_indicador`, `explicacao_indicador`, `fonte_indicador` | PK; `UNIQUE(id_ipea)`; `UNIQUE(cod_indicador)`; `UNIQUE(id_ipea, cod_indicador)` (redundante) | `id_ipea` e `cod_indicador` (redundantes) |
| `fato_indicadores_brutos` | `id_fato`, `id_dim_municipio` (FK), `id_dim_indicador` (FK), `ano_referencia` (smallint), `valor_indicador` (double, not null) | PK; `UNIQUE(ano_referencia, id_dim_municipio, id_dim_indicador)` | `(ano_referencia, id_dim_municipio)` (prefixo da UNIQUE, redundante) |
| `dim_fatores_pca` | `id_dim_fator`, `cod_fator`, `nome_fator`, `construcao_fator`, `explicacao_fator` | PK; `UNIQUE(cod_fator)` | nenhum. Preenchida pelo catálogo (5 fatores) |
| `consolidado_modelagem` | `id_consolidado`, `id_pca_ajuste` (FK), `id_dim_municipio` (FK), `ano_referencia`, `taxa_violencia` (a MVI do ano), `fator_populacao`, `fator_educacao`, `fator_infraestrutura`, `fator_pobreza_desigualdade`, `fator_emprego` (fatores e taxa anuláveis) | PK; `UNIQUE(id_pca_ajuste, ano_referencia, id_dim_municipio)`; CHECKs | `(ano_referencia, taxa_violencia)` |
| `pca_ajuste` | `id_pca_ajuste`, `cod_ajuste`, `ano_dados`, `origem` (`legado`, `recalculado`, `projetado`), `id_ajuste_base` (FK para si, só na projeção), `especificacao` (desde a `0005`; padrão `'tcc'`), `pop_minima`, `n_amostra`, `random_state`, `versao_sklearn`, `eh_padrao`, `descricao`, `criado_em` | PK; `UNIQUE(cod_ajuste)`; CHECKs de origem, de base só na projeção, de ano e de amostra | `UNIQUE (ano_dados) WHERE eh_padrao` (um padrão por ano) |
| `pca_fator_ajuste` | `id_pca_ajuste`, `id_dim_fator`, `autovalor`, `variancia_explicada`, `sinal_invertido` | PK composta; CHECK da variância em (0, 1] | — |
| `rf_otimizacao` | `id_rf_otimizacao`, `cod_otimizacao`, `ano_dados`, `especificacao`, `pop_minima`, `n_amostra`, `n_iter`, `semente`, `espaco_busca` (JSONB), `melhores_hiperparametros` (JSONB), `r2_cv_completo`, `rmse_cv_completo`, `r2_externo_media`, `r2_externo_dp`, `rmse_externo_media`, `resultado` (JSONB: CV do completo, folds externos, ranking), `versao_sklearn`, `duracao_s`, `eh_padrao`, `criado_em` (desde a `0006`) | PK; `UNIQUE(cod_otimizacao)`; CHECKs de ano, `n_iter > 0` e amostra | `UNIQUE (ano_dados) WHERE eh_padrao` |
| `pca_carga` | `id_pca_ajuste`, `id_dim_indicador`, `id_dim_fator`, `coeficiente` (autovetor com o sinal do fator, o "peso" da Tabela 6), `media`, `desvio` (StandardScaler, ddof = 0) | PK composta; FK composta para `pca_fator_ajuste`; CHECK `desvio > 0` | — |

### 3.2 Estado do banco

- O schema do banco em execução está em `.claude/schemas/schema.sql`, gerado por `infra/postgres/gerar_schema.sh` (`pg_dump --schema-only` dentro do container; substitui o antigo `schemas_postgres.md`, escrito à mão). Em 06/12 ele confirmou `cod_ibge integer` e os dois índices de `consolidado_modelagem` que divergiam do ORM (abaixo). Em 23/11 o banco de dev respondeu às rotas com 41 indicadores, 11.603 linhas em `agregar-indicador` por município (pop ≥ 100 mil) e 282 municípios no OLS.
- **Dump versionado desde 07/12 (`feat/autocorrelacao-espacial`):** `infra/postgres/backup_fatores_violencia_20261207_172129.dump` (2,6 MB, migração 0007, com os centroides de 5.570 municípios; os 26 códigos restantes de `dim_municipios` são os "ignorados" da base de 2010, `xx999x9`). Restaurado num banco descartável: contagens e md5 dos centroides iguais aos do banco de dev. Substitui o dump de 06/12, 21:24, descrito a seguir.
- **Dump de 06/12 (Etapa 4, `feat/random-forest`):** `backup_fatores_violencia_20261206_212441.dump` (2,6 MB, migração 0006, com a otimização `rf_2010_n200`, padrão de 2010; restaurado num banco descartável com as mesmas contagens). As demais contagens são as do dump da Etapa 3b, descrito a seguir. **Dump da Etapa 3b:** `backup_fatores_violencia_20261206_204607.dump` (2,6 MB, migração 0005). Contagens: `dim_municipios` 5.596; `dim_indicadores` 43; `fato_indicadores_brutos` 316.516 (227.851 de 2010 + 5.565 de `taxa_pea` 2010 + 83.100 de `taxa_mvi` 2008–2022); `dim_fatores_pca` 5; `pca_ajuste` 3 (`legado_2010`, padrão de 2010, `pca_2010` e `pca_2010_taxa_pea`); `pca_fator_ajuste` 10 e `pca_carga` 36; `consolidado_modelagem` 846 (282 por ajuste). Restaurado num banco descartável com as mesmas contagens. Substitui o dump das 18:25 (Etapa 3: 42 indicadores, 2 ajustes, migração 0004).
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
3. Os artefatos da PCA: média e escala do scaler, loadings, variância explicada, amostra de ajuste e versão. Sem eles não é possível projetar 2022 nos loadings de 2010 nem auditar a PCA. **Feito em 06/12:** schema na Etapa 2 (`pca_ajuste`, `pca_fator_ajuste`, `pca_carga`) e pipeline na Etapa 3 (`etl/gerar_fatores.py`).
4. Um registro das execuções de modelo: parâmetros, semente, partição, λ da Box-Cox e métricas.
5. A vigência dos códigos IBGE (5.565 municípios em 2010, 5.570 em 2022) e a marcação de quais entram na amostra.
6. ~~Migrations (Alembic) e `CHECK` de domínio (ano válido, taxa ≥ 0).~~ Feito em 06/12 (Etapas 1 e 2).
7. ~~Suporte a versões de PCA: `consolidado_modelagem` tem 5 colunas de fator fixas e não comporta mais de uma versão.~~ Feito em 06/12: cada linha pertence a um ajuste (`id_pca_ajuste`).
8. ~~Centroides municipais, para a matriz de vizinhança do I de Moran.~~ Feito em 07/12 (`0007`). As geometrias para o mapa coroplético (Etapa 6): a malha municipal 2024 do IBGE (277 MB, 5.573 feições) está em `dados_geo/` (ignorada pelo git), à espera do script de simplificação (roadmap 5.6).

---

## 4. Pipeline estatístico

### 4.1 Situação por etapa

| Etapa | Arquivo | Estado | Na API? |
|---|---|---|---|
| Testes de diagnóstico | `utils/statstests.py` | implementado; Shapiro-Francia corrigido em `7b018d6` | via OLS |
| PCA temática | `machine_learning/pca_extractor.py`, `workers/pca_workers.py`, `etl/gerar_fatores.py` | verificada contra o TCC em 06/12 (escores e Tabelas 4 a 7; `tests/test_pca.py`); sinal fixado por âncoras; artefatos gravados por ajuste | sim (`GET /api/pca/*`, só leitura) |
| OLS (y sem transformação, log10, ln ou Box-Cox) | `machine_learning/regression_models.py` | ŷ revertido para a escala da taxa, IC 95%, AME (método delta), replicação da Tabela 10; Tabelas 8, 9 e 10 nos testes | sim (`POST /api/ml/regressao-linear`) |
| Validação cruzada comum | `machine_learning/validacao.py`, `workers/validacao_workers.py` | RepeatedKFold 5×3, PCA/scaler/λ no treino; RLM, Log, BC e RF do TCC | sim (`POST /api/ml/comparacao-modelos`) |
| Multinível (RLMM-BC) | `machine_learning/multinivel.jl`, `machine_learning/mixed_models_regression.py`, `workers/multinivel_workers.py` | MixedModels.jl num pool Julia dedicado; reproduz o notebook (células 16 e 17) e o PDF (ICC, Tabelas 9 e 10); CV nas partições comuns, Moran (§4.4) | sim (`POST /api/ml/regressao-multinivel`) |
| Random Forest | `machine_learning/random_forest.py`, `workers/random_forest_workers.py` | reproduz o pickle do TCC; dentro e fora da amostra, impureza, permutação fora da amostra, PDP, validação temporal | sim (`POST /api/ml/random-forest`) |
| Seleção de variáveis | `machine_learning/selecao_variaveis.py`, `workers/selecao_workers.py` | exaustiva (≤ 25 mil combinações), forward, backward, substituição; VIF centrado; critério fora da amostra; avaliação aninhada | sim (`POST /api/ml/selecao-variaveis`) |
| Otimização do RF | `machine_learning/otimizacao_rf.py`, `services/otimizacao_rf_service.py`, `etl/otimizar_random_forest.py` | busca aleatória com CV aninhada, PCA no treino de cada fold externo; gravada em `rf_otimizacao` | só leitura (`GET /api/ml/random-forest/otimizacoes`) |
| I de Moran | `machine_learning/autocorrelacao_espacial.py` | pesos kNN sobre os centroides do IBGE; Cliff e Ord nos resíduos de OLS, permutação na taxa e nos resíduos do RF; testado contra a fórmula densa, a variância clássica e Monte Carlo (§4.10) | sim (OLS e RF) |
| ICC | `machine_learning/mixed_models_regression.py` (`icc`) | modelo nulo e final, como no TCC (§4.4) | sim (multinível) |

### 4.2 PCA temática

Para cada tema, o código aplica `StandardScaler` e depois `PCA(n_components=1, random_state=42)`. O `fit` descarta as linhas com nulos dentro de cada tema, e o `transform` faz left join por `id_dim_municipio`. As 18 variáveis e os 5 temas são os mesmos do legado (`legado/componentes_principais.py:46-63`) e ficam em `machine_learning/temas_pca.py`.

**Sinal por âncora (06/12).** O sinal de um componente principal não é identificado (v e −v explicam a mesma variância). O TCC invertia à mão os temas Infraestrutura e Emprego, mas a regra com que o scikit-learn escolhe o sinal mudou entre a 1.5.2 do TCC e a 1.9.0: no fator Emprego, cujos dois coeficientes são ±1/√2, a 1.9.0 devolve o sinal oposto, e a inversão fixa passou a produzir o fator ao contrário. Desde a Etapa 3, cada tema tem uma variável âncora que precisa ter coeficiente positivo (`ANCORAS_SINAL`): `pop_total_residente`, `ens_fund_25_anos_ou_mais`, `pop_agua_encanada`, `prop_pobres` e `pop_econ_ativa`. Isso reproduz a orientação do estudo em qualquer versão e explicita a leitura (mais água encanada = valor maior do fator Infraestrutura). O campo `sinal_invertido` de `pca_fator_ajuste` registra se a âncora inverteu o componente devolvido pelo scikit-learn.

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
- O pipeline novo (Polars, scikit-learn 1.9.0 e âncoras) reproduz `fatores_pca.parquet` com |Δ| < 2×10⁻⁴ e correlação > 1 − 10⁻⁹ em todos os fatores (`tests/test_pca.py`). O maior |Δ|, 6,5×10⁻⁵ no fator Emprego (escores de até 9,6; erro relativo de 7×10⁻⁶), vem dos dados float32 do TCC. Uma verificação anterior, sem âncoras, registrava "sem inversão de sinal entre as versões"; com a 1.9.0 isso não vale para o Emprego.
- Variância explicada (Tabela 5) com diferença ≤ 0,005 ponto percentual e pesos (Tabela 6) com diferença ≤ 5×10⁻⁴.
- Projetar os 282 municípios nos artefatos gravados (`Σ coeficiente · (x − média)/desvio`, `projetar_tema`) reproduz os escores do ajuste com |Δ| < 10⁻¹⁰: é o mecanismo que vai projetar 2022 nos componentes de 2010.
- Nos 282 municípios, as 18 variáveis de `dados_legado/base_de_dados_completa.parquet` são idênticas às da base filtrada do legado. Os dados versionados bastam para refazer a PCA.

**Construto** (os fatos são verificados; a interpretação cabe ao autor)
- `POP_ECON_ATIVA` é uma contagem (de 38.823 a 5.998.740) e praticamente não se correlaciona com `TAXA_DESOCUP_18_MAIS` (r = −0,004). O fator Emprego mistura, com pesos iguais, o tamanho da força de trabalho e a desocupação.
- **Variante `taxa_pea` (Etapa 3b, roadmap 3.10).** A taxa de atividade (PEA / população total × 100; de 37,7% a 61,7% nos 282, média 50,6%) tem r = −0,689 com a desocupação e r = 0,08 com a população. Na PCA de 2010 (ajuste `pca_2010_taxa_pea`; os outros 4 temas são idênticos aos do `pca_2010`):

  | | `pca_2010` (TCC) | `pca_2010_taxa_pea` |
  |---|---|---|
  | Variância explicada do Emprego | 50,21% | 84,44% (= (1 + 0,689)/2) |
  | r(Emprego, População) | 0,695 | 0,038 |
  | r(Emprego, Pobreza e Desigualdade) | −0,405 | −0,762 |
  | r(Emprego, Educação) / (Emprego, Infraestrutura) | 0,369 / 0,303 | 0,476 / 0,533 |
  | VIF dos fatores (Pop, Educ, Infra, Pobreza, Emprego) | 3,005; 1,707; 2,958; 4,575; 3,233 | 1,164; 1,696; 2,820; 5,073; 2,493 |

  O efeito de tamanho sai do fator, mas a colinearidade se desloca para Pobreza e Desigualdade (VIF 5,07, acima do teto de 5 citado para o TCC). O denominador é a população total; o ideal, a população em idade ativa (a mesma base da desocupação, 18+), não está no banco. A especificação do TCC continua padrão; a escolha depende da comparação fora da amostra (roadmap 4.8) e da leitura do autor. Testes em `tests/test_pca.py` (variância contra a fórmula analítica, correlações, projeção) e `tests/test_etl.py` (derivado contra a divisão feita à mão).
- O fator População mede tamanho, não densidade.
- A maior |r| entre os 5 fatores é 0,784.

**Multicolinearidade antes e depois da PCA (06/12; `GET /api/pca/ajustes/{cod}/diagnostico`).** O VIF da Tabela 4 foi calculado **sem intercepto**: o worker reproduz as 18 linhas assim (de 8.324,28 a 8,15). Sem intercepto, o R² auxiliar é não centrado, e o VIF fica inflado nas variáveis cuja média é alta em relação ao desvio. Com o VIF usual (com intercepto), 12 das 18 variáveis continuam acima de 10 (populações ≈ 7.000 e 5.400, `pop_econ_ativa` 698, proporções de pobreza de 64 a 269, Theil 57, Gini 54, escolaridade 42 e 50, renda do 5º mais pobre 17, analfabetismo 12), o que mantém a justificativa da PCA. Mas as variáveis de infraestrutura ficam abaixo de 10 (energia elétrica 5,1 contra 4.283,77 na Tabela 4; coleta de lixo 2,7; água encanada 3,9; rede de esgoto 2,3): a colinearidade severa que a Tabela 4 atribui a elas é artefato da fórmula. A rota devolve as duas versões. O VIF dos fatores reproduz a Tabela 7 (diferença ≤ 5×10⁻⁴); como os escores têm média zero, aí as duas versões coincidem. As correlações entre fatores mais altas são Infraestrutura × Pobreza (−0,784) e População × Emprego (0,695); a segunda reflete a `pop_econ_ativa`, uma contagem (ver Construto).

**O que não existe:** `sklearn.Pipeline` e validação cruzada. Os parâmetros ajustados são persistidos por ajuste desde a Etapa 3. Os fatores armazenados no banco, inclusive os do `pca_2010`, foram ajustados na amostra inteira (seção 4.7).

### 4.3 OLS e Box-Cox

**O que está implementado**
- `LinearRegressionEngine.fit` recebe arrays numpy e ajusta `sm.OLS(...).fit(cov_type)`, com covariância nonrobust ou HC0–HC3.
- As transformações de y disponíveis são: nenhuma, `log10(y+1)`, `ln(y+1)` e `boxcox(y+1)`.
- Os diagnósticos são Jarque-Bera, Shapiro-Wilk ou Shapiro-Francia, Breusch-Pagan e VIF.
- `extract_api_metrics` devolve coeficientes, erros-padrão, p-valores, R², R² ajustado, F, AIC/BIC, os pares (ajustado, resíduo) e os pontos do Q-Q plot.

**Desde a Etapa 4 (06/12, branch `feat/ols-completo`)**
- ŷ revertido para a escala da taxa (`reverter_y`; reversão direta, que estima a mediana condicional) e o vetor `observado_previsto` (código IBGE, "Município - UF", observado, previsto) para o gráfico y × ŷ.
- `qualidade_ajuste.escala_taxa`: MSE, RMSE, MAE, R² (1 − SQR/SQT) e corr² na escala da taxa. Reproduz o MSE e o RMSE da Tabela 9.
- IC 95% dos β (com o `cov_type` escolhido); AME de cada fator na escala da taxa, βⱼ · média(g'(xᵢ'β)), com erro-padrão pelo método delta (λ tratado como fixo), conferido contra derivação numérica nos testes.
- `replicacao_tcc`: a inversa da transformação aplicada a cada coeficiente (Tabela 10; o PDF arredondou o β a 3 casas antes de reverter, daí 24,483 em vez de 24,473 no intercepto do Log-RLM).
- λ = 0 não vira mais `None` (teste de regressão).
- `ressalvas` em toda resposta.
- O λ continua estimado em todo o y no endpoint de inferência (é o procedimento da replicação); na validação comum, só no treino.

**Situação anterior (até a Etapa 3)**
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

### 4.4 Multinível (RLMM-BC; Etapa 5, 08/12, branch `feat/multinivel`)

**Especificação do legado** (`legado/modelos_parametricos.py:47-68`; notebook `modelos_parametricos.ipynb`, células 6, 16 e 17)
- Box-Cox(y+1), com λ = 0,2138 estimado na amostra inteira.
- `MixedLM` com REML, `groups = UF` e `re_formula = '1 + FATOR_EMPREGO'` (intercepto e inclinação aleatórios). O PDF (p. 25) diz que o algoritmo não convergiu com inclinações aleatórias para todos os fatores, e por isso só o Emprego ficou aleatório.

**Implementação (Etapa 5).** O ajuste é do MixedModels.jl 5.14.0 (Julia 1.12.6), num pool de processos próprio, de um worker (`core/process_pool.py`, exceção documentada ao pool único); o resto é numpy:
- `machine_learning/multinivel.jl`: módulo `Multinivel`, sem variáveis no `Main`. Recebe só números (y transformado, X sem a constante, o código inteiro do grupo e os índices das inclinações aleatórias) e monta a fórmula com `term()`, sem texto interpretado: `y ~ 1 + x₁ + … + xₚ + (1 + xₐ | grupo)`. Devolve β, EP, Cov(β), σ², Σ = σ²ΛΛ', BLUPs, variâncias condicionais, ŷ condicional, o critério e o estado do otimizador;
- `workers/multinivel_workers.py`: carrega o Julia uma vez por processo (no initializer do pool Julia), num módulo do juliacall (`newmodule`), e compila os ajustes com dados sintéticos (`_aquecer`). Com `PYTHON_JULIACALL_EXE` e `PYTHON_JULIACALL_PROJECT` definidos juntos, o juliacall não chama o juliapkg: nada é resolvido nem instalado em runtime. Fora da imagem, o padrão é o `julia` do PATH e o projeto `backend/julia` (Project.toml e Manifest.toml versionados);
- `machine_learning/mixed_models_regression.py` (`MultinivelEngine`): recebe a função de ajuste por parâmetro, o que permite testar todo o cálculo derivado sem Julia, com o `MixedLM` do statsmodels no lugar (`tests/auxiliares.py`). Calcula previsões condicionais (com o BLUP da UF) e marginais (só efeitos fixos) na escala da taxa; ICC do modelo nulo e do final; R² de Nakagawa e Schielzeth na forma geral de Johnson (2014), σ²_a = tr(ΣZ'Z)/n, válida com inclinação aleatória; AME no preditor marginal (UF típica), com o método delta; a replicação da Tabela 10; normalidade dos resíduos de nível 1 e dos BLUPs de cada termo; Breusch-Pagan dos resíduos condicionais contra ŷ condicional (o teste do notebook); VIF; I de Moran dos resíduos condicionais e marginais (permutação); a validação cruzada nas partições comuns (5×3, semente 42), com λ e modelo ajustados no treino; no teste, a UF ausente do treino recebe só os efeitos fixos (3,0% das previsões em 2010: AC, DF e RR têm um município cada).
- `POST /api/ml/regressao-multinivel` (`services/multinivel_service.py`, `schemas/schema_multinivel.py`): padrão = especificação do TCC; `efeitos_aleatorios` (subconjunto dos fatores; vazio = só intercepto), `grupo` (`uf` ou `regiao`), `transformation`, `reml`, `ajuste_pca`, `k_vizinhos`. Semáforo próprio de uma vaga (`check_julia_capacity`, 429), 503 se o Julia não estiver disponível (`Indisponivel`), cache pelo payload.

**Reprodução do notebook e do PDF** (`tests/test_multinivel.py`; os testes `julia` usam o MixedModels.jl, os demais o statsmodels)

| Referência | Valor de referência | Reproduzido |
|---|---|---|
| Efeitos fixos (célula 17): Intercepto, Pobreza, Infraestrutura, Educação, Emprego, População | 5,293; −0,098; 0,173; −0,157; −0,928; 0,583 | idênticos em 3 casas (MixedModels.jl e statsmodels) |
| Σ e σ² (célula 17) | 0,553; −0,012; 0,040; 0,9707 | MixedModels.jl 0,55250; −0,01238; 0,04020; 0,97067 (statsmodels: 0,55252; −0,01236; 0,04018) |
| Log-verossimilhança REML (célula 17) | −425,6082 | −425,6082 |
| ICC (PDF, p. 25) | nulo 0,664 de 1,896 (35%); final 0,553 de 1,524 (36%) | nulo 0,6635 / 1,8958 = 0,350; final 0,5525 / 1,5232 = 0,363 (o PDF somou os valores arredondados) |
| Nível 1 (célula 16) | Shapiro-Francia W' = 0,9447, p = 6,73×10⁻⁸; Breusch-Pagan 0,620 (p = 0,431) | iguais |
| Nível 2, BLUPs (célula 16) | intercepto: SW p = 0,160, SF p = 0,120; Emprego: SW p = 0,071, SF p = 0,062 | iguais |
| Tabela 9 | MSE 207,00; RMSE 14,39; pseudo-R² 0,617 | MSE 206,93, RMSE 14,385 e corr² 0,6173 (o MSE é o mesmo em 5 otimizadores do statsmodels e nos dois parquets do legado: diferença de 0,03%, origem não identificada) |
| Tabela 10 (RLMM-BC) | 33,473; −0,094; 0,185; −0,148; −0,645; 0,732 | `inv_boxcox(β arredondado a 3 casas, λ) − 1`, como nos outros modelos (§4.6) |

- **Erros-padrão.** Os do MixedModels.jl são os do GLS condicional às variâncias estimadas, Cov(β̂) = (X'V⁻¹X)⁻¹ com V = ZΣZ' + σ²I (conferido com a álgebra densa, precisão relativa 10⁻⁶): 0,179; 0,076; 0,071; 0,053; 0,140; 0,087. O statsmodels do TCC usa a inversa da Hessiana da verossimilhança restrita e dá 0,181; 0,078; 0,072; 0,053; 0,145; 0,095 (o de População é 10% maior). Os p-valores (z) mudam pouco (Pobreza 0,195 contra 0,207; Infraestrutura 0,014 contra 0,017; Educação 0,003 nos dois), e as conclusões a 5% são as mesmas.
- **p-valores do PDF.** A Tabela 10 traz 0,38; 0,01; 0,01; 0,00; 0,00 para o RLMM-BC, que não batem com o `summary` do próprio notebook (0,207; 0,017; 0,003; 0,000; 0,000). As linhas "Group Var. 0,127", "Group x Emprego cov. 0,078" e "Emprego Var. 0,073" também não são as variâncias (0,553; −0,012; 0,040): as duas últimas são os erros-padrão do notebook. A origem de 0,38 e 0,127 não foi identificada.
- **Shapiro-Wilk do PDF.** "Estatística de 0,949 e p de 0,160" junta dois testes da célula 16: W = 0,949 é o dos resíduos de nível 1 (p ≈ 0), e p = 0,160 é o dos BLUPs de intercepto (W = 0,945).
- **R² de Nakagawa.** O registro anterior desta seção (§4.6: 0,213 marginal e 0,517 condicional) não foi reproduzido. Com REML e a forma de Johnson: **0,215 e 0,513** (σ²_f = 0,428; σ²_a = 0,593; σ² = 0,971); a variante só com τ₀₀ dá 0,220 e 0,503, e o ajuste por ML, 0,216 e 0,494. Os dois ajustes (statsmodels e MixedModels.jl) dão o mesmo valor.

**Resultados de 2010** (282 municípios, `legado_2010`, Box-Cox, REML, k = 5 vizinhos)

| Especificação | ICC final | Nakagawa (marg. / cond.) | corr² dentro | R² fora (folds, média ± dp) | R² fora, só efeitos fixos | I de Moran, resíduos condicionais |
|---|---|---|---|---|---|---|
| TCC: intercepto e Emprego aleatórios por UF | 0,363 | 0,215 / 0,513 | 0,617 | 0,394 ± 0,152 (empilhado 0,415) | −0,051 | 0,132 (z perm. 4,1; p = 0,001) |
| Só intercepto aleatório por UF | 0,367 | 0,213 / 0,502 | 0,605 | **0,465 ± 0,058** (empilhado 0,470) | 0,005 | 0,136 (z 4,2) |
| Só intercepto aleatório por região | 0,232 | 0,235 / 0,412 | 0,321 | 0,180 ± 0,156 | −0,019 | 0,405 (z 11,9) |

- **O desempenho vem da UF, não dos fatores.** Fora da amostra, com o BLUP da UF do treino, o RLMM-BC tem R² de 0,39 (0,47 sem a inclinação aleatória), acima do RF do TCC (0,22) e da RLM (0,11) nas mesmas partições (§4.6). Só com os efeitos fixos, o mesmo modelo prevê pior que a média do fold (−0,05). Dentro da amostra, o ŷ marginal tem R² 0,066 na escala da taxa, contra 0,593 do condicional. A comparação com o RF não é entre métodos com a mesma informação: o RF não recebe a UF.
- **A inclinação aleatória de Emprego piora a previsão** (0,394 ± 0,152 contra 0,465 ± 0,058) e quase não muda o ajuste dentro da amostra (corr² 0,617 contra 0,605). Com 27 UFs, a variância da inclinação (0,040) é mal identificada; o ajuste não é singular. Teste formal da inclinação (razão de verossimilhança na fronteira) **não feito**.
- **Dependência espacial.** O intercepto de UF absorve a maior parte da autocorrelação dos resíduos: I = 0,132 contra 0,460 na RLM-BC (§4.10), perto do 0,127 do exploratório com efeitos fixos de UF. O que sobra é significativo e estável em k (0,151; 0,132; 0,126; 0,082 com k = 4, 5, 6 e 8). Os resíduos marginais (y − Xβ) guardam a estrutura inteira (I = 0,576).
- **Por que juliacall com arrays, sem Arrow nem DataFrames.** O Julia roda dentro do processo do worker Python (juliacall carrega a `libjulia`; o PID é o mesmo), e a fronteira entre as linguagens já não copia: um array do numpy chega ao Julia como `PyArray` sobre o mesmo buffer (mesmo endereço; uma alteração no Julia aparece no numpy), e um array do Julia vira numpy pelo protocolo de buffer, também no mesmo endereço (verificado em 08/12). O Arrow não melhoraria isso e tornaria o caminho pior: o `Arrow.Table` do Arrow.jl lê o formato IPC (arquivo, bytes ou IO, segundo a docstring de `src/table.jl`), então a tabela do pyarrow teria de ser serializada antes (uma cópia), e o `DataFrame(...)` por cima copia as colunas de novo por padrão; passada direto pelo juliacall, uma `pyarrow.Table` chega ao Julia como `Matrix{Float64}`, sem nomes de coluna (verificado), o que mostra que o esboço antigo (`Arrow.Table(tabela_python)`) não funcionaria como escrito. O volume também não justifica: a entrada é de 15 kB (282 × 5 em float64, mais y e grupos) e o MixedModels monta as próprias matrizes do modelo de qualquer forma; o ajuste leva 0,87 ms e a conversão da saída para numpy, 0,07 ms. O resultado (cerca de 64 kB, coeficientes, BLUPs, previsões) cruza do worker para o processo da API por pickle, uma cópia que nenhum formato em memória evitaria sem memória compartilhada entre processos. Ficaram de fora duas dependências Julia grandes (Arrow.jl e DataFrames.jl), menos tempo de pré-compilação e menos memória no worker (diferença não medida). O MixedModels aceita qualquer tabela do Tables.jl, e um NamedTuple de vetores é uma. O Arrow passaria a valer a pena para tabelas grandes ou com texto e nulos trocadas entre processos ou linguagens por arquivo, o que não é o caso aqui.
- **Tempo e memória.** No worker já aquecido, a requisição completa (modelo final, nulo, 15 folds, diagnósticos e Moran) leva cerca de 1 s nesta máquina; a carga do Julia e a compilação dos ajustes (initializer), cerca de 14 s, feitas na subida da API (`AQUECER_JULIA`).

**Grupos:** são 27 UFs. AC, DF e RR têm 1 município cada; PI e RO têm 2. Os BLUPs dessas UFs são encolhidos para zero, e a variância da inclinação por UF fica mal identificada.

**Três níveis e várias inclinações (09/12, branch `feat/painel-v2`).** `grupo = regiao_uf` acrescenta um intercepto aleatório por região, `(1 | região)`, aos termos por UF (como os códigos de UF são únicos, o termo cruzado equivale ao aninhado); as inclinações ficam no nível da UF. O `multinivel.jl` recebe o vetor da região (vazio = 2 níveis) e devolve os termos pelo nome do grupo (`fnames`), porque a ordem interna do MixedModels não é a da fórmula. ICC de 3 níveis: mesma UF, (τ_UF + τ_região)/total; mesma região e UF diferente, τ_região/total. O Nakagawa soma tr(Σₖ Zₖ'Zₖ)/n dos dois termos; na previsão fora da amostra, a UF ausente do treino recebe o BLUP da região. `efeitos_aleatorios` aceita qualquer subconjunto dos fatores. Testes: dado sintético com componentes conhecidos (Julia) e as funções numpy com termos falsos. Resultados de 2010 (pela API, 09/12):

| Especificação | ICC final (região) | Nakagawa | corr² dentro | R² fora (folds) | só fixos | Moran resíduos | Singular |
|---|---|---|---|---|---|---|---|
| 3 níveis, Emprego aleatório por UF | 0,370 (0,044) | 0,214 / 0,519 | 0,618 | 0,381 ± 0,187 | −0,055 | 0,134 | não |
| 3 níveis, só interceptos | 0,373 (0,033) | 0,211 / 0,505 | 0,605 | 0,463 ± 0,060 | −0,001 | 0,137 | não |
| UF, Emprego e Educação aleatórios | 0,365 | 0,213 / 0,543 | 0,637 | −0,015 ± 1,165 | −0,161 | 0,130 | sim |
| 3 níveis, Emprego e Educação | 0,375 (0,056) | 0,212 / 0,552 | 0,638 | −0,130 ± 1,531 | −0,167 | 0,132 | sim |

No modelo nulo de 3 níveis, a região tem 6,7% da variância. Duas inclinações dão ajuste singular (correlação de −0,981 entre elas por UF, −0,986 com 3 níveis) e sobreajuste fora da amostra (achados B15).

**Na comparação comum (4.8b, 08–09/12).** `POST /ml/comparacao-modelos` aceita `rlmm_bc` (TCC) e `rlmm_bc_intercepto`: o worker `worker_comparar_multinivel` roda no pool Julia, em paralelo (`asyncio.gather`) aos modelos do pool comum, com a PCA, o λ e o modelo ajustados no treino de cada partição (`validacao.comparar_previsores`, um avaliador de previsores genérico de que a comparação antiga virou um caso, com os mesmos números). A rota segura também a vaga do semáforo do Julia quando o pedido inclui o multinível. Sem o Julia, os demais modelos saem com um aviso nas ressalvas; se só o multinível foi pedido, 503. Resultado de 2010: RLMM-BC 0,339 ± 0,256 (empilhado 0,369; dentro 0,593), só intercepto 0,442 ± 0,055 (0,450; 0,582), contra 0,394 e 0,465 na rota do multinível (escores da PCA da amostra inteira): a PCA por partição custa 0,02 a 0,05 de R².

**R² fora negativo "só com os fatores".** É o mesmo R² (1 − SQR/SQT de cada partição, com a média do teste no SQT), com a previsão marginal (efeitos aleatórios em zero). Negativo quer dizer previsão pior que a média do teste: sob REML, os efeitos fixos são estimados descontando a variação entre UFs, a reversão da Box-Cox amplifica os erros, e os fatores sozinhos explicam pouco (Nakagawa marginal 0,215). Explicado no glossário do painel (`r2_fora_fixos`).

### 4.5 Random Forest

**Código novo (Etapa 4, 06/12, branch `feat/random-forest`).** `avaliar_random_forest` recebe os escores de um ajuste (linhas ordenadas por código IBGE) e devolve: a partição 94/6 do TCC (`train_test_split(train_size=0.94, random_state=42)`), o modelo nos n municípios, as previsões fora da amostra nas partições comuns 5×3, a importância por impureza (no modelo completo e no da partição do TCC) e por permutação (queda do R² no teste de cada fold da 1ª repetição, 10 embaralhamentos), o PDP de cada fator e o R² contra a taxa de cada ano da série. Com os hiperparâmetros do pickle e os escores do `legado_2010`, o scikit-learn 1.9 reproduz o modelo do TCC (`tests/test_random_forest.py`): índices do teste iguais aos do pickle, R² de treino 0,7232 e de teste 0,4296, importâncias por impureza do pickle (Tabela 11 do PDF com ±0,05 ponto percentual: o PDF dá 22,92; 21,98; 19,56; 19,52; 16,02, e o pickle, 22,88; 21,98; 19,59; 19,48; 16,06) e a Figura 20 (2010: 0,706; 2011: 0,683; 2012: 0,645; 2016: 0,603; 2019: 0,287; 2022: −0,009).

- **Fora da amostra:** R² 0,221 ± 0,066 nos 15 folds (0,734 dentro da amostra). Importância por permutação de 0,046 (População) a 0,077 (Pobreza), com desvios-padrão da mesma ordem: nenhum fator domina.
- **Validação temporal mede persistência:** o modelo da partição do TCC tem R² de 0,640 contra 2008 e 0,636 contra 2009, anos anteriores aos dados, quase o mesmo de 2011 (0,683). Com os mesmos municípios e o X de 2010, o R² contra outros anos reflete a estabilidade da taxa de cada município, não previsão. A queda depois de 2018 (2019: 0,287; 2020: −0,028; 2022: −0,009) coincide com a mudança do nível e da distribuição das taxas (não verificado se é mudança de registro ou real).
- **Otimização (roadmap 4.9).** Espaço: `n_estimators` 100–500, `max_depth` 5–50, `max_features` 1–5, `min_samples_split` 2–20, `min_samples_leaf` 1–20, `ccp_alpha` contínuo em [0; 0,9], `bootstrap`; os hiperparâmetros do TCC estão dentro. Procedimento: as configurações são sorteadas uma vez; no contexto completo, a escolha é pelo menor RMSE médio em 5×3 (os hiperparâmetros que a API usa); em cada um dos 5 folds externos, a PCA é reajustada no treino externo, a escolha é refeita por CV interna e a escolhida é medida no teste externo. A `rf_2010_n200` (200 configurações, semente 42, 786 s com 4 workers disputando CPU) escolheu `max_features=1`, `min_samples_leaf=5`, `min_samples_split=13`, `max_depth=34`, `n_estimators=433`, `ccp_alpha=0,371`. CV do completo (otimista): R² 0,237, RMSE 19,41. **Folds externos (honesto): R² 0,217 ± 0,045, RMSE 19,70 ± 2,31.** As 5 melhores configurações vão de RMSE 19,408 a 19,437, e cada fold externo escolheu uma diferente (`max_features` 1 ou 2, `ccp_alpha` de 0,09 a 0,86): a superfície é plana, e o desempenho não depende dos hiperparâmetros. Pela API, com os hiperparâmetros otimizados, o teste da partição 94/6 dá 0,453 (TCC: 0,430), diferença sem significado com 17 municípios.

**Legado (registro anterior):**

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
- Desde 08/12, reproduzido também pelo código novo, com o MixedModels.jl (§4.4).

**"R² ≈ 0,617" do RLMM-BC**
- Reproduzido: 0,6173.
- É corr²(y, ŷ), com ŷ = previsões **condicionais** (com BLUPs) revertidas da Box-Cox, calculado **dentro da amostra**.
- Para comparação, o R² de Nakagawa é 0,215 (marginal) e 0,513 (condicional), e 1 − SQR/SQT dá 0,593. (Este item registrava 0,213 e 0,517, valores que a Etapa 5 não reproduziu com nenhuma das variantes da fórmula: §4.4.)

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
| Tab. 4 (VIF das 18 variáveis) | POP_TOTAL 8.324,28 … AGUA-ESGOTAMENTO 8,15 | reproduzida, calculada sem intercepto (seção 4.2; `tests/test_pca.py`) |
| Tab. 5 e 6 (PCA) | variâncias e cargas | reproduzidas pelo pipeline novo (seção 4.2; `tests/test_pca.py`) |
| Tab. 7 (VIF dos fatores) | 4,575; 3,233; 3,005; 2,958; 1,707 | reproduzida (seção 4.2; `tests/test_pca.py`) |
| Tab. 8 (pressupostos) | Shapiro-Wilk: RLM 0,910, Log 0,979, BC 0,991 (p = 0,102); Breusch-Pagan: 9,491 (p = 0,091), 6,131 (0,294), 6,736 (0,241) | reproduzida (06/12; BP na versão de Koenker, padrão do statsmodels; `tests/test_regression_models.py`) |
| Tab. 9 (métricas) | MSE: RLM 400,89; Log 432,87; BC 419,25; RLMM-BC 207,00; RF 150,57 | RLM, Log e BC reproduzidos (06/12): MSE/RMSE com ŷ revertido; o R² da tabela (0,212/0,218/0,229) é o da escala transformada. RLMM-BC (08/12): MSE 206,93, RMSE 14,385, pseudo-R² 0,6173 (§4.4) |
| ICC (texto, p. 25) | 0,664/1,896 no modelo nulo; 0,553/1,524 no final | reproduzidos pelo código novo (08/12; §4.4) |
| Tab. 11 (importâncias do RF) | 22,92%; 21,98%; 19,56%; 19,52%; 16,02% | a verificar (Etapa 4) |

*Tabela 9 e desempenho fora da amostra (06/12, Etapa 4).* O R² da Tabela 9 mistura escalas: o MSE de Log-RLM e RLM-BC usa ŷ revertido (escala da taxa), mas o R² é o da escala transformada. Na escala da taxa, o R² dentro da amostra é 0,2118 (RLM), 0,1489 (Log-RLM) e 0,1757 (RLM-BC): as transformações pioram o ajuste na escala da taxa. Na validação comum (RepeatedKFold 5×3, semente 42, PCA, scaler e λ no treino; `tests/test_validacao.py`):

| Especificação | Modelo | R² dentro | R² fora (média ± dp dos 15 folds) | RMSE fora | R² das previsões fora empilhadas |
|---|---|---|---|---|---|
| tcc | RLM | 0,212 | 0,110 ± 0,122 | 20,89 ± 1,89 | 0,136 |
| tcc | Log-RLM | 0,149 | −0,906 ± 2,641 | 26,65 ± 11,44 | −0,641 |
| tcc | RLM-BC | 0,176 | −0,121 ± 0,597 | 22,81 ± 3,81 | −0,051 |
| tcc | RF (TCC) | 0,734 | 0,221 ± 0,070 | 19,60 ± 1,92 | 0,238 |
| taxa_pea | RLM | 0,170 | 0,076 ± 0,109 | 21,30 ± 1,87 | 0,101 |
| taxa_pea | Log-RLM | 0,095 | −0,479 ± 1,374 | 25,14 ± 7,00 | −0,335 |
| taxa_pea | RLM-BC | 0,124 | −0,087 ± 0,396 | 22,78 ± 2,84 | −0,036 |
| taxa_pea | RF (TCC) | 0,739 | 0,219 ± 0,071 | 19,62 ± 1,88 | 0,237 |

- **São Paulo.** Os R² negativos de Log e BC vêm de São Paulo: o fator População dele fica perto de 27 desvios-padrão do treino, e a reversão exponencial prevê de 257 a 448 por 100 mil (observado: 14,8). Na RLM dentro da amostra, a distância de Cook de São Paulo é 1,09 (limiar 4/n = 0,014; alavancagem 0,653); sem ele, o β de População vai de 6,04 para 8,38 e o R² de 0,2118 para 0,2202, com os mesmos sinais. O fator População vai de −0,47 a 18,5 (mediana −0,31; p99 3,74). Tratar a cauda (log da população antes da PCA, modelo robusto ou só reportar) é decisão do autor.
- **RF do TCC.** O R² cai de 0,734 (dentro) para 0,221 (fora), em linha com o R² de CV armazenado no pickle (0,249). Os hiperparâmetros foram escolhidos com a amostra inteira, o que ainda favorece o RF.
- **Especificação `taxa_pea`.** Pior na OLS (0,076 contra 0,110 fora da amostra) e igual no RF. O tamanho que o Emprego do TCC carregava tinha valor preditivo linear. Associação, não validação do construto.
- **Armadilha do scikit-learn 1.9.** O `LinearRegression` resolve com `scipy.linalg.lstsq(cond=tol)`, `tol = 10⁻⁶`: com variáveis brutas em escalas muito diferentes (população ~10⁶, Gini ~0,5), ele descarta direções (coeficiente do Gini −0,0001 em vez de 34,8). O projeto usa `numpy.linalg.lstsq` e o statsmodels; não usar o `LinearRegression` com variáveis brutas (importante para a seleção de variáveis, roadmap 4.10).

*Variável dependente.* O PDF descreve `TAXA_VIOLENCIA` como MVI (CVLI + MIAE) por 100 mil habitantes, calculada pelo IPEA com base no DATASUS. Isso confirma que o Y é a série 2008–2022 (seção 3.3) e não a taxa de homicídios gravada na fato.

*Amostra.* O PDF confirma 283 municípios com pelo menos 100 mil habitantes e a exclusão de um município sem taxa (Moji das Cruzes, seção 3.4), chegando a 282.

### 4.7 Ajustes feitos sobre o dataset inteiro, antes de qualquer partição

| Onde | O que é ajustado |
|---|---|
| `fatores_pca.parquet` → `consolidado_modelagem` (origem: `legado/componentes_principais.py:70`) | scaler + PCA nos 282 |
| `etl/gerar_fatores.py` → `workers/pca_workers.py` (ajuste `pca_2010`) | scaler + PCA na amostra inteira do ano (282 em 2010), como no TCC |
| `machine_learning/regression_models.py` (`transformar_y`), chamada pelo OLS e pelo multinível na amostra inteira | λ da Box-Cox em todo o y (nas rotas de inferência; nas CVs, só no treino) |
| `machine_learning/regression_models.py:64` | OLS em todas as linhas, sem avaliação fora da amostra |
| `legado/models.py:44-55` | busca de hiperparâmetros do RF em todo o dataset |
| `legado/notebooks/projeto_especializacao.ipynb`, célula 53 | escolha do RF pelo melhor R² **de teste** (seleção feita no conjunto de teste) |

Desde a Etapa 4 (06/12), a validação comum (`machine_learning/validacao.py`) ajusta PCA, scaler, λ e modelo só no treino de cada fold; os endpoints de inferência continuam na amostra inteira. Para **inferência** sobre os coeficientes de 2010, ajustar na amostra completa é o procedimento correto da replicação. O problema é usar esses mesmos números como medida de desempenho preditivo.

### 4.8 Ressalvas e questões em aberto

**Ressalvas que devem acompanhar os resultados** (desde a Etapa 4, no campo `ressalvas` de toda resposta de modelo, com os textos de `machine_learning/ressalvas.py` e os específicos de cada modelo: reversão da transformação, replicação do TCC, importância do RF, validação temporal, inferência pós-seleção; desde 07/12, a do I de Moran):
- associação não é causalidade;
- a unidade de análise é o município, o que não autoriza inferência sobre indivíduos (falácia ecológica);
- R² dentro da amostra não é desempenho preditivo.

**Decisões do autor ainda em aberto:**
- qual é a referência canônica de 2010: notebook/código, readme ou o PDF ausente;
- a definição e a fonte de Y;
- se Moji das Cruzes entra na amostra;
- a PCA de 2022: projetar nos loadings de 2010 ou reajustar (a CLI já faz as duas coisas: `--projetar-com pca_2010` ou ajuste próprio);
- ~~MixedModels.jl ou statsmodels~~ (08/12: MixedModels.jl na API, conforme o `CLAUDE.md`; o statsmodels fica como referência nos testes);
- a estrutura de grupos do multinível (a partição para comparar modelos foi fixada em 06/12: RepeatedKFold 5×3, semente 42) e a inclinação aleatória de Emprego (§4.4: piora a previsão; roadmap 4.13);
- ~~os pesos espaciais para o I de Moran~~ (07/12: kNN com k = 5 como padrão, sensibilidade pelo `k_vizinhos`); falta decidir se a validação comum ganha uma CV por blocos espaciais (por UF) e se entram modelos espaciais (§4.10);
- São Paulo e a cauda do fator População (§4.6): log da população antes da PCA, modelo robusto ou só reportar;
- a especificação padrão da PCA de 2010 (`tcc` ou `taxa_pea`; §4.2 e §4.6).

### 4.9 Seleção de variáveis (Etapa 4, 06/12, branch `feat/selecao-variaveis`)

Pedido do autor: escolher n variáveis e ver a combinação com VIF ≤ limite e melhor desempenho. Implementação em `machine_learning/selecao_variaveis.py` (descrição completa no docstring):

- **Métodos:** exaustivo (todas as combinações de k, até 25 mil; com avaliação aninhada, até 5 mil); forward (entra a que mais melhora o critério entre as que mantêm o VIF); backward (poda pela variável de maior VIF até todas ≤ limite, depois sai a que menos piora o critério até k); substituição (forward e depois trocas viáveis que melhoram o critério).
- **VIF:** diag(R_SS⁻¹) da matriz de correlação das candidatas = VIF com intercepto (conferido com o `variance_inflation_factor` do statsmodels).
- **Métricas pelas matrizes de Gram** das candidatas padronizadas (média e desvio da amostra; a OLS é invariante, não usa y). R², R² ajustado, AIC e BIC conferidos com o statsmodels em precisão relativa de 10⁻⁹, com população e Gini lado a lado; o RMSE fora da amostra, fold a fold, inclusive com o λ da Box-Cox ajustado no treino. Custo medido: ~80 µs por combinação com 5 folds.
- **2010, 18 variáveis da PCA, k = 5, VIF ≤ 10, RMSE fora da amostra** (`tests/test_selecao_variaveis.py`):

  | Método | Escolhidas | VIF máx. | R² fora (critério) |
  |---|---|---|---|
  | exaustivo (8.568 combinações, 3.848 rejeitadas) | água encanada, rede de esgoto, vulneráveis à pobreza, extremamente pobres, desocupação | 9,19 | 0,270 |
  | forward, backward, substituição | renda do 5º mais pobre, energia elétrica, rede de esgoto, desocupação, água encanada | 3,36 | 0,257 |
  | forward, avaliação aninhada | muda entre os folds (rede de esgoto, desocupação e renda do 5º mais pobre em todos) | — | 0,187 ± 0,178 |

  O otimismo da seleção (0,257 → 0,187) é o que a ressalva de inferência pós-seleção descreve. Comparar com a RLM dos 5 fatores (0,110 fora da amostra, §4.6) é comparar um procedimento supervisionado com uma redução não supervisionada; nenhum dos dois números autoriza leitura causal das variáveis escolhidas.

### 4.10 Autocorrelação espacial (I de Moran; Etapa 4, 07/12, branch `feat/autocorrelacao-espacial`)

O TCC não testa dependência espacial (o PDF não menciona Moran nem autocorrelação espacial). O diagnóstico é novo, sem número de referência a replicar; a validação é feita contra fórmulas conhecidas e dados sintéticos (`tests/test_autocorrelacao_espacial.py`).

- **Coordenadas:** centroides da malha municipal vigente do IBGE (API de malhas v3, metadados da malha; 5.570 municípios, graus decimais com 4 casas, ~11 m), baixados uma vez por `backend/scripts/baixar_centroides_ibge_manual.py` para `dados_legado/centroides_municipios_ibge.parquet` (88 kB; sha256 `bf73f8eb…78f8`, 07/12/2026) e gravados em `dim_municipios` por `etl.carga_centroides`. Os 282 municípios da amostra têm centroide.
- **Pesos:** k vizinhos mais próximos pela distância de grande círculo (haversine), W padronizada na linha (cada vizinho pesa 1/k) e, portanto, assimétrica. A amostra de municípios grandes não é contígua, por isso kNN e não contiguidade. Padrão k = 5 (`k_vizinhos` de 2 a 20 no payload). Com k = 5, a distância ao vizinho tem mediana de 59 km e máximo de 1.449 km (Norte), num único componente conexo. Empates de distância são resolvidos pela ordem das linhas (código IBGE).
- **Inferência:** nos resíduos de OLS, momentos exatos de Cliff e Ord para e = Mε (M = I − X(X'X)⁻¹X'), sob erros normais e independentes; os traços saem da QR de X e de produtos esparsos, sem matriz n × n. Na taxa e nos resíduos fora da amostra do RF, permutação (999, semente 42; p unilateral na direção do observado). A permutação também acompanha os resíduos de OLS, como referência aproximada (resíduos de OLS não são permutáveis).
- **Verificado nos testes:** I calculado à mão (4 pontos); I igual à fórmula densa; traços iguais aos da álgebra densa (10⁻¹⁰); com X só com a constante, E[I] = −1/(n − 1) e Var[I] igual à variância clássica sob normalidade (S0, S1, S2); média e variância do I de 20 mil réplicas de resíduos sob H0 iguais aos momentos analíticos (Monte Carlo); campo espacial suave detectado e ruído iid não.

**Resultados de 2010** (282 municípios, ajuste `legado_2010`; RLM-BC com HC3, como na API):

| Vetor | k = 4 | k = 5 | k = 6 | k = 8 |
|---|---|---|---|---|
| Taxa de MVI (y) | 0,611 | 0,569 | 0,527 | 0,491 |
| Resíduos da RLM | 0,530 | 0,488 | 0,446 | 0,383 |
| Resíduos da RLM-BC | 0,494 | 0,460 | 0,435 | 0,379 |

E[I] ≈ −0,0098 nos resíduos; todos os z analíticos entre 13,4 e 15,0 (p < 10⁻⁴⁰), e todas as permutações no mínimo possível (p = 0,001). Com k = 5: RLM-BC sobre o `pca_2010_taxa_pea`, I = 0,453 (z = 13,8); resíduos fora da amostra do RF do TCC, I = 0,385 (z por permutação = 11,6).

*Multinível (08/12, §4.4):* nos resíduos condicionais do RLMM-BC, I = 0,132 (z por permutação 4,1; p = 0,001); com k = 4, 6 e 8: 0,151; 0,126; 0,082. Só com intercepto aleatório por UF, 0,136; por região, 0,405.

*Exploratório (script, fora do código):* com 26 indicadoras de UF no RLM-BC, o I dos resíduos cai para 0,127 (E = −0,057; z = 6,2; p = 4,5 × 10⁻¹⁰), e o R² na escala Box-Cox sobe de 0,229 para 0,584; só as indicadoras de UF, sem os fatores, dão I = 0,153 e R² = 0,470.

**Leitura.** A taxa de MVI de 2010 é aglomerada no espaço, e os cinco fatores quase não reduzem essa estrutura: o I dos resíduos (0,46) fica perto do da própria taxa (0,57). O pressuposto de erros independentes da RLM-BC não se sustenta, e os erros-padrão e p-valores do TCC (Tabelas 8 a 10) são otimistas: o HC3 corrige heterocedasticidade, não dependência. A maior parte da dependência está entre UFs, o que é coerente com a escolha do multinível por UF no TCC (ICC = 0,553) e o intercepto aleatório da Etapa 5 de fato a absorve em boa parte, mas não toda (I = 0,13): sobra dependência dentro das UFs, talvez ligada às regiões metropolitanas (**não verificado**). O RF, que não recebe a localização, deixa a mesma estrutura nos resíduos fora da amostra. Duas consequências de método: (i) com resíduos autocorrelacionados, a validação cruzada com folds aleatórios (§4.6) tende a ser otimista, porque vizinhos caem no treino e no teste; uma CV por blocos espaciais (por exemplo, por UF) daria uma estimativa mais conservadora; (ii) tratar a dependência exige outro desenho (efeitos regionais, modelo de defasagem ou de erro espacial), e nenhum deles transforma a associação em efeito causal.

---

## 5. Mapa do código

| Módulo | Função |
|---|---|
| `main.py` | Cria o app FastAPI, o lifespan (`iniciar_pool`/`encerrar_pool` + semáforo com `MAX_WORKERS` vagas), a rota do Swagger em `/api/docs` (só com `EXPOR_DOCS`) e monta os routers sob `/api` (`PREFIXO_API`). |
| `core/config.py` | Lê as credenciais do Postgres, `MAX_WORKERS_ML` e `EXPOR_DOCS` com pydantic-settings e monta a URL `postgresql+psycopg`. |
| `core/database.py` | Define a engine assíncrona (endurecida: `hide_parameters`, timeouts, `pool_recycle`), a `AsyncSessionLocal` e a dependência `get_db` com rollback. |
| `core/process_pool.py` | Pool único (forkserver, pré-carga dos workers, initializer de BLAS, `calcular_workers_ml`, `executar_no_pool`, recriação do pool quebrado). |
| `core/check_thread_capacity.py` | Dependências das rotas CPU-bound: `check_thread_capacity` (semáforo do pool comum) e `check_julia_capacity` (semáforo do pool Julia, uma vaga), com timeout de 0,5 s e 429. |
| `core/erros_http.py` | Exceções de domínio (`EntradaInvalida`, `NaoEncontrado`, `Indisponivel`) e `com_erros_http` (422, 404, 503, 504). |
| `core/logger.py` | Configura um logger colorido para stdout, com nível DEBUG fixo. |
| `core/repository.py` | `FetchFromDB.fetch_as_polars` converte SQL parametrizado em `pl.DataFrame` (ou `LazyFrame`), com a conversão em thread. |
| `core/cache_async_lru.py` | `AsyncLRUCache` (do templates-stack, com `obter` e `limpar` acrescentados): TTL, teto de entradas e de bytes, deduplicação de cargas simultâneas. |
| `api/cache_respostas.py` | Instâncias `CACHE_DASHBOARD` e `CACHE_MODELOS` usadas pelas rotas; `CACHES` é limpo pelos testes. |
| `models/indicadores.py` | ORM das 8 tabelas (as 5 originais e as 3 da PCA versionada), com naming convention. |
| `schemas/schema_dashboard.py` | Modelos Pydantic de resposta do dashboard (`APIResponse[T]` genérico). |
| `schemas/schema_ml.py` | Payload do OLS (`OLSPayloadRequest`) e contrato da resposta (`RespostaOLS`). |
| `api/dependencias.py` | `get_indicadores_repo`/`IndicadoresRepoDep` e `get_pca_repo`/`PCARepoDep` (pontos de troca dos repositórios nos testes). |
| `api/r_pca.py` | GET dos ajustes da PCA (lista, detalhe com variância e cargas, diagnóstico com VIF e correlações, este no pool com `check_thread_capacity`) e `/meta/anos`; respostas cacheadas. |
| `schemas/schema_pca.py` | Contratos das rotas da PCA e de `/meta/anos`. |
| `api/r_dashboard.py` | 5 rotas GET: lista, agregação, comparação (com `pop_minima` e `normalizacao`), estatísticas de indicadores e, desde 08/12, `mapa-indicador` (um indicador por município, com a população do ano); chamadas cacheadas e embrulhadas em `com_erros_http`. |
| `api/r_ml_models.py` | `POST /ml/regressao-linear`, `/ml/comparacao-modelos`, `/ml/selecao-variaveis` (`check_thread_capacity`) e `/ml/regressao-multinivel` (`check_julia_capacity`), com payload validado e resultado cacheado por payload. |
| `services/consulta_indicadores.py` | `IndicadoresBase`: SQL do dashboard e dos fatores, devolvendo `pl.DataFrame`; valida os códigos pedidos contra `dim_indicadores` (`_exigir_indicadores`). |
| `services/linear_models_service.py` | Busca os fatores e despacha o OLS com `executar_no_pool`; `rotulos_municipios` ("Município - UF"). |
| `services/comparacao_service.py` | `ComparacaoModelosService`: matriz das variáveis brutas do ano e despacho da validação comum. |
| `machine_learning/validacao.py` | Partições comuns (`particoes`), PCA no treino (`fatores_treino_teste`), `ajustar_e_prever` e `comparar_modelos`. |
| `machine_learning/ressalvas.py` | Textos das ressalvas que acompanham as respostas dos modelos. |
| `workers/validacao_workers.py` | `worker_comparar_modelos`: comparação com y × ŷ fora da amostra e ressalvas. |
| `workers/__init__.py` | Contrato dos workers (docstring) e `limitar_threads_blas`, o initializer do pool. |
| `workers/regressao_workers.py` | `worker_ols_treinamento`: função pura que ajusta o OLS dentro do worker. |
| `services/pca_service.py` | `PCAService`: matriz do ano, regra da amostra (`selecionar_amostra`), despacho de ajuste, projeção e diagnóstico, leitura dos ajustes. Substitui o `modelagem_service.py`, removido. |
| `workers/pca_workers.py` | `worker_ajustar_pca`, `worker_projetar_pca` e `worker_diagnostico_pca` (VIF com e sem intercepto, correlações). |
| `services/api_ipea.py` | Cliente assíncrono do OData do Ipeadata; só o script `backend/scripts/api_ipea_manual.py` o usa. |
| `services/readme.md` | Notas sobre os indicadores do dashboard. |
| `machine_learning/pca_extractor.py` | `ExtratorPCATematico` (transformador do scikit-learn que faz PCA por tema sobre Polars, com sinal por âncora) e `projetar_tema` (escores a partir de artefatos gravados). |
| `machine_learning/regression_models.py` | `LinearRegressionEngine` (OLS com transformações de y, diagnósticos, IC, AME, replicação do TCC) e as funções `transformar_y`, `transformar_com_lambda`, `reverter_y`, `derivadas_reversao`, `efeito_marginal_medio`, `metricas_escala_taxa`. |
| `machine_learning/mixed_models_regression.py` | `MultinivelEngine` (recebe a função de ajuste; previsões condicionais e marginais, ICC, Nakagawa de Johnson, AME, Tabela 10, diagnósticos de nível 1 e 2, Moran, `validacao_cruzada`) e `AjusteMisto`. |
| `machine_learning/multinivel.jl` | Módulo Julia `Multinivel`: `ajustar` (fórmula por `term()`, MixedModels.jl, NamedTuple de saída), `configurar` (1 thread de BLAS) e `versoes`. |
| `workers/multinivel_workers.py` | Carga do Julia por processo (`modulo_julia`, juliacall sem juliapkg), `ajustar_julia`, initializer do pool Julia com aquecimento e `worker_multinivel`. |
| `services/multinivel_service.py`, `schemas/schema_multinivel.py` | Coleta dos escores com o grupo e o centroide, despacho ao pool Julia (`BrokenProcessPool` → 503) e contratos da rota. |
| `backend/julia/` | Projeto Julia versionado (Project.toml e Manifest.toml): MixedModels, StatsModels, LinearAlgebra e PythonCall. |
| `machine_learning/random_forest.py` | Hiperparâmetros do RF do TCC (`HIPERPARAMETROS_TCC`), `novo_random_forest` (`n_jobs=1`), `particao_tcc` e `avaliar_random_forest`. |
| `machine_learning/selecao_variaveis.py` | `Avaliador` (Gram, VIF, métricas), `selecionar` (exaustivo, forward, backward, substituição) e `avaliar_selecao_aninhada`. |
| `workers/selecao_workers.py`, `services/selecao_service.py`, `schemas/schema_selecao.py` | Worker (seleção + OLS da melhor + ressalvas), serviço (validação das candidatas, amostra) e contratos. |
| `machine_learning/autocorrelacao_espacial.py` | Haversine, pesos kNN esparsos (`pesos_knn`), I de Moran, momentos de Cliff e Ord para resíduos de OLS, permutação e o bloco `diagnostico_espacial` das respostas. |
| `etl/carga_centroides.py`, `backend/scripts/baixar_centroides_ibge_manual.py` | Carga idempotente dos centroides em `dim_municipios` e o download único do IBGE que gera o parquet. |
| `machine_learning/particoes.py` | Partições comuns da validação cruzada (RepeatedKFold 5×3, semente 42). |
| `machine_learning/otimizacao_rf.py` | Espaço de busca, sorteio, contextos da CV aninhada, avaliação de lotes, escolha, resumo e o procedimento sequencial de referência. |
| `workers/random_forest_workers.py` | `worker_random_forest` (payload com y × ŷ e ressalvas) e os workers da otimização. |
| `services/random_forest_service.py`, `services/otimizacao_rf_service.py` | Coleta e despacho do RF; leitura e execução da otimização. |
| `etl/otimizar_random_forest.py` | CLI da otimização (`--ano`, `--especificacao`, `--n-iter`, `--semente`, `--padrao`, `--substituir`). |
| `api/r_random_forest.py`, `schemas/schema_rf.py` | Rotas e contratos do RF e das otimizações. |
| `utils/statstests.py` | Jarque-Bera, Shapiro-Wilk, Shapiro-Francia (Blom + Royston), Breusch-Pagan e VIF. |
| `utils/mapeamentos.py` | Dicionário que mapeia o nome legível para o código do indicador. |
| `etl/catalogo.py` | Catálogo dos indicadores (42) e dos fatores (5): fonte única dos metadados. |
| `etl/fontes.py` | Fontes declarativas (`censo_2010`, `taxas_mvi`): arquivo, mapa de colunas e leitura para o formato longo; indicadores derivados (`DERIVADOS`, `acrescentar_derivados`). |
| `etl/copia.py` | COPY do psycopg para tabela temporária, em lotes CSV. |
| `etl/carregar.py` | CLI da carga (`--catalogo`, `--fonte`), com upsert idempotente e relatório por indicador. |
| `etl/carga_fatores_legado.py` | Escores do TCC no ajuste `legado_2010`. |
| `etl/gerar_fatores.py` | CLI da PCA: ajusta ou projeta um ano e grava o ajuste completo numa transação. |
| `machine_learning/temas_pca.py` | Especificações da PCA temática (`ESPECIFICACOES`: `tcc`, com as 18 variáveis do estudo, e `taxa_pea`), âncoras de sinal, população mínima e indicador Y. |
| `backend/scripts/reproduzir_2010.sh` | Reconstrói os dados de 2010 do zero (migrações, cargas, escores do TCC e `pca_2010`). |
| `backend/alembic.ini`, `backend/migrations/` | Alembic assíncrono: `env.py`, modelo `script.py.mako` e as versões `0001_baseline`, `0002_concilia_indices_orm`, `0003_corrige_codigos`, `0004_pca_versionada`, `0005_especificacao_pca`, `0006_rf_otimizacao` e `0007_centroides_municipios`. |
| `dados_legado/*.parquet` | Base de 2010 (5.596 municípios), fatores dos 282 em duas cópias (float32 com `COD`; float64 sem `COD`) e, desde 06/12, a série de MVI 2008–2022 (`taxas_mvi_2008_2022.parquet`, cópia byte a byte do legado, sha256 `b46aaa8b…26dd5d`) e, desde 07/12, os centroides do IBGE (`centroides_municipios_ibge.parquet`, sha256 `bf73f8eb…78f8`). |
| `backend/tests/` | 232 testes desde 08/12 (32 da Etapa 5: motor multinível contra o notebook e o PDF com o statsmodels; MixedModels.jl contra o notebook e contra o GLS denso, marcados `julia`; rota com o ajuste trocado, 422, 404, 503, 429 e cache; pool Julia real; import do worker sem Julia). Eram 200 em 07/12 (16 do I de Moran: referências da estatística, rotas do OLS e do RF com os centroides versionados). Na Etapa 3b eram 108 testes pytest (13 novos na Etapa 2: ETL, catálogo, COPY, filtro por ajuste; 23 na Etapa 3: PCA contra o TCC e as Tabelas 4 a 7, projeção, âncoras, amostra, CLI, rotas da PCA; 8 na Etapa 3b: `taxa_pea`, especificações, variante da PCA), sem banco (o `conftest.py` bloqueia o `AsyncSessionLocal` e o `get_db`): rotas com repositório falso, health com sessão falsa, cache, OLS ponta a ponta no pool, Shapiro-Francia e OLS contra o notebook legado, pool (recriação após worker morto), semáforo (429), config, BLAS com 1 thread, Swagger fixo. `tests/auxiliares.py` traz a `SessaoFalsa` do templates-stack. |
| `backend/scripts/` | Scripts manuais (Ipeadata, consulta ao banco e PCA), fora da coleta do pytest e da imagem. |
| `backend/Dockerfile` | Build em três estágios sobre `python:3.12-slim-trixie`: Julia (tarball com sha256, projeto instanciado e pré-compilado multi-alvo), builder (uv 0.11.26, venv em `/opt/venv`) e runtime non-root (`/opt/julia*` de root, só leitura; `PYTHON_JULIACALL_EXE`/`PROJECT`), com `--proxy-headers --forwarded-allow-ips`. |
| `backend/.dockerignore` | Lista branca: só `pyproject.toml`, `requirements.txt` e `src/` (sem `src/tests` e `dados_legado`). |
| `backend/pyproject.toml` | Metadados, dependências com `>=`, grupo `dev`, ruff (`select = E, F, I, UP`; line-length 100), mypy estrito com plugin do pydantic e overrides de stubs, pytest. |
| `backend/requirements.txt` | Lock gerado por `uv pip compile`, sem hashes e sem as dependências de dev; alimenta a imagem. |
| `backend/uv.lock` | Lock do uv: runtime idêntico ao `requirements.txt`, mais as ferramentas de dev. |
| `docker-compose.yml` | Sobe nginx, postgres, backend (healthcheck em `/api/health`) e frontend, com portas em `${APP_BIND_IP:-127.0.0.1}`. |
| `frontend/` | Painel React (§2.2): `Dockerfile` (build com Node 22, estáticos no nginx sem root), `nginx-spa.conf` (SPA, 404 em asset ausente), `.dockerignore` em lista branca. |
| `infra/nginx/nginx.conf` + `snippets/` | TLS, cabeçalhos de segurança por location, CSP, gzip, rate limit (API e `/api/ml/`) e proxy de `/api`. |
| `infra/nginx/certs/` (ignorado, exceto o README) | `local.pem` e `local-key.pem`, gerados em cada máquina (§7.1). Os antigos `certificado.crt`/`chave.key` do KDE não são mais usados e podem ser apagados. |
| `infra/postgres/backup_*.dump` | Dump de 07/12, 17:21 (migração 0007, com os centroides). Antes: dump de 06/12, 20:46 (formato custom do pg_dump, migração 0005, com `legado_2010`, `pca_2010` e `pca_2010_taxa_pea`). |
| `infra/postgres/gerar_dump.sh`, `restaurar_banco.sh` | Geram o dump a partir do container e o carregam em outra máquina. |
| `infra/postgres/gerar_schema.sh` | `pg_dump --schema-only` dentro do container → `.claude/schemas/schema.sql`. |
| `README.md`, `roadmap.md`, `novos.md` | README reescrito em 06/12 (ganhos sobre o TCC, metodologia, documentação técnica, árvore real); roadmap original e ideias soltas do autor. |
| `docs/diagnostico_e_roadmap.md` | O plano vigente (fases 0–7 com checkboxes). |
| `legado/` (ignorado) | Código, notebooks, dados e modelos do TCC (Python 3.11, pandas). |
| `dados_novos/` (ignorado) | Arquivos XLS do Ipeadata para 2022 e uma cópia da base de 2010. |
| `.claude/`, `CLAUDE.md` (ignorados) | Regras por pasta, schema do banco (`.claude/schemas/schema.sql`, gerado por `infra/postgres/gerar_schema.sh`), hook e permissões do assistente. Foram versionados de 23/11 a 06/12; em 06/12 saíram do git e de todo o histórico, e ficam só no disco de cada máquina (copie à mão, se precisar delas na outra). |

---

## 6. Dívida técnica e riscos

Situação em 06/12/2026 (Etapa 3): os itens marcados **Resolvido** ou **Parcial** citam o commit; os demais seguem abertos. Quando há tarefa correspondente no roadmap, ela aparece como "roadmap X.Y".

### Alta

| ID | Item | Evidência |
|---|---|---|
| A1 | Backend não inicia; container em loop de reinício. **Resolvido** (`311f4be`). Em 23/11 o container ainda rodava a imagem de 12/10 em loop; foi reconstruído e está `healthy` (§8) | `api/r_ml_models.py:7` (`SyntaxError`) e `:8` (`IndicadoresRepoDep`/`ProcessPoolDep` inexistentes); em `HEAD`, `api/r_dashboard.py:9`; `docker ps` |
| A2 | O OLS quebra mesmo com os imports corrigidos: `.is_empty()` é chamado sobre um `dict`. **Resolvido** (`1343adf`) | `services/linear_models_service.py:28-30`; `services/consulta_indicadores.py:342-345` |
| A3 | Shapiro-Francia com p-valor errado, o que inverte conclusões. **Resolvido** (`7b018d6`) | `utils/statstests.py:58,66-68` (tabela da seção 4.3) |
| A4 | Chave privada TLS, não cifrada, versionada em 2 commits. **Parcial**: fora do índice e rotacionada (`b70bd02`); reescrever o histórico depende de D6 | `infra/nginx/certs/chave.key` (`50d59ef`, `91d53f5`); visibilidade do repositório no GitHub **não verificada** |
| A5 | Duas "taxas de violência" sob o mesmo código, e o metadado não corresponde ao dado. **Resolvido** (`de7afd3`, `68d7b21`): `taxa_homicidios_datasus` e `taxa_mvi` | `etl/carga_inicial.py:69,225`; `etl/carga_consolidada.py:14`; `models/indicadores.py:92` |
| A6 | Números de 2010 incoerentes entre readme e notebook, e não comparáveis entre si (0,617 × 0,683) | `legado/readme.md`; `legado/treinamento_random_forest.py:71-106`; seção 4.6 |
| A7 | Box-Cox, PCA e ajustes feitos sem partição; ŷ sem a inversa da Box-Cox (roadmap 2.6b, necessário para o scatter y × ŷ). **Resolvido** (Etapa 4): ŷ revertido, validação comum com tudo ajustado no treino e otimização do RF com CV aninhada (4.9). Os endpoints de inferência seguem na amostra inteira, como manda a replicação | `machine_learning/regression_models.py:37,64`; `machine_learning/mixed_models_regression.py:45`; `workers/pca_workers.py` (`worker_ajustar_pca`, na amostra inteira) |
| A8 | A imagem do backend inclui o `.venv` local (camada `COPY . .` de 769 MB) e não tem Julia nem sysimage. **Parcial**: com o `.dockerignore` (`2603a4e`), a camada caiu para 291 kB e a imagem de 2,34 para 1,34 GB. Desde o merge, `.dockerignore` em lista branca e `COPY src/` (GNOME); imagem de 1,34 GB em 23/11. **Resolvido** (08/12): Julia e pacotes pré-compilados num estágio próprio; a imagem foi para 3,21 GB (`/opt/julia` 1,0 GB, depot 380 MB, venv 856 MB) | o contexto `./backend` não tem `.dockerignore` próprio (`docker-compose.yml:37`); `backend/Dockerfile:26,53` |
| A9 | O ProcessPool usa `fork` (padrão do Python 3.12 no Linux, verificado) num processo com threads; o Julia é inicializado no import. **Parcial**: `spawn` (`72238e1`), depois `forkserver` com pré-carga dos workers (GNOME, `core/process_pool.py`); **Resolvido** (08/12): o Julia só é carregado pelo initializer do pool Julia (teste: importar o worker não importa o juliacall) | `core/process_pool.py`; `workers/multinivel_workers.py` |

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
| M8 | Dependências não reprodutíveis: sem `uv.lock`, sem hashes, dependências de dev ausentes, `uv:latest`, imagens por tag, pacotes Julia sem versão. **Parcial**: `uv.lock` e ferramentas de dev fixadas (`1f1f43b`); uv do build fixado em 0.11.26 (GNOME). Julia e pacotes fixados em 08/12 (`backend/julia/Manifest.toml`, sha256 do tarball). Faltam hashes e digests das imagens | `backend/pyproject.toml:14-38`; `backend/Dockerfile:16`; `docker-compose.yml:3,18`; `machine_learning/mixed_models_regression.py:23` |
| M9 | Código morto ou duplicado. **Parcial**: `services/resultado_ml.py` removido (`a668700`); `services/modelagem_service.py` removido (`4795c11`) | `services/resultado_ml.py:5,33` (segunda `LinearModelService`, com `await` em método síncrono); `machine_learning/mixed_models_regression.py`; `machine_learning/random_forest.py` (vazio) |
| M10 | `@formula` recebe uma `String`; o R² de Nakagawa só é correto para intercepto aleatório (no legado, também usa variâncias relativas à escala). **Resolvido** (08/12): fórmula por `term()`; Nakagawa de Johnson (2014) | `machine_learning/multinivel.jl`; `machine_learning/mixed_models_regression.py` (`r2_nakagawa`) |
| M11 | Validade de construto dos fatores Emprego e População (decisão do autor). A correlação de 0,695 entre os dois fatores (diagnóstico de 06/12) reforça que o Emprego carrega tamanho populacional. **Parcial** (Etapa 3b): variante `pca_2010_taxa_pea` (r com População 0,038), com o TCC preservado; a colinearidade passa para Pobreza (r = −0,762). Falta a decisão do autor sobre a especificação padrão, depois da comparação por CV (roadmap 4.8); População continua medindo tamanho | seção 4.2 |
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
| B5 | Tipagem: `Literal[dict.keys()]` e retornos anotados como `DataFrame` que devolvem `dict` (mypy estrito: 114 erros em `HEAD`). **Parcial**: `core/`, `api/`, `workers/` e `main.py` limpos; em 23/11 restam 24 erros em 7 arquivos (ETL, PCA, multinível, modelagem, Ipeadata e o `fit` sem anotação do `LinearRegressionEngine`; roadmap 1.13b); mesmo número no início de 06/12; ao fim da Etapa 3, 6 erros em 3 arquivos (`mixed_models_regression.py`, `regression_models.py`, `api_ipea.py`); em 08/12, 1 erro (`api_ipea.py`) | `services/consulta_indicadores.py:24,28,54,132,210,295` |
| B6 | Quartis com interpolação `nearest` (padrão do Polars), diferente da interpolação linear do numpy e do pandas | `services/consulta_indicadores.py:278,280` |
| B7 | Um λ igual a 0 vira `None` (roadmap 2.6b). **Resolvido** (Etapa 4, teste de regressão) | `machine_learning/regression_models.py:130` |
| B8 | O cliente do Ipeadata usa HTTP e cria um `AsyncClient` novo a cada chamada | `services/api_ipea.py:13,19,80` |
| B9 | Dump SQL de 7,6 MB versionado e defasado (não contém senhas). **Resolvido**: substituído por um dump de 08/11 em formato custom (1,9 MB), com scripts de geração e restauração | `infra/postgres/` |
| B10 | O README descreve arquivos que não existem (`requirements.in`, `uv.lock`, `.github/workflows`, `db/`, `ml/`, `infra/postgres/init.sql`); os commits não seguem Conventional Commits. **Resolvido** (`6ca7c5b`): README reescrito sobre a árvore real; commits em Conventional Commits desde 21/10 | `README.md`; `git log` |
| B11 | `pivot(columns=...)` está depreciado (o parâmetro foi renomeado para `on`). **Resolvido** (`4795c11`): `services/pca_service.py` usa `on=`; o arquivo antigo saiu | `services/modelagem_service.py:86` |
| B12 | Logger com nível DEBUG fixo e códigos ANSI | `core/logger.py:34,38` |
| B13 | Resíduo de outro projeto ("indicadores financeiros"). **Resolvido** (`a668700`) | `core/repository.py:19` |

---

## 7. Como rodar

### 7.1 Verificado em 06/12/2026 (Etapas 1 a 3)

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
uv run alembic upgrade head                       # banco de dev em 0007 (head)
uv run alembic check                              # → "No new upgrade operations detected."
uv run pytest                                     # → 232 passed (~60 s; inclui o pool forkserver e o pool Julia de verdade)
uv run pytest -m "not julia"                      # → sem o Julia (os testes `julia` também se pulam sozinhos se ele faltar)
uv run ruff check src tests scripts migrations    # → 19 achados, todos em arquivos não tocados (Ipeadata e um script)
uv run mypy src/novos_fatores_violencia           # → 1 erro (api_ipea); o resto limpo

# Julia para o multinível fora da imagem (uma vez por máquina; ~75 s de pré-compilação)
juliaup add 1.12.6                                # se o `julia` do PATH for outra versão
julia +1.12.6 --project=julia -e 'using Pkg; Pkg.instantiate(); Pkg.precompile()'
# O worker usa o `julia` do PATH e este projeto; para outro executável:
#   PYTHON_JULIACALL_EXE=/caminho/do/julia (e PYTHON_JULIACALL_PROJECT=$PWD/julia)

# Dados de 2010 do zero (idempotente; num banco já carregado informa 0 linhas alteradas)
./scripts/reproduzir_2010.sh                      # ~5 s; POSTGRES_DB=<outro> para um banco descartável

# Centroides do IBGE (já no reproduzir_2010.sh; o download só se a malha mudar)
uv run python scripts/baixar_centroides_ibge_manual.py              # rede; regrava o parquet e imprime o sha256
uv run python -m novos_fatores_violencia.etl.carga_centroides      # → 5570 alterados na 1ª vez, 0 depois

# PCA de um ano (grava o ajuste; reinicie o backend depois, para limpar o cache)
uv run python -m novos_fatores_violencia.etl.gerar_fatores --ano 2010 --substituir   # → pca_2010
uv run python -m novos_fatores_violencia.etl.gerar_fatores --ano 2010 --especificacao taxa_pea --substituir   # → pca_2010_taxa_pea
# Otimização do RF (CV aninhada; ~8–13 min com 4 workers)
uv run python -m novos_fatores_violencia.etl.otimizar_random_forest --ano 2010 --padrao   # → rf_2010_n200
# 2022, quando houver X: ajuste próprio e projeção nos componentes de 2010
#   ... gerar_fatores --ano 2022            → pca_2022
#   ... gerar_fatores --ano 2022 --projetar-com pca_2010 → pca_2022_proj2010
cd ..

# Schema do banco para consulta (depois de cada migração)
./infra/postgres/gerar_schema.sh                  # → .claude/schemas/schema.sql

# Stack completa
docker compose up -d --build backend nginx        # backend healthy; log: "ProcessPool iniciado com 4 workers"
# Frontend (desde 08/12)
cd frontend && npm ci                              # instala pelo package-lock.json versionado
npm run lint && npm run typecheck && npm run build # → limpos
npm run dev                                        # http://localhost:5173/app/, com /api repassado à stack local
docker compose up -d --build frontend && docker compose restart nginx   # painel em https://localhost:8444/app/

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
# Acrescentados na Etapa 3 (06/12, backend reconstruído):
#   GET  /api/pca/ajustes                       → 200, legado_2010 (padrão) e pca_2010
#   GET  /api/pca/ajustes/pca_2010              → 200, 5 fatores e 18 cargas; PCA-2010 → 422
#   GET  /api/pca/ajustes/{legado_2010,pca_2010}/diagnostico → 200, n = 282; VIF sem intercepto
#        = Tabela 4 (pop_total 8.324,29), VIF dos fatores = Tabela 7; 1ª chamada 1,5 s, cache 3 ms
#   GET  /api/pca/ajustes/pca_1999/diagnostico  → 404
#   GET  /api/meta/anos                         → 2008–2022; 2010 com 42 indicadores e os 2 ajustes
#   POST /api/ml/regressao-linear {"ajuste_pca":"pca_2010","transformation":"nenhuma"} → R² = 0,2118
# Acrescentados na Etapa 4 (06/12, backend reconstruído; rotas de modelo com 1,2 s de intervalo):
#   POST /api/ml/regressao-linear {"transformation":"nenhuma","cov_type":"nonrobust"}
#        → R² 0,2118, MSE na escala da taxa 400,89 (1,7 s na 1ª chamada); {} → MSE 419,25
#   POST /api/ml/comparacao-modelos {"especificacoes":["tcc","taxa_pea"]} → 200 em 6,4 s
#        (R² fora: rlm 0,110; log −0,906; bc −0,121; rf 0,221; taxa_pea: 0,076; −0,479; −0,087; 0,219)
#   POST /api/ml/comparacao-modelos {"ano_referencia":2022,"modelos":["rlm"]} → 404
#   POST /api/ml/random-forest {} → 200 em 5,8 s (teste 94/6 0,4296; fora 0,221)
#   POST /api/ml/random-forest {"hiperparametros":"otimizado"} → 200 em 7,7 s (rf_2010_n200; fora 0,237)
#   GET  /api/ml/random-forest/otimizacoes → rf_2010_n200, R² externo 0,217
#   POST /api/ml/selecao-variaveis {} → 200 em 3,1 s (exaustivo; a combinação de §4.9, R² fora 0,270)
#   POST /api/ml/selecao-variaveis {"metodo":"forward","avaliacao_aninhada":true} → 200 em 0,2 s (0,257; aninhada 0,187)
#   POST /api/ml/selecao-variaveis {"candidatas":["gini","taxa_mvi"]} → 422 (desfecho)
# Acrescentados em 07/12 (I de Moran; backend reconstruído):
#   POST /api/ml/regressao-linear {} → 200 em 1,5 s; autocorrelacao_espacial: n 282, k 5,
#        I resíduos 0,460 (z 14,05), I taxa 0,569, 6 ressalvas
#   POST /api/ml/regressao-linear {"transformation":"nenhuma","cov_type":"nonrobust","k_vizinhos":8}
#        → R² 0,2118, I resíduos 0,383; {"ajuste_pca":"pca_2010_taxa_pea"} → I 0,453; {"k_vizinhos":1} → 422
#   POST /api/ml/random-forest {} → 200 em 5,9 s; fora da amostra: folds 0,221, I resíduos 0,385 (z perm. 11,55)
#   POST /api/ml/selecao-variaveis {} → 200 em 3,2 s (OLS da melhor sem Moran: indicadores brutos)
# Acrescentados em 08/12 (multinível; imagem nova, trixie + Julia):
#   log do backend: "Worker Julia pronto: julia 1.12.6, mixedmodels 5.14.0" 17 s depois do ProcessPool
#   POST /api/ml/regressao-multinivel {} → 200 em 1,1 s (2ª chamada, cache: 0,01 s); n 282, 27 UFs,
#        legado_2010, β_emprego −0,9280, corr² 0,6173, ICC 0,350/0,363, I resíduos cond. 0,132, R² fora 0,394
#   POST ... {"efeitos_aleatorios":[]} → 200 em 0,2 s (R² fora 0,465); {"grupo":"regiao","efeitos_aleatorios":[]} → 5 grupos
#   POST ... {"ajuste_pca":"pca_2010_taxa_pea"} → 200 (corr² 0,585; R² fora 0,420); {"reml":false} → AIC 851,35, BIC 887,77
#   POST ... {"ano_referencia":2022} → 404; {"features_x":["fator_populacao"]} (Emprego aleatório sem o fixo) → 422
#   POST /api/ml/regressao-linear {} → R² 0,2288; POST /api/ml/random-forest {} → R² fora 0,221 (inalterados)
#   docker stats: backend 1,1 GiB (API, 4 workers do pool comum e o worker Julia)
# Acrescentados em 08/12 (frontend):
#   GET / → 302, Location /app/ (relativo); GET /app/ → 200, CSP própria, no-cache, X-Frame-Options
#   GET /app/assets/<js> → 200, gzip, "public, max-age=31536000, immutable"; asset inexistente → 404
#   GET /app/modelos?x=1 → 200 (rota do SPA devolve o index.html)
#   Firefox 161 headless (WebDriver BiDi, perfil temporário, driver no scratchpad, sem dependência nova):
#   todas as abas e sub-abas renderizam, sem erro no console; números iguais aos dos testes do backend
#   (282 municípios, média 31,61; PCA = Tabelas 5 e 7; OLS sem transformação R² 0,212 e β = notebook;
#   multinível ICC 35,0%/36,3%, Nakagawa 0,215/0,513, R² fora 0,394, só intercepto 0,465; RF 0,734/0,221/0,430;
#   CV = §4.6); link com ajuste e transformação inexistentes cai nos padrões; rota desconhecida → 404 do SPA
#   GET /api/dashboard/mapa-indicador?indicador=taxa_mvi&ano=2010 → 200 em 0,12 s, 5.540 municípios (282 com
#        população ≥ 100 mil), 291 kB; ano=2022 → população nula; indicador=xyz → 422
#   Seleção de variáveis no painel: exaustivo R² fora 0,270; forward com avaliação aninhada 0,187 (= §4.9)
#   Mapa: malha em /app/assets/municipios_2024.topo-<hash>.json (cache imutável, gzip); taxa de 2010 com 5.540
#        municípios, 1.901 deles com zero (classe própria); amostra com 282; Gini; taxa de 2022; resíduos do
#        multinível e da RLM-BC (282 municípios)
#   Na imagem, como appuser: Julia carregado dos caches de /opt/julia_depot (nada em /tmp/julia_depot/compiled),
#        initializer em 16,6 s, pico de RSS 1,06 GB no processo do worker; /opt/julia_depot e /app sem escrita
```

### 7.2 Não executado

| Comando | Motivo |
|---|---|
| `cd backend && uv run python scripts/pca_extractor_manual.py` | Depende do banco de dev; não roda dentro do pytest. Coberto por `tests/test_pca.py`, que usa os parquets versionados |

---

## 8. Changelog

<!-- Uma entrada por sessão, mais recente primeiro:
### AAAA-MM-DD
- O que mudou (com hashes dos commits)
- O que foi verificado
- Pendências abertas
-->

### 2026-12-09 (painel v2, branch `feat/painel-v2`)

- **Pedidos do autor (08/12):** cores do mapa pelo sentido do indicador, ajuda (?) nos testes, interface de dashboard modular com modais, cores por região nos gráficos, explicação do R² fora negativo, multinível com 3 níveis e várias inclinações, multinível na comparação, tema claro.
- **Backend (sem commits):** `multinivel.jl` com o termo `(1 | superior)` e os termos devolvidos por nome; `mixed_models_regression.py` com `TermoAleatorio`, ICC de 3 níveis, Nakagawa com vários termos, previsão com a região, `previsor_multinivel`; `validacao.comparar_previsores`; `worker_comparar_multinivel`; `comparacao_service` com os dois pools em paralelo e degradação sem o Julia; `check_thread_capacity.segurar_vaga`; schemas (`regiao_uf`, campos de 3 níveis, `rlmm_bc`, `rlmm_bc_intercepto`). Testes novos de 3 níveis (sintético, Julia), do previsor multinível na CV e da rota de comparação (ordem e degradação).
- **Frontend (sem commits):** tokens de cor semânticos (claro e escuro) em `index.css` e store do tema; temas registrados do ECharts (cromo por tema, cores de dados fixas); `AppShell` com barra lateral recolhível; componentes `Painel` (tabela, cores por região, ampliar), `GradeKpi`, `Ajuda` (glossário com o que é, H₀ e como ler), `Modal`, `BarraFiltros` (opções avançadas em modal), `BotaoRessalvas`/`BotaoDetalhe`; cores e formas por região (preferência global persistida); todas as abas reescritas; mapa com rampas vermelha (desfavorável), azul (favorável) e violeta (sem direção), do claro ao escuro, geradas em OKLCH com a luminosidade da rampa azul validada; legenda com casas decimais pela amplitude.
- **Verificado:** 245 testes; ruff e mypy limpos nos arquivos tocados (restam os erros antigos de `services/api_ipea.py` e `scripts/consulta_indicadores_manual.py`, não tocados); lint, typecheck e build do frontend; imagens reconstruídas; 25 telas no Firefox headless (claro e escuro, 1440 e 1920 px), sem erro no console; números de 3 níveis e da comparação acima.
- **Commits** (aprovados pelo autor; cada commit de código verificado sozinho numa worktree descartável): `73400db` avaliador de previsores, `f6019ec` três níveis e várias inclinações, `5e04b6d` multinível na comparação, `634c2e4` painel v2, `d8a817d` documentação; merge `--no-ff` `7a04175` (sem push).
- **Imagens da documentação (pedido do autor, sem commits):** 8 telas do painel em 1920 × 1080, nos dois temas (Firefox headless, `scripts` de captura fora do repositório), convertidas para WebP (q = 85; 1,5 MB no total, contra 4,2 MB em PNG) em `docs/imagens/painel/`; no README, o multinível lado a lado (claro e escuro) no topo e a seção 1.4 com as demais telas, em `<picture>` que segue o tema do leitor. Correção no caminho: os rótulos da PCA (percentuais das barras e valores do heatmap) ganhavam o contorno automático do ECharts e ficavam borrados no tema escuro; agora têm cor explícita e nenhum contorno (texto escuro sobre as células da escala divergente, contraste acima de 5:1 nos dois temas).
- **Pendências:** D7 (especificação do multinível), com B15 como evidência adicional.

### 2026-12-08 (continuação: seleção, otimizações do RF e rota do mapa, branch `feat/selecao-e-mapa`)

- **Início:** os cinco commits da Etapa 6, aprovados pelo autor, entraram em `main` pelo merge `--no-ff` `3c9eb53` (sem push), depois de lint, typecheck e build de cada commit de código numa worktree descartável (o primeiro leva um `App.tsx` intermediário, só com o 404, para compilar sozinho).
- **Alterações (sem commits):**
  - `GET /api/dashboard/mapa-indicador` (`IndicadoresBase.mapa_indicador`, `ValorMunicipio`), com testes da consulta (código como parâmetro, 422 para indicador desconhecido) e da rota;
  - telas: seleção de variáveis (sub-aba de Modelos, candidatas na URL, padrão = as 18 da PCA) e otimizações do RF (na vista do RF); colunas de texto alinhadas à esquerda nas tabelas.
- **Verificado:** 236 testes; ruff e mypy limpos nos arquivos tocados; lint, typecheck e build do frontend limpos; rota pelo nginx (5.540 municípios com a taxa em 2010, 282 com 100 mil habitantes ou mais; 2022 sem população; 422); telas no Firefox headless com os números de §4.9 (exaustivo 0,270; forward aninhado 0,187) e a `rf_2010_n200`.
- **Commits** (aprovados pelo autor): `9c3893c` rota do mapa, `637cdbe` telas, `22f6121` documentação.
- **Mapa (aprovado pelo autor; sem commits):** mapshaper 0.8.21 (desenvolvimento) e `topojson-client` 3.1.0; `scripts/gerar_malha.mjs` e a malha gerada (determinística: mesmo sha256 em duas rodadas; 5 s e 780 MB de pico); aba do mapa (indicador por município com classes por quantis e classe própria para zeros, recorte da amostra, camadas de resíduos, tabela dos extremos e ressalvas do coroplético). Verificado no Firefox headless em seis combinações, sem erro no console.
- **Ambiente:** às 17:58 os containers da stack foram removidos de uma vez (fora desta sessão, sem comando meu, com cara de `docker compose down`); o volume do banco ficou intacto. Subi a stack para os testes do mapa e a desliguei no fim, para devolver o estado anterior.

### 2026-12-08 (Etapa 6: frontend, merge `3c9eb53`)

- **Início:** os seis commits da Etapa 5, aprovados pelo autor, entraram em `main` pelo merge `--no-ff` `a7769e7` (sem push). Antes, cada commit de código foi testado sozinho numa worktree descartável: os dois primeiros falhavam porque o teste do motor importava o schema da API, que estava no commit seguinte; a branch, só local, foi refeita com o schema no commit do motor (árvore final idêntica) e os três passaram (218, 219 e 232 testes). Branch nova `feat/frontend` a partir de `a7769e7`.
- **Alterações (sem commits, à espera da aprovação do autor):**
  - `frontend/` a partir do `templates-stack` (`824e395`), sem `core/auth`, `Hub`, `CardBloqueavel`, worker ELK e `elkjs`; `package-lock.json` versionado;
  - módulo `painel` (schemas, API, página e abas), tema do ECharts com a paleta validada e grade sólida, construtores de gráfico (y × ŷ, resíduos, Q-Q, barras com erro, intervalos), tabelas estatísticas e controles;
  - `frontend/Dockerfile`, `nginx-spa.conf`, `.dockerignore`; serviço `frontend` no compose; `location = /`, `/app/` e `/app/assets/` no `nginx.conf`.
- **Verificado:** `npm run lint`, `npm run typecheck` e `npm run build` limpos; imagem de 31,6 MB; rotas e cabeçalhos pelo nginx; navegação real no Firefox headless em todas as abas (§7.1). Corrigido no caminho: o redirect da raiz perdia a porta (agora relativo), o fundo decorativo alargava a página, eixos com ponto decimal, linhas quebradas nas tabelas de testes e a escala do R² da comparação achatada pelo Log-RLM (eixo limitado a [−1; 1], com aviso).
- **Justificativa registrada (pergunta do autor):** por que o multinível passa os dados pelo juliacall como arrays, sem Arrow nem DataFrames (§4.4, com as medições).
- **Pendências:** commits e merge; mapa (5.6: escolher a ferramenta de simplificação da malha, dependência nova); telas de seleção de variáveis e de otimizações do RF (5.8b); 2010 × 2022 (5.9, depende de 2022); Etapa 7 (infra, CI e deploy).

### 2026-12-08 (Etapa 5: multinível, merge `a7769e7`)

- **Início da sessão:** `main` = `origin/main` (`03046e9`), sem divergência; branch nova a partir dele. O índice da memória do assistente apontava para um arquivo que não existe mais (levas de 07/12); a linha saiu.
- **Commits** (aprovados pelo autor; merge `--no-ff` `a7769e7`): `f2f4674` projeto Julia; `e79b7b0` motor, worker, schema e testes; `18208db` pool Julia; `57da40b` rota e service; `ccfc489` Dockerfile; `2a21da5` documentação.
- **Alterações:**
  - `backend/julia/` (Project.toml e Manifest.toml: MixedModels 5.14.0, StatsModels 0.7.10, LinearAlgebra, PythonCall 0.9.35), criado com o Julia 1.12.6;
  - `machine_learning/multinivel.jl` e `machine_learning/mixed_models_regression.py` (reescrito: `MultinivelEngine`), `workers/multinivel_workers.py`;
  - `core/process_pool.py` (pool Julia), `core/check_thread_capacity.py` (`check_julia_capacity`; o semáforo passou a um `asynccontextmanager`), `core/erros_http.py` (`Indisponivel` → 503), `core/config.py` (`AQUECER_JULIA`), `main.py` (lifespan);
  - `services/multinivel_service.py`, `schemas/schema_multinivel.py`, `POST /api/ml/regressao-multinivel`;
  - testes: `test_multinivel.py`, `test_api_multinivel.py`, `test_process_pool.py`, `auxiliares.ajustar_misto_statsmodels`, marcador `julia` no `pyproject.toml`, `AQUECER_JULIA=false` no `conftest.py`;
  - `backend/Dockerfile` (estágio do Julia; base trixie) e `backend/.dockerignore`;
  - regras em `.claude/rules/` (infra, core, endpoints; ignoradas pelo git), roadmap, este documento, README e achados.
- **Verificado:**
  - o MixedModels.jl reproduz o notebook (células 16 e 17) e o PDF (ICC, Tabelas 9 e 10), e os erros-padrão dele são os do GLS denso (§4.4); os cálculos derivados também são testados com o statsmodels no lugar do Julia;
  - 232 testes (os 4 `julia` e o do pool Julia rodam nesta máquina); ruff e mypy limpos nos arquivos tocados (restam 19 achados do ruff e 1 erro do mypy, no Ipeadata e num script);
  - imagem reconstruída (3,21 GB), Julia carregado dos caches pré-compilados como `appuser`, stack no ar e smoke test pelo nginx (§7.1).
- **Achados:** §4.4 (o desempenho do multinível vem da UF; a inclinação aleatória de Emprego piora a previsão; o intercepto de UF absorve a maior parte da dependência espacial; R² de Nakagawa 0,215/0,513, não 0,213/0,517; p-valores e linhas de variância da Tabela 10 do RLMM-BC diferentes do notebook). Registrados em `achados_para_revisao.md` (A13, A14, B12–B14).
- **Pendências:** multinível na comparação comum com a PCA por fold (roadmap 4.8b); especificação do multinível (4.13); memória do worker Julia (~1 GB) no deploy barato; dump do banco inalterado (a etapa não mexeu em dados).

### 2026-12-07 (Etapa 4, fim: I de Moran, branch `feat/autocorrelacao-espacial`)

- **Início da sessão:** as 21 levas de 06/12 já eram commits em `main` (= `origin/main`, `c61f7bb`); branch nova a partir dele.
- **Alterações (sem commits, à espera da aprovação do autor):**
  - `backend/scripts/baixar_centroides_ibge_manual.py` e `dados_legado/centroides_municipios_ibge.parquet` (5.570 centroides do IBGE);
  - migração `0007_centroides_municipios` (`dim_municipios.latitude/longitude`, CHECKs) e o ORM;
  - `etl/carga_centroides.py` e o passo novo no `reproduzir_2010.sh` (agora 6 passos);
  - `machine_learning/autocorrelacao_espacial.py` e os testes de referência;
  - OLS e RF: `get_fatores(get_coordenadas=True)`, `k_vizinhos` no payload e na chave do cache, `diagnosticos.autocorrelacao_espacial` (OLS) e `fora_amostra.autocorrelacao_espacial` (RF), ressalva do Moran; a amostra do OLS passou a ser ordenada por código IBGE (a permutação depende da ordem);
  - dump novo (o de 06/12, 21:24, saiu) e `.claude/schemas/schema.sql` regenerado.
- **Verificado:**
  - testes de referência (§4.10); 200 testes; ruff limpo nos arquivos tocados (32 achados antigos em outros arquivos); mypy só com os 4 erros antigos;
  - migração `0007` em `upgrade`, `downgrade` e `upgrade`; `alembic check` limpo; backup anterior fora do repositório;
  - carga dos centroides idempotente (5.570 alterados, depois 0); `reproduzir_2010.sh` num banco descartável igual ao de dev (contagens e md5 dos centroides); dump restaurado num banco descartável com as mesmas contagens (bancos removidos);
  - backend reconstruído e smoke test pelo nginx (§7.1).
- **Achado:** §4.10 (resíduos com I = 0,46; efeitos fixos de UF levam a 0,13).
- **Malha municipal:** `BR_Municipios_2024` (SIRGAS 2000) copiada para `dados_geo/BR_Municipios_2024/` (ignorada pelo git; `.shp` com sha256 `679c5818…`, idêntico ao original); campos lidos do `.dbf` (`CD_MUN`, `NM_MUN`, `SIGLA_UF`, `AREA_KM2` etc.). Ainda não usada: a simplificação para o mapa entra no roadmap 5.6.
- **Pendências:** commits e merge (decisão do autor); decisões de §4.8 (São Paulo, especificação padrão, CV por blocos espaciais, modelos espaciais); Etapa 5 (multinível com MixedModels.jl, com o Moran dos resíduos condicionais).

### 2026-12-06 (Etapa 4, parte 3, branch `feat/selecao-variaveis`)

- **Sem commits** (levas em `refactor/levas/`):
  - 19 `feat(ml): seleção de variáveis com restrição de VIF`;
  - 20 `feat(api): POST /ml/selecao-variaveis`;
  - 21 documentação.
- **Verificado:**
  - métricas das matrizes de Gram contra o statsmodels (R², R² ajustado, AIC, BIC, RMSE fold a fold; sem transformação e com Box-Cox), VIF contra o `variance_inflation_factor`, métodos contra dados sintéticos com resposta conhecida (par verdadeiro encontrado, par colinear rejeitado);
  - 184 testes; cada leva passa sozinha; ruff (32 achados) e mypy (4 erros) só em arquivos não tocados;
  - smoke test pelo nginx com o backend reconstruído (§7.1).
- **Achado:** §4.9 (o otimismo da seleção: 0,257 no critério, 0,187 na avaliação aninhada).
- **Pendências da Etapa 4:** I de Moran nos resíduos (precisa dos centroides do IBGE: download por script, dado público); decisão do autor sobre São Paulo e a cauda do fator População (§4.6) e sobre a especificação padrão (tcc ou taxa_pea); restaurar ou não `.claude/settings.json` e o hook.
- **Amanhã:** `refactor/levas/aplicar.sh` (21 commits em 4 branches empilhadas: `feat/emprego-taxa-pea` → `feat/ols-completo` → `feat/random-forest` → `feat/selecao-variaveis`), merge em `main` e push.

### 2026-12-06 (Etapa 4, parte 2, branch `feat/random-forest`)

- **Sem commits** (levas em `refactor/levas/`):
  - 12 `refactor(ml): partições comuns em módulo próprio`;
  - 13 `feat(ml): avaliação do Random Forest do TCC`;
  - 14 `feat(banco): tabela rf_otimizacao` (migração `0006`);
  - 15 `feat(ml): otimização do RF com CV aninhada pela CLI`;
  - 16 `feat(api): POST /ml/random-forest e leitura das otimizações`;
  - 17 `chore(banco): dump com a otimização rf_2010_n200`;
  - 18 documentação.
- **Verificado:**
  - o scikit-learn 1.9 reproduz o `modelo_rf_683.pkl` (previsões com |Δ| < 10⁻¹³; teste, Tabela 11, Figura 20 nos testes);
  - a otimização repartida no pool dá exatamente o resultado do procedimento sequencial (teste com configurações baratas);
  - migração `0006` em `downgrade` e `upgrade`; `alembic check` limpo; backup anterior fora do repositório;
  - `rf_2010_n200` gravada pela CLI no banco de dev; dump novo restaurado num banco descartável com as mesmas contagens (banco removido);
  - cada leva passa no pytest sozinha (134, 139, 139, 145 e 155 testes); ruff e mypy limpos nos arquivos tocados;
  - backend reconstruído e smoke test pelo nginx (§7.1).
- **Achados:** §4.5 (otimização não melhora o RF: 0,217 ± 0,045 fora da amostra; validação temporal mede persistência).
- **Pendências:** seleção de variáveis (4.10); I de Moran; tempo das rotas de modelo numa VM barata (comparação 6,4 s e RF 5,8–7,7 s nesta máquina, com teto de 18 s).

### 2026-12-06 (Etapa 4, parte 1, branch `feat/ols-completo`)

- **Sem commits** (levas em `refactor/levas/`, como na Etapa 3b):
  - 07 `feat(ols): ŷ na escala da taxa, IC 95%, AME e replicação do TCC`;
  - 08 `feat(api): OLS devolve observado × previsto, AME e ressalvas`;
  - 09 `feat(ml): validação cruzada comum com a PCA ajustada no treino`;
  - 10 `feat(api): POST /ml/comparacao-modelos`;
  - 11 documentação.
- **Verificado:**
  - Tabelas 8 (SW e BP), 9 (MSE e RMSE de RLM, Log e BC) e 10 (replicação de Log e BC) reproduzidas nos testes;
  - AME e erro-padrão conferidos contra derivação numérica (Box-Cox, ln, log10; HC3); sem transformação, AME = β;
  - validação comum: com um indicador por tema, as previsões fora da amostra batem com a OLS do statsmodels nos mesmos folds (|Δ| relativo < 10⁻⁹); os escores do treino não mudam quando as linhas de teste mudam; o λ do fold é o do y de treino;
  - cada leva passa no pytest sozinha (121, 122, 128 e 134 testes); ruff limpo nos arquivos tocados; mypy com os 4 erros antigos (multinível e Ipeadata).
- **Achados:** §4.6 (R² da Tabela 9 em escalas diferentes; São Paulo; RF 0,734 → 0,221; `taxa_pea` pior na OLS; armadilha do `LinearRegression` do sklearn 1.9).
- **Pendências:** decisão do autor sobre São Paulo e a cauda do fator População; smoke test pelo nginx depois de reconstruir o backend; RF com rota própria e otimização (4.5, 4.9); seleção de variáveis (4.10).

### 2026-12-06 (Etapa 3b, branch `feat/emprego-taxa-pea`)

- **Sem commits nesta sessão**, a pedido do autor: as alterações ficam no working tree, organizadas em levas sequenciais em `refactor/levas/` (ignorado pelo git). Cada leva é um patch (`NN-slug.patch`), com a mensagem pronta (`.msg`) e a branch de destino (`levas.tsv`). `verificar.sh` confere que as levas reproduzem o working tree; `testar_levas.sh` roda o pytest depois de cada leva numa worktree descartável; `aplicar.sh` transforma as levas em commits, em ordem (só no índice, porque o working tree já tem o conteúdo final). Levas da Etapa 3b:
  - 01 `feat(etl): indicador derivado taxa_pea`;
  - 02 `feat(banco): especificação da PCA em pca_ajuste` (migração `0005`);
  - 03 `feat(pca): variante taxa_pea lida da especificação do ajuste`;
  - 04 `feat(etl): gerar_fatores com --especificacao` (com `reproduzir_2010.sh`);
  - 05 `chore(banco): dump com a taxa_pea e o ajuste pca_2010_taxa_pea`;
  - 06 documentação (roadmap, ESTADO, README).
- **Verificado:**
  - cada leva passa no pytest sozinha (103, 103, 103 e 108 testes nas levas 01–04); ruff e mypy limpos nos arquivos tocados (restam os 37 achados do ruff e os 6 erros do mypy de antes, em arquivos não tocados);
  - migração `0005` em `downgrade` e `upgrade` no banco de dev; `alembic check` limpo; backup anterior à migração guardado fora do repositório;
  - carga da `taxa_pea`: 5.565 valores na primeira rodada, 0 alterados na segunda;
  - `pca_2010_taxa_pea` gravado; uma projeção de teste nele herdou a especificação e reproduziu os escores (|Δ| < 10⁻¹⁵), e foi apagada; projetar com outra especificação é recusado;
  - `reproduzir_2010.sh` num banco descartável: contagens e escores dos 3 ajustes idênticos aos do banco de dev (md5 por `cod_ibge`); banco removido;
  - dump novo restaurado num banco descartável com as mesmas contagens (banco removido); o dump anterior foi apagado.
- **Resultado:** §4.2 (variância do Emprego 50,2% → 84,4%; r com População 0,695 → 0,038; r com Pobreza −0,405 → −0,762).
- **Arquivos do assistente:** `.claude/rules/` e `.claude/schemas/` não estavam no disco, ao contrário do que diz a entrada anterior: o `filter-branch` também os apagou do working tree. Foram restaurados do commit anterior à reescrita (`8301c5f`, ainda no reflog) e regenerados (`schema.sql`, com a `0005`). `.claude/settings.json` e o hook `protect-files.sh` **não** foram restaurados, porque mudam permissões e hooks: decisão do autor (estão no mesmo commit).
- **Pendências:**
  - amanhã: `refactor/levas/aplicar.sh` (ou commits à mão, na ordem de `levas.tsv`) e o merge das branches;
  - decisão do autor: especificação padrão de 2010, depois da comparação por CV (roadmap 4.8);
  - backend do compose ainda roda o código anterior: reconstruir antes do smoke test (fim da Etapa 4).

### 2026-12-06 (merge, push e saída dos arquivos do assistente)

- **Merge:** `feat/dados-n-anos` e `feat/pipeline-pca` entraram em `main` por fast-forward; 100 testes passando; o autor fez o push.
- **Histórico reescrito:** a pedido do autor, `CLAUDE.md` e `.claude/` foram removidos de todos os commits das branches locais (`git filter-branch --index-filter`, com `--prune-empty`); a árvore de arquivos do projeto ficou idêntica à anterior, menos esses 13 arquivos. **Todos os hashes mudaram**, então os hashes citados neste documento e no roadmap (Etapas 1 a 3) apontam para commits que deixaram de existir depois do force-push; o assunto de cada commit permanece igual e serve de chave de busca. Os arquivos continuam no disco, agora ignorados.
- **Pendências:**
  - o `origin/main` ainda tem o histórico antigo até um force-push (`git push --force-with-lease origin main`, feito pelo autor; vai contra a regra "nunca force-push" do `CLAUDE.md`, aberta por decisão dele nesta sessão);
  - a máquina GNOME precisa refazer o clone (ou `git fetch` e `git reset --hard origin/main`) depois do force-push;
  - o `CLAUDE.md` ainda afirma que `.claude/` é versionado, e o rascunho dele fica só no disco;
  - remover do GitHub não apaga cópias já feitas (forks, caches de visualização, clones); não verifiquei se algum desses arquivos continha dado sensível (**não verificado**); confira o bundle de backup antes de dar o assunto por encerrado.

### 2026-12-06 (Etapa 3, branch `feat/pipeline-pca`)

- **Branch:** `feat/pipeline-pca`, criada a partir de `feat/dados-n-anos` (a Etapa 3 depende das tabelas da 0004). As duas aguardam o merge em `main`, que fica a cargo do autor.
- **Commits:**
  - `c984305`: sinal de cada fator fixado por variável âncora (`ANCORAS_SINAL`), no lugar da inversão fixa de Infraestrutura e Emprego;
  - `4795c11`: `workers/pca_workers.py` (ajuste e projeção, numpy) e `services/pca_service.py` (matriz do ano, regra da amostra, despacho); sai o `modelagem_service.py`; teste 3.2 contra o TCC e as Tabelas 5 e 6;
  - `f406f74`: CLI `etl/gerar_fatores.py` (ajuste recalculado ou projetado, `--padrao`, `--substituir`); `reproduzir_2010.sh` passa a gerar o `pca_2010`;
  - `2b3a7a4`: `GET /api/pca/ajustes`, `/api/pca/ajustes/{cod}` e `/api/meta/anos`;
  - `96c074d`: `worker_diagnostico_pca` (VIF com e sem intercepto, VIF dos fatores, correlações), testado contra as Tabelas 4 e 7;
  - `119af48`: `GET /api/pca/ajustes/{cod}/diagnostico`, no pool e cacheado;
  - `570ec52`: dump novo, com o `pca_2010`.
- **Verificado:**
  - escores do `pca_2010` iguais aos do TCC com |Δ| < 2×10⁻⁴ e correlação > 1 − 10⁻⁹; Tabelas 4 (18 linhas, sem intercepto), 5, 6 e 7 reproduzidas; projeção nos artefatos gravados reproduz o ajuste (|Δ| < 10⁻¹⁰);
  - o scikit-learn 1.9.0 inverte o fator Emprego em relação à 1.5.2 do TCC; com as âncoras, a orientação do estudo se mantém;
  - OLS sobre o `pca_2010`: R² = 0,2118 e β_emprego = −10,8367, iguais aos do `legado_2010`;
  - dump restaurado num banco descartável com as mesmas contagens (banco removido);
  - 100 testes; ruff e mypy limpos nos arquivos tocados (37 achados do ruff e 6 erros do mypy restantes, todos em arquivos não tocados);
  - smoke test pelo nginx com o backend reconstruído (§7.1).
- **Achado metodológico:** o VIF da Tabela 4 é não centrado (sem intercepto). Com o VIF usual, a colinearidade severa continua em 12 das 18 variáveis, mas as de infraestrutura ficam abaixo de 10 (energia elétrica: 5,1 contra 4.283,77). A conclusão do TCC (a PCA era necessária) se mantém; a magnitude atribuída a algumas variáveis, não (§4.2).
- **Pendências:**
  - merge de `feat/dados-n-anos` e `feat/pipeline-pca` em `main` (decisão do autor) e push;
  - alterações do autor ainda não commitadas: a regra de branches no `CLAUDE.md` e o `.gitignore` que ignora `.claude` inteiro (contradiz o `CLAUDE.md`);
  - o ajuste padrão de 2010 continua sendo o `legado_2010`; trocar para o `pca_2010` (`gerar_fatores --ano 2010 --padrao --substituir`) é decisão do autor, e os resultados não mudam além de 2×10⁻⁴ nos escores;
  - Etapa 4: OLS com ŷ na escala da taxa, IC, AME e replicação TCC; validação cruzada comum (PCA, scaler e λ ajustados só no treino); Random Forest; I de Moran.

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

# Diagnóstico + Roadmap: Novos Fatores da Violência Letal Urbana

## Contexto
O projeto ficou parado e você perdeu o fio do roadmap. Pedido: (1) onde o projeto está em relação ao produto final, (2) problemas no que já existe e as soluções, (3) roadmap granular até o fim, (4) o que trazer de `~/Documentos/projetos/templates-stack` (foco em `backend/**/core/*` e `infra/`).

Decisões tomadas por você nesta sessão:
- **Produto público, sem login.** Não trazer JWT/permissões; ETL e recálculo de PCA rodam só via CLI (nenhum endpoint de escrita).
- **Manter o psycopg3** (sem migrar para asyncpg). O CLAUDE.md precisa ser corrigido.
- **Manter o Julia, isolado** num processo dedicado, com pacotes pré-compilados no build da imagem.

**Data:** 2026-11-20 (atualizado no mesmo dia: CLAUDE.md e regras reescritos, `ESTUDO_2010.pdf` adicionado à raiz, e as peças do templates-stack que cabiam na fase atual trazidas: Fase 0 quase toda, núcleo da Fase 1 e parte da Fase 6). Itens concluídos estão riscados; o que sobrou de um item parcial virou uma tarefa "b" logo abaixo. Cada fase do roadmap vira um plano próprio quando for executada (a regra de "mais de 2 arquivos → plano antes" continua valendo).

**Atualização 2026-11-23 (merge KDE × GNOME, commit `653ae43`).** Este documento foi escrito no GNOME sem conhecer o trabalho feito no KDE entre 21/10 e 08/11 (as duas máquinas partiram de `7d4b8f0`). O merge juntou os dois lados: a arquitetura do GNOME (pool, erros, infra) e o que o KDE já tinha resolvido (testes, schemas, bugs do dashboard, Shapiro-Francia, prefixo `/api`). Os itens fechados pelo KDE estão marcados **(KDE)**. O retrato verificado do código, com a linha de base do legado, está em [`ESTADO_ATUAL.md`](ESTADO_ATUAL.md). Este arquivo agora é versionado em `docs/` (antes ficava em `refactor/`, ignorado pelo git, e foi isso que deixou as duas máquinas divergirem).

Base da análise: li todo o backend (~2,3 mil linhas), a infra, o README, o roadmap.md, as regras em `.claude/` e o template inteiro. **Não executei** ruff, mypy, pytest nem o app: ruff e mypy não estão no `.venv`, e não rodo nada contra o banco.

---

## 1. Onde o projeto está (em relação aos 5 sprints do `roadmap.md`)

| Sprint | Situação | % |
|---|---|---|
| 1. Fundação (docker, modelagem, BD) | Compose (postgres + backend + nginx) e modelos SQLAlchemy prontos. Falta: Alembic (instalado, sem uso; o schema é criado via `create_all`), ruff/mypy limpos, `.claude/schemas/` | ~65% |
| 2. ETL | Dados de 2010 carregados a partir dos parquets legados (`etl/carga_inicial.py`, `etl/carga_consolidada.py`). Cliente IPEA existe (`services/api_ipea.py`), mas nada o usa. **2022: zero.** | ~40% |
| 3. Estatística + API | 4 endpoints de dashboard (com bugs) e 1 endpoint OLS funcional. PCA implementado, mas não ligado a nada nem persistido. Multinível (Julia) sem endpoint e com bugs. `random_forest.py` vazio | ~35% |
| 4. Frontend | `frontend/` só tem `.gitkeep` | 0% |
| 5. Integração e segurança | Nginx com TLS self-signed e rate limit; container non-root. Frontend comentado no compose e no nginx; sem testes de integração; sem CI | ~20% |

**Total estimado: ~30% do produto final.** O núcleo estatístico (OLS + testes) e o modelo de dados são a parte mais madura. Dados de 2022, frontend e modelos avançados ainda não existem.

> Depois do merge de 23/11: Sprint 3 em ~45% (as 4 rotas do dashboard corrigidas e testadas; OLS com `response_model`, lista branca e pool) e Sprint 5 em ~30% (31 testes sem banco, entre eles o OLS de 2010 reproduzido de ponta a ponta). **Total: ~35%.**
>
> Em 09/12 (branch `feat/painel-v2`): multinível na comparação comum (4.8b), 3 níveis e várias inclinações (4.8c) e o painel v2 (5.11: tema claro, layout de dashboard, ajuda dos testes, cores por região, mapa por sentido do indicador); 245 testes. **Total: ~80%.**
>
> Em 08/12, depois do merge da Etapa 6 (branch `feat/selecao-e-mapa`): telas da seleção de variáveis e das otimizações do RF (5.8b) e a aba do mapa (5.6: malha do IBGE simplificada pelo mapshaper, coroplético de qualquer indicador e mapa dos resíduos dos modelos); 236 testes. **Total: ~78%.** Da Fase 5, falta só o 2010 × 2022 (5.9, depende de 2022). Próximo: Etapa 7 (infra, CI e deploy).
>
> Em 08/12 (Etapa 6, merge `3c9eb53`): painel React em `https://localhost:8444/app/` (5.1–5.5, 5.7, 5.8, 5.10, 6.1b), com visão geral, descritivas, comparação de indicadores, PCA e modelos (OLS, multinível, RF, comparação na CV), cada modelo com o y × ŷ e o painel de testes; navegação verificada no Firefox headless. **Total: ~75%.** Faltam o mapa (5.6, dependência nova), 2010 × 2022 (5.9, depende de 2022) e as telas de seleção de variáveis e de otimizações do RF (5.8b). Próximo: Etapa 7 (infra, CI e deploy).
>
> Em 08/12 (Etapa 5, merge `a7769e7`): multinível com MixedModels.jl num pool Julia dedicado (4.1–4.4, 4.7), imagem com o Julia pré-compilado (6.3b) e I de Moran dos resíduos condicionais (4.11); 232 testes. **Total: ~65%.** Achados (ESTADO §4.4): o RLMM-BC do notebook é reproduzido em todas as referências; fora da amostra, com o BLUP da UF, R² 0,39 (0,47 só com intercepto aleatório), acima do RF (0,22), mas só com os efeitos fixos, −0,05; o intercepto de UF leva o I de Moran dos resíduos de 0,46 para 0,13. Próximo: Etapa 6 (frontend) ou o multinível na comparação comum (4.8b).
>
> Em 07/12 (fim da Etapa 4, branch `feat/autocorrelacao-espacial`): centroides do IBGE no banco (`0007`) e I de Moran dos resíduos no OLS e no RF (4.11); 200 testes. **Total: ~60%.** Achado: resíduos do RLM-BC com I = 0,46 (z = 14), 0,13 com efeitos fixos de UF (ESTADO §4.10). Próximo: Etapa 5 (multinível, 4.1–4.4 e 4.7).
>
> Em 06/12 (Etapa 4, branch `feat/selecao-variaveis`): seleção de variáveis com restrição de VIF (4.10); 184 testes. **Total: ~58%.** ~~Falta na Etapa 4: I de Moran (centroides do IBGE)~~ (07/12) e a decisão sobre São Paulo e a cauda do fator População.
>
> Em 06/12 (Etapa 4, branch `feat/random-forest`): RF com rota própria (4.5) e otimização com CV aninhada pela CLI (4.9); 155 testes. **Total: ~56%.**
>
> Em 06/12 (Etapa 4, branch `feat/ols-completo`): OLS completo (2.6b) e validação comum com `POST /ml/comparacao-modelos` (4.8); 134 testes. **Total: ~52%.**
>
> Em 06/12 (Etapa 3b, branch `feat/emprego-taxa-pea`): variante `taxa_pea` do fator Emprego (3.10), com a especificação gravada em cada ajuste; 108 testes. **Total: ~48%.**
>
> Em 06/12 (Etapa 3, branch `feat/pipeline-pca`): Sprint 2 em ~75% (fatores gerados e versionados pela CLI) e Sprint 3 em ~55% (PCA ligada, persistida e lida pela API, com diagnóstico de multicolinearidade; 100 testes). **Total: ~47%.**
>
> Em 06/12 (Etapa 2, branch `feat/dados-n-anos`): Sprint 2 em ~70% (ETL genérico por fonte com COPY, série MVI 2008–2022, catálogo, reconstrução do zero; falta 2022 e a geração dos fatores). **Total: ~43%.**
>
> Em 06/12 (Etapa 1 do plano aprovado): Sprint 1 em ~85% (Alembic com baseline e conciliação, `.claude/schemas/schema.sql` gerado do container; falta o mypy strict no projeto todo) e Sprint 5 em ~35% (64 testes sem banco, health com banco, cache). **Total: ~38%.**

---

## 2. Problemas encontrados e soluções

### 2.1 Críticos (segurança e higiene do repositório)
1. ~~**Chave privada TLS versionada**: `infra/nginx/certs/chave.key` (commit 50d59ef). → `git rm --cached`, gerar novo par com mkcert (`local.pem`/`local-key.pem`, como em `templates-stack/infra/nginx/certs/README.md`) e ignorar `*.pem` e `certs/*.key`. A chave é self-signed de localhost, então o risco é baixo, mas ela precisa ser trocada.~~ **(resolvido em 2026-11-20: fora do índice do git e par novo gerado; a chave antiga continua no histórico)**
2. ~~**Dump com dados versionado**: `infra/postgres/backup_fatores_violencia_20260827_184439.sql` (7,6 MB, 233 mil linhas). → Tirar do git e guardar o backup fora do repositório. Gerar um dump **só de schema** em `.claude/schemas/` (exigido pelo CLAUDE.md e ausente hoje). Você roda o `pg_dump --schema-only` localmente, porque ele é negado nas permissões do Claude.~~ **(parcial: dump fora do git; falta o dump só de schema, tarefa 0.3)**
3. ~~**A imagem do backend copia `.venv` e os parquets**: o build usa o contexto `./backend`, então o `.dockerignore` da raiz não vale ali, e o `COPY . .` (`backend/Dockerfile`) leva tudo. → Criar `backend/.dockerignore` em lista branca (o do template) e copiar só `src/`.~~ **(feito em 2026-11-20)**
4. ~~**Erros internos vazam para o cliente**: `detail=f"...: {str(e)}"` em `api/r_dashboard.py:36,62,88,112`. → `core/erros_http.py` do template (seção 4).~~ **(feito em 2026-11-20)**

### 2.2 Bugs funcionais
Linhas referentes ao código de 20/11 (antes do merge). Linhas riscadas: resolvidas no KDE e trazidas pelo merge.

| Onde                                             | Problema                                                                                                                                 | Solução                                                                                  |
| ------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| ~~`services/consulta_indicadores.py:183`~~       | ~~`if df.is_empty() or normalizacao == 'nenhuma': return vazio`: com o padrão (`'nenhuma'`), **/comparar-indicadores sempre volta vazio**~~ | ~~Separar as condições~~ **(KDE: devolve o DataFrame sem transformar; teste de regressão)** |
| ~~`schemas/schema_dashboard.py:27-28`~~          | ~~`AgregarIndicador.uf`/`cod_ibge` obrigatórios → 500 em `uf`/`regiao`~~                                                                 | ~~Tornar opcionais~~ **(KDE: opcionais; testado nas 3 unidades)**                        |
| ~~`api/r_dashboard.py:95-107`~~                  | ~~`/estatisticas-indicador` sem `ano`; unidade `str`; `ValueError` vira 500~~                                                            | ~~`ano`, `Literal`, 422~~ **(KDE + `EntradaInvalida` do GNOME)**                         |
| `api/r_dashboard.py:65-83`                       | A rota não expõe `pop_minima` nem `normalizacao`, que o service aceita                                                                   | Expor como `Query`                                                                       |
| ~~`api/r_ml_models.py:17`~~                      | ~~`features_x` vai direto para o `select` → 500~~                                                                                        | ~~Lista branca~~ **(KDE: `FatorPCA` em `schemas/schema_ml.py`; 422 testado)**            |
| ~~`consulta_indicadores.py:23`~~                 | ~~`Literal[dict.keys()]` é tipagem inválida (mypy)~~                                                                                     | ~~Remover~~ **(KDE: `UnidadeAgrupamento = Literal[...]`)**                               |
| ~~`consulta_indicadores.py:287-293`~~            | ~~O parâmetro `df: bool` não é usado~~                                                                                                   | ~~Remover~~ **(KDE)**                                                                    |
| ~~`services/resultado_ml.py`~~                   | ~~Duplicata morta de `LinearModelService`~~                                                                                              | ~~Apagar~~ **(KDE, `a668700`)**                                                          |
| ~~`utils/statstests.py:68`~~                     | ~~**Shapiro-Francia com σ errado**~~                                                                                                     | ~~Corrigir e limitar a 5 ≤ n ≤ 5000; testar contra referência~~ **(KDE, `7b018d6`: escores de Blom + σ de Royston; testado contra o statstests 1.0.9 do notebook legado)** |
| `machine_learning/regression_models.py:133`      | `if self.lambda_bc` descarta λ = 0.0                                                                                                     | `is not None`                                                                            |
| ~~`services/modelagem_service.py:83-88`~~        | ~~`pivot(columns=...)` está depreciado no Polars 1.x (instalado: 1.43)~~                                                                 | ~~`on=`~~ **(06/12: `services/pca_service.py` usa `on=`; o arquivo antigo saiu)**        |
| ~~`modelagem_service.py`~~                       | ~~O PCA calcula, mas **não grava** em `consolidado_modelagem` nem em `dim_fatores_pca` (tabela vazia); nenhum fluxo o chama~~            | ~~Pipeline CLI~~ **(06/12: `etl/gerar_fatores.py` grava ajuste, variância, coeficientes e escores)** |
| ~~`machine_learning/mixed_models_regression.py:23`~~ | ~~`Pkg.add` no import: precisa de rede em runtime, e o Julia não está na imagem~~ | ~~Instalar e pré-compilar no Dockerfile~~ **(08/12: Julia no initializer do pool Julia; projeto `backend/julia` versionado e pré-compilado na imagem; juliapkg desligado)** |
| ~~`mixed_models_regression.py:104`~~ | ~~`@formula($formula_str)` não transforma uma string em fórmula~~ | ~~API `term()`~~ **(08/12: `multinivel.jl` monta a fórmula com `term()`, sem texto)** |
| ~~`mixed_models_regression.py:68-107`~~ | ~~Usa globais do Julia (`tabela_python`, `modelo_hierarquico`)~~ | ~~Função Julia que devolve o objeto; processo dedicado~~ **(08/12: `Multinivel.ajustar` devolve um NamedTuple; módulo do juliacall, nada no `Main`)** |
| ~~`mixed_models_regression.py:128`~~ | ~~O R² de Nakagawa com `sum(abs2, t.λ)` só vale para intercepto aleatório~~ | ~~Fórmula geral (Johnson 2014)~~ **(08/12: σ²_a = tr(ΣZ'Z)/n, testada contra a média de zᵢ'Σzᵢ)** |
| ~~`tests/api_test.py:79`~~                       | ~~`main()` sem argumentos; depende de rede; não é teste pytest~~                                                                         | ~~Mover para `scripts/`; criar a suíte real~~ **(KDE: `backend/scripts/`; suíte em `backend/tests/`)** |

### 2.3 Arquitetura e robustez
- ~~**Pool de processos** (`main.py:15-22`): `cpu_count - 10` dá sempre 1 worker em máquinas pequenas. O pool fica em `app.state` e é injetado na rota (contra o invariante). Usa o contexto padrão `fork`, que pode travar com threads do Polars/OpenMP. Não se recupera de `BrokenProcessPool`. → `core/process_pool.py` do template.~~ **(feito em 2026-11-20)**
- ~~**Worker fora de `workers/`**: `services/ml_workers.py`, e o PCA despacha um `@staticmethod` que recebe `pl.DataFrame` por pickle. → Mover para `workers/` (funções puras que recebem numpy ou listas).~~ **(OLS movido para `workers/`; em 06/12, a PCA também: `workers/pca_workers.py` recebe numpy)**
- ~~**`core/database.py`**: sem `hide_parameters`, `pool_timeout` nem `pool_recycle`; `get_db` não faz rollback; `statement_timeout` de 60 s igual ao timeout padrão do nginx (deveria ficar abaixo).~~ **(feito em 2026-11-20)**
- ~~**`core/repository.py`**: sem `infer_schema_length=None`, então uma coluna nula nas primeiras 100 linhas quebra a construção do DataFrame; sem modo lazy.~~ **(feito em 2026-11-20)**
- ~~**Schema vs. banco divergem**: o dump tem `ix_consolidado_ano_uf` e o modelo declara `ix_consolidado_ano_taxa`. → Baseline do Alembic.~~ **(06/12: migrações 0001 e 0002)**
- ~~**ETL**: `to_dicts()` de cerca de 250 mil linhas (memória); ano 2010 fixo no código; erros de digitação em `cod_indicador` (`analalfabetismo_15_anos`, `energia_electrica`); `taxa_violencia` duplicada em `fato_indicadores_brutos` e `consolidado_modelagem`.~~ **(06/12: ETL por fonte com COPY; migração 0003 corrige os códigos e separa `taxa_homicidios_datasus` de `taxa_mvi`)**
- ~~**Infra**: o CSP do nginx tem `/api-financeira/` (sobra de outro projeto); `add_header` no nível `http` (as locations com header próprio não herdam); sem gzip, sem `client_max_body_size`, sem timeouts; portas 8088/8444 abertas em `0.0.0.0`; backend sem healthcheck; `uv:latest` sem versão fixa.~~ **(feito em 2026-11-20, exceto o frontend no nginx e no compose)**
- ~~**pyproject**: ruff sem `select`; `mypy --strict` ligado, mas o código está longe de passar (faltam anotações de retorno); sem configuração do pytest.~~ **(parcial: ferramentas configuradas; o código ainda não passa no mypy strict fora de `core/`, `api/`, `workers/` e `main.py`. Em 23/11: mypy com 24 erros em 7 arquivos; ruff com 114 achados, 76 deles E501, que só passou a valer com o `select = ["E", ...]`)**
- ~~**README**: a árvore de pastas não bate com a real (`db/`, `ml/`, `requirements.in` e `uv.lock` não existem).~~ **(06/12: README reescrito)**

---

## 3. Roadmap granular

Ordem: **0 → 1 → 2**. A Fase 3 depende da 1. A Fase 4 depende da 1 (e da 3 para 2022). A Fase 5 pode começar depois da 2 (contratos estáveis), em paralelo com a 3 e a 4. A Fase 6 vem no fim. Cada tarefa é um commit pequeno.

### Fase 0: Higiene do repositório (½ dia)
- [x] 0.1 ~~Tirar `chave.key` e `certificado.crt` do git, gerar certificados com mkcert e ignorar `*.pem` e `certs/*.key`~~ Feito com openssl (o mkcert não está instalado): `local.pem`/`local-key.pem`, não versionados. Os antigos `certificado.crt`/`chave.key` continuam no disco, ignorados: pode apagá-los.
- [ ] 0.1b Trocar o par local por um do mkcert (opcional, evita o aviso do navegador) e decidir se reescreve o histórico do git para remover a chave antiga
- [x] 0.2 ~~Tirar o dump `.sql` do git e guardar o backup fora do repositório~~ O arquivo saiu do índice e `infra/postgres/*.sql` está no `.gitignore`. Ele ainda está em `infra/postgres/`: mova-o para fora do repositório. **Decisão de 23/11:** o dump `.dump` mais recente (formato custom, 1,9 MB, dados públicos agregados, sem dono, privilégios, roles nem senhas) **fica versionado**, para as duas máquinas subirem o mesmo banco (`infra/postgres/gerar_dump.sh` e `restaurar_banco.sh`, do KDE). Só um dump por vez; `.sql` continua proibido.
- [x] 0.3 ~~Gerar o dump só de schema em `.claude/schemas/schema.sql`~~ `infra/postgres/gerar_schema.sh` (06/12); rodar de novo depois de cada migração
- [x] 0.4 ~~Juntar `templates-stack/gitignore.modelo` ao `.gitignore` (`.env.*`, `*.pem`, caches do mypy/ruff/pytest, `frontend/node_modules`, `dist`)~~ Mantidos `.claude`, `ESTUDO_2010.pdf` e `refactor` ignorados, como você tinha configurado.
- [x] 0.5 ~~Criar `backend/.dockerignore` (lista branca do template)~~
- [x] 0.6 ~~Reescrever o CLAUDE.md: psycopg3, sem JWT, caminhos reais, exceção do pool Julia, invariantes, convenções e link para este roadmap. Regras `endpoints`, `queries`, `workers`, `frontend` e `infra` reescritas (paths corrigidos e ampliados para `etl/`, `main.py`, Dockerfile); `security.md` removido~~ Em 23/11, regras do GNOME e do KDE fundidas em `.claude/rules/` (mais `core`, `models`, `schemas` e `testes`), agora **versionadas**, como o `CLAUDE.md`
- [x] 0.7 ~~Atualizar a árvore do README~~ (06/12: README reescrito, abrindo pelos ganhos sobre o TCC, depois metodologia e documentação técnica, com a árvore real)
- [x] 0.8 Conferir o CLAUDE.md contra o `ESTUDO_2010.pdf` (282 municípios, R² ≈ 0,617 no multinível, R² ≈ 0,683 no RF) e comparar o método do estudo com o implementado (variáveis do PCA, Box-Cox, especificação do multinível). Divergências viram tarefas nas Fases 3 e 4. **Parcial (KDE, sem o PDF):** a linha de base do legado foi reproduzida (ESTADO §4.6). O RLM bate com o readme. O RLM-BC e o multinível do readme não batem com o código. O 0,617 é corr²(y, ŷ) condicional dentro da amostra, e o 0,683 é o RF contra a `TAXA_2011` com 94% dos municípios no treino (R² de teste: 0,430). **Concluída em 06/12:** a Tabela 10 do PDF é `inv_boxcox(β, λ) − 1` por coeficiente (bate nas 3 casas); as demais referências do PDF (Tabelas 4, 7, 8, 9, 11 e ICC) estão listadas no ESTADO §4.6 e viram testes nas Etapas 3–5

### Fase 1: Fundação do backend com o `core/` do template (2–3 dias)
- [x] 1.1 ~~`pyproject.toml`: `[dependency-groups] dev`, ruff `select = ["E","F","I","UP"]`, mypy com `plugins = ["pydantic.mypy"]`, `mypy_path = "src"`, `[tool.pytest.ini_options]`. Regenerar o `requirements.txt` com `uv pip compile`~~ O `requirements.txt` não muda (as dependências de produção são as mesmas). ~~Falta configurar o mypy para ignorar a falta de stubs de statsmodels/scipy.~~ **(KDE: `[[tool.mypy.overrides]]`; mais `uv.lock`, `threadpoolctl` como dependência direta e `python_functions = ["test_*"]`)**
- [x] 1.2 ~~Trazer `core/process_pool.py` (forkserver, `MODULOS_DOS_WORKERS`, `executar_no_pool`, recriação do pool quebrado); `MAX_WORKERS` vindo do `.env`; o lifespan do `main.py` usa `iniciar_pool`/`encerrar_pool`~~ `MAX_WORKERS_ML` no `.env`. Depois do merge: se ausente, `calcular_workers_ml` usa as CPUs disponíveis − 1, entre 1 e 4 (KDE); cada worker nasce com `limitar_threads_blas` (1 thread de BLAS, KDE).
- [x] 1.3 ~~Trazer `core/check_thread_capacity.py` (429 em 0,5 s) e apagar `core/dependencies.py` (`check_ml_capacity` e `get_process_pool`)~~
- [x] 1.4 ~~Trazer `core/erros_http.py`. Funciona com o psycopg sem mudança: `psycopg.Error` tem `.sqlstate`. Remover `ConflitoVersao` e `ArquivoGrande`. Routers passam a usar `com_erros_http(...)`~~ Também saiu `SemPermissao`. O 422 vale para unidade inválida em `consulta_indicadores.py`; dado ausente no OLS vira 404.
- [x] 1.5 ~~`core/database.py`: `hide_parameters=True`, `pool_timeout=5`, `pool_recycle=1800`, rollback no `get_db`, `statement_timeout=18000` (abaixo dos 20 s do nginx)~~
- [x] 1.6 ~~`core/repository.py`: `infer_schema_length=None` e overload `lazy` do template (mantém o nome `FetchFromDB`)~~
- [x] 1.7 ~~`core/config.py`: `EXPOR_DOCS`, `MAX_WORKERS_ML`, tipagem. `main.py`: `/docs` e `/openapi.json` só com `EXPOR_DOCS` (sem permissão)~~ A documentação fica em `/api/docs` (Swagger com assets de versão fixa, `location` e CSP próprios no nginx); ReDoc desligado.
- [x] 1.8 ~~Trazer `core/cache_async_lru.py` e aplicar às consultas do dashboard (dado estático por ano) e ao OLS (cache pelo payload)~~ (06/12: com `obter(chave, carregar)` para chaves explícitas; instâncias em `api/cache_respostas.py`; depois de ETL, reiniciar o backend)
- [x] 1.9 ~~Criar `workers/regressao_workers.py` (mover `services/ml_workers.py`) e `workers/pca_workers.py` (recebe numpy, não `pl.DataFrame`)~~ Só a parte do OLS (`workers/regressao_workers.py`, com tipagem).
- [x] 1.9b ~~`workers/pca_workers.py` recebendo numpy e `modelagem_service.py` usando `executar_no_pool` (junto com a 3.1)~~ (06/12: ajuste, projeção e diagnóstico em `workers/pca_workers.py`; `services/pca_service.py` substitui o `modelagem_service.py`, que era código morto)
- [x] 1.10 ~~Alembic: `alembic init`, baseline a partir do banco de dev, conciliar o índice divergente, tirar o `create_all` do ETL~~ (06/12: `0001_baseline` idêntica ao `pg_dump` do banco de dev, testada num banco descartável; `0002` concilia os índices; `alembic check` limpo)
- [x] 1.11 ~~Suíte base~~ **(parcial, KDE)**: 31 testes sem banco em `backend/tests/` (`conftest.py` com variáveis fictícias e a fixture `fatores_2010`; rotas com repositório falso via `dependency_overrides`; OLS ponta a ponta no pool; Shapiro-Francia e OLS contra o notebook legado; dimensionamento do pool; BLAS com 1 thread; Swagger fixo)
- [x] 1.11b ~~Trazer do template o que falta~~ (06/12: `auxiliares.py` sem JWT, banco bloqueado em todos os testes, pool quebrado e recriado, 429 do semáforo, config e AsyncLRU; 64 testes) (o templates-stack só existe no GNOME): `auxiliares.py` (`BancoBloqueado`, `SessaoFalsa`, `executar_inline`), `test_process_pool.py` (pool quebrado e recriado), `test_check_thread_capacity.py` (429), `test_config.py` e os testes de AsyncLRU (com a 1.8)
- [x] 1.12 ~~Mover `tests/api_test.py` e `tests/fetch_data_test.py` para `scripts/`~~ **(KDE, `09df5ac`; no merge, `pca_extractor_test.py` também virou `backend/scripts/pca_extractor_manual.py`)**
- [x] 1.13 ~~ruff e mypy limpos em `core/` e `workers/`~~ Em `core/`, `api/`, `workers/` e `main.py`: ruff e mypy strict limpos (verificado em 23/11).
- [ ] 1.13b Anotar `machine_learning/` e `utils/` para o mypy strict passar no projeto todo

### Fase 2: Corrigir o dashboard e o OLS (2 dias)
- [x] 2.1 ~~Bug do `normalizacao == 'nenhuma'` + teste~~ **(KDE; teste com repositório falso em `test_api_dashboard.py`)**
- [x] 2.2 ~~Schema `AgregarIndicador` por granularidade + teste~~ **(KDE: `uf`/`cod_ibge` opcionais; testado nas 3 unidades)**
- [x] 2.3 ~~`/estatisticas-indicador`: `ano`, `Literal`, 422~~ **(KDE + `EntradaInvalida`/`com_erros_http` do GNOME)**
- [x] 2.4 ~~`/comparar-indicadores`: expor `pop_minima` e `normalizacao`; validar o indicador contra `dim_indicadores`~~ (06/12; indicador desconhecido → 422)
- [x] 2.5 ~~Remover `resultado_ml.py`, o `Literal[dict.keys()]` e o parâmetro `df`~~ **(KDE)**
- [x] 2.6 ~~OLS: `response_model` Pydantic, lista branca de `features_x`, rota com `check_thread_capacity` + `executar_no_pool`~~ **(merge: `RespostaOLS`/`OLSPayloadRequest` do KDE + despacho do GNOME; 404 sem dados, 422 com fator desconhecido)**
- [x] 2.6b ~~λ = 0 descartado (`if self.lambda_bc` em `regression_models.py` → `is not None`) e transformação inversa da Box-Cox para devolver ŷ na escala original (requisito do scatter ŷ × y)~~ (06/12, branch `feat/ols-completo`: também IC 95%, AME com método delta, replicação da Tabela 10, métricas na escala da taxa e ressalvas; Tabelas 8, 9 e 10 reproduzidas nos testes)
- [x] 2.7 ~~Corrigir o Shapiro-Francia + testes contra valores de referência~~ **(KDE, `7b018d6`: reproduz o statstests 1.0.9 do notebook legado em W' ± 5e-5 e p rel. 1e-3)**
- [x] 2.8 ~~Testes de `LinearRegressionEngine` com dados sintéticos~~ **(KDE, com dados reais: os 282 municípios de 2010 reproduzem os coeficientes do notebook legado em 1e-4, R² = 0,2118 e λ da Box-Cox = 0,2138)**
- [ ] 2.9 Novo endpoint "perfil de uma unidade" (item 4 de `services/readme.md`)
- [x] 2.10 ~~`/health` checa o banco (para o healthcheck do compose)~~ (06/12: `SELECT 1` com 3 s de limite; 503 sem banco)

### Fase 3: Pipeline de dados (PCA + Censo 2022) (1–2 semanas, depende das fontes)
- [x] 3.1 ~~Ligar o PCA: CLI `python -m novos_fatores_violencia.etl.gerar_fatores --ano N` → worker → upsert em `consolidado_modelagem` e `dim_fatores_pca` (loadings e variância explicada; a tabela pode precisar de colunas novas, via migração). Usar `on=` no pivot~~ (06/12: `gerar_fatores --ano N [--projetar-com] [--padrao] [--substituir]` grava o ajuste numa transação, nas tabelas da 3.8; leitura em `GET /pca/ajustes`, `/pca/ajustes/{cod}`, `/pca/ajustes/{cod}/diagnostico` e `/meta/anos`. **Achado:** o sinal de cada fator agora é fixado por uma variável âncora, porque o scikit-learn 1.9 inverte o fator Emprego em relação à 1.5 do TCC)
- [x] 3.2 ~~Teste de reprodutibilidade: o PCA de 2010 recalculado ≈ `dados_legado/fatores_pca.parquet` (com tolerância e sinal)~~ (06/12, `tests/test_pca.py`: escores com |Δ| < 2e-4 e correlação > 1 − 1e-9; Tabelas 4 (VIF bruto, sem intercepto), 5, 6 e 7 reproduzidas)
- [ ] 3.3 **Spike de fontes 2022**: tabela "indicador × fonte 2022" para os 40 indicadores (Censo 2022/SIDRA, DATASUS-SIM para homicídios, IPEA). Marcar os que não existem por município em 2022 (IDHM, Gini, Theil, quintis de renda podem não sair) e decidir substitutos. Documento em `refactor/`
- [ ] 3.4 Cliente SIDRA/IBGE (no padrão do `IpeaAPI`: httpx async + Polars em `to_thread`); trocar `http://` por `https://` no IPEA e reutilizar um único `AsyncClient`
- [x] 3.5 ~~ETL genérico por ano (sem 2010 fixo no código), com carga via `COPY` do psycopg (`cursor.copy`) em vez de `to_dicts()`~~ (06/12: `etl/catalogo.py`, `etl/fontes.py` com `censo_2010` e `taxas_mvi`, `etl/copia.py` e a CLI `etl.carregar`; upsert que só regrava o que mudou; `etl/carga_fatores_legado.py`; `backend/scripts/reproduzir_2010.sh` reconstrói o banco do zero com schema e conteúdo idênticos aos do banco de dev)
- [x] 3.6 ~~(Opcional) Migração para corrigir `analalfabetismo` e `energia_electrica`~~ (06/12: migração 0003, que também renomeia a `taxa_violencia` da fato para `taxa_homicidios_datasus` e torna o `id_ipea` anulável)
- [ ] 3.7 Carregar 2022, gerar os fatores de 2022 e validar contagens e nulos
- [x] 3.8 ~~Versionar a PCA: ajustes (`pca_ajuste`, com origem legado, recalculado ou projetado), variância por fator, coeficientes, médias e desvios por indicador, e escores por ajuste em `consolidado_modelagem`~~ (06/12: migração 0004; `get_fatores` e o OLS filtram pelo ajuste, padrão do ano se omitido)
- [x] 3.9 ~~Série de MVI 2008–2022 no banco (`taxa_mvi`): Y de 2022 e base da validação temporal~~ (06/12: 83.100 valores; 2010 idêntico ao Y do TCC)
- [x] 3.10 **Fator Emprego sem o efeito de tamanho** (06/12, branch `feat/emprego-taxa-pea`: `taxa_pea` derivada no ETL e no catálogo; migração `0005` com `pca_ajuste.especificacao`; `ESPECIFICACOES` em `temas_pca.py`; `gerar_fatores --especificacao taxa_pea` → `pca_2010_taxa_pea`. Resultado: variância do Emprego 50,2% → 84,4%; r com População 0,695 → 0,038; r com Pobreza −0,405 → −0,762, VIF de Pobreza 4,58 → 5,07. O TCC continua padrão; decidir a padrão depois da comparação por CV da 4.8) (achado de 06/12, ESTADO §4.2 e M11). `pop_econ_ativa` é uma contagem (38.823 a 5.998.740) e quase não se correlaciona com `taxa_desocup_18_mais` (r = −0,004); o fator Emprego do TCC mistura, com pesos iguais, tamanho da força de trabalho e desocupação, e por isso carrega o tamanho do município (r = 0,695 com o fator População). Plano:
  - novo indicador derivado `taxa_pea` = `pop_econ_ativa / pop_total_residente × 100` (% da população na força de trabalho), calculado no ETL a partir dos dados versionados, com definição e fonte "derivado" no catálogo. O denominador ideal seria a população em idade ativa (18+, a mesma base de `taxa_desocup_18_mais`), que não está no banco; fica como alternativa se a fonte existir (spike da 3.3). O percentil sugerido em `novos.md` entra só como análise de sensibilidade: é função monótona da contagem e continua acompanhando o tamanho;
  - **preservar `pop_econ_ativa` e o ajuste do TCC** (`legado_2010` e `pca_2010` continuam como estão, para reprodutibilidade): a variante é um ajuste novo, por exemplo `pca_2010_taxa_pea`, com as demais 17 variáveis iguais. Exige registrar no `pca_ajuste` qual especificação de temas foi usada (migração `0005`, coluna `especificacao`; hoje `TEMAS_PCA` é constante) e fazer o `PCAService` ler as variáveis do ajuste, não da constante;
  - a variância explicada do Emprego e a correlação com o fator População devem ser reportadas lado a lado nas duas especificações; esperado, mas **não verificado**, que a correlação caia;
  - decisão do autor: qual especificação é a padrão do ano (a do TCC segue padrão até lá). Nas comparações da Etapa 4, as duas entram nas mesmas partições de validação cruzada;
  - testes: o indicador derivado contra a divisão feita à mão; a PCA da variante com o mesmo `tests/test_pca.py` (variância, sinal pela âncora `taxa_pea`, projeção que reproduz o ajuste); o TCC continua reproduzido pela especificação original.
  - 2022: o spike da 3.3 deve dizer se PEA e população em idade ativa existem por município no Censo 2022; sem eles, o fator Emprego não é comparável entre os anos.

### Fase 4: Modelos avançados (1–1,5 semana)
- [x] 4.1 ~~Dockerfile: estágio que instala o Julia e pré-compila MixedModels, DataFrames e Arrow num `JULIA_DEPOT_PATH` dentro da imagem (sysimage com PackageCompiler é opcional). Tirar o `Pkg.add` do import~~ (08/12: Julia 1.12.6 com sha256 fixo, projeto `backend/julia` (MixedModels 5.14.0, StatsModels, PythonCall 0.9.35; sem DataFrames e Arrow: os dados vão como NamedTuple) pré-compilado com `JULIA_CPU_TARGET` multi-alvo em `/opt/julia_depot`; base trocada para `python:3.12-slim-trixie` (OpenSSL 3.5, exigido pelo juliacall com o Julia 1.12); sem sysimage)
- [x] 4.2 ~~Pool Julia dedicado em `core/process_pool.py` (`max_workers=1`, initializer que carrega o Julia uma vez, semáforo próprio com 1 vaga). Documentar como **exceção** ao invariante "nunca criar pool novo"~~ (08/12: `iniciar_pool_julia`/`executar_no_pool_julia`, aquecido na subida com `AQUECER_JULIA`; `check_julia_capacity`; `Indisponivel` → 503)
- [x] 4.3 ~~Corrigir o motor: fórmula via `Meta.parse`, sem globais, `VarCorr` estruturado (dict) em vez de `str`, R² de Nakagawa correto~~ (08/12: reescrito; fórmula por `term()`, Σ como matriz, ICC nulo e final, Nakagawa de Johnson, BLUPs com IC, AME, Tabela 10, diagnósticos de nível 1 e 2, Moran, CV)
- [x] 4.4 ~~`workers/multinivel_workers.py`, service e `POST /ml/regressao-multinivel` (schema + cache)~~ (08/12)
- [x] 4.5 ~~Random Forest: worker com sklearn (`n_jobs=1` dentro do pool), importância por impureza e por permutação, métricas de validação cruzada, endpoint~~ (06/12, branch `feat/random-forest`: `POST /api/ml/random-forest` com partição 94/6 do TCC, dentro e fora da amostra, impureza e permutação fora da amostra, PDP e validação temporal; reproduz o pickle: teste 0,430, Tabela 11, Figura 20). (SHAP seria dependência nova: perguntar antes)
- [ ] 4.6 Endpoints de comparação 2010 × 2022 (coeficientes lado a lado, deltas por indicador)
- [x] 4.7 ~~Testes (motor Julia marcado como `slow`, para pular fora do container)~~ (08/12: marcador `julia`, pulado sem o Julia; o resto do motor testado com o MixedLM do statsmodels contra o notebook, células 16 e 17, e o PDF)
- [x] 4.8 **Validação comum** (06/12, branch `feat/ols-completo`; achados em ESTADO §4.6: São Paulo derruba os modelos transformados fora da amostra; RF do TCC 0,734 → 0,221) (`machine_learning/validacao.py`): `RepeatedKFold` 5×3 com seed fixa sobre a amostra ordenada por `cod_ibge`; PCA (scaler, âncoras), λ da Box-Cox e modelo ajustados só no treino de cada fold, a partir das variáveis brutas; as duas especificações da PCA (3.10) nas mesmas partições. `POST /ml/comparacao-modelos` (R², RMSE e MAE fora da amostra por modelo: a "Tabela 9 honesta")
- [x] 4.9 **Otimização do Random Forest por CLI** (06/12, branch `feat/random-forest`: `etl.otimizar_random_forest`, tabela `rf_otimizacao` (migração `0006`), `GET /api/ml/random-forest/otimizacoes`; `rf_2010_n200` gravada como padrão: CV aninhada R² 0,217 ± 0,045, igual ao RF do TCC fora da amostra) (decisão de 06/12: ≈ 19 min por busca com uma thread não cabem numa requisição de 18 s). Busca aleatória com CV aninhada (interna 5×3 para escolher, externa para estimar o desempenho do procedimento), configurações sorteadas com seed e repartidas entre os workers do pool; resultado gravado em tabela nova (espaço de busca, seed, esquema de CV, melhores hiperparâmetros, R² interno e externo). O `POST /ml/random-forest` aceita hiperparâmetros `tcc` (os do `modelo_rf_683.pkl`, reproduzidos com |Δ| < 10⁻¹³ no sklearn 1.9), `otimizado` e `manual`
- [x] 4.10 **Seleção de variáveis para a regressão** (06/12, branch `feat/selecao-variaveis`: `machine_learning/selecao_variaveis.py` e `POST /api/ml/selecao-variaveis`; nas 18 variáveis de 2010, k = 5 e VIF ≤ 10, o exaustivo dá R² fora da amostra 0,270 no critério, e a estimativa aninhada do forward, 0,187 ± 0,178) (pedido de 06/12): busca exaustiva de todas as combinações de k variáveis com VIF máximo ≤ limite (padrão 10) e stepwise (forward, backward, both) com a mesma restrição. Candidatas: qualquer indicador do ano (padrão: as 18 da PCA), exceto homicídios e MVI; exaustiva limitada a ~25 mil combinações. Ranking padrão por RMSE fora da amostra (partições da 4.8). `POST /ml/selecao-variaveis` com o OLS completo da melhor combinação. Ressalva no payload: inferência pós-seleção (p-valores e IC otimistas)
- [x] 4.11 **I de Moran nos resíduos** (07/12, branch `feat/autocorrelacao-espacial`: centroides da API de malhas do IBGE versionados em `dados_legado/centroides_municipios_ibge.parquet` e gravados em `dim_municipios` (migração `0007`, `etl.carga_centroides`); `machine_learning/autocorrelacao_espacial.py` com pesos kNN esparsos (k = 5, `k_vizinhos` no payload), teste de Cliff e Ord nos resíduos de OLS e permutação (999, semente 42) na taxa e nos resíduos fora da amostra do RF; testado contra a fórmula densa, a variância clássica e Monte Carlo. Resultado em ESTADO §4.10). Multinível em 08/12 (resíduos condicionais e marginais, permutação; ESTADO §4.4)
- [x] 4.8b ~~(proposta de 08/12) Multinível na validação comum (`POST /ml/comparacao-modelos`, modelo `rlmm_bc`), com a PCA reajustada em cada fold, como os outros modelos~~ (08–09/12, branch `feat/painel-v2`: modelos `rlmm_bc` e `rlmm_bc_intercepto`, despachados ao pool Julia em paralelo aos demais; sem o Julia, a comparação sai sem eles e com aviso. 0,339 ± 0,256 e 0,442 ± 0,055; ESTADO §4.4)
- [x] 4.8c (pedido de 08/12) Multinível de 3 níveis (`grupo = regiao_uf`: interceptos aleatórios por região e por UF) e várias inclinações aleatórias no painel (09/12; sem ganho preditivo em 2010, e duas inclinações dão ajuste singular; ESTADO §4.4)
- [ ] 4.13 (proposta de 08/12, decisão do autor) Especificação do multinível: a inclinação aleatória de Emprego piora a previsão (0,394 ± 0,152 contra 0,465 ± 0,058 só com intercepto; na comparação comum, 0,339 ± 0,256 contra 0,442 ± 0,055); teste da razão de verossimilhança na fronteira e escolha da especificação padrão
- [ ] 4.12 (proposta de 07/12, decisão do autor) CV por blocos espaciais (folds por UF) como sensibilidade da validação comum (4.8): com resíduos autocorrelacionados, folds aleatórios tendem a superestimar o desempenho fora da amostra

### Fase 5: Frontend (2–3 semanas)
- [x] 5.1 (08/12) Trazer do template: configs (`package.json`, `vite.config.js`, `tsconfig.json`, `eslint.config.js`), `Dockerfile` e `nginx-spa.conf`, `src/core/api/client.ts` (sem o redirect de 401), `src/core/hooks/*`, `src/shared/*` (charts/temaEcharts, cards, estados, abas, layouts, avisos). **Não trazer** `core/auth/*`, `Hub` com permissões, worker ELK e `elkjs` (trazidos com adaptações: `Header` sem usuário, cliente sem cookie nem 401, retry de 429, grade sólida e paleta validada no tema do ECharts, registro modular do ECharts e abas carregadas sob demanda)
- [x] 5.2 (08/12) `config.ts` com os prefixos alinhados ao nginx e ao `main.py` (ver 6.1): `API_BASE_URL = '/api'`, `base: '/app/'`
- [x] 5.3 (08/12) Schemas TS espelhando os modelos Pydantic (`modules/painel/schemas/`)
- [x] 5.4 (08/12) Aba "Descritivas": seletores de indicador, ano e unidade (`useParametrosUrl`), boxplots, tabela, KPIs, histograma da amostra e série 2008–2022 da taxa
- [x] 5.5 (08/12) Aba "Comparação": scatter de 2 indicadores com normalização, população mínima, r de Pearson e ρ de Spearman
- [x] 5.6 (08/12) Aba "Mapa": malha municipal do IBGE simplificada (TopoJSON de ~2–5 MB, servida como estático com cache imutável) + `echarts.registerMap`. Feito com `frontend/scripts/gerar_malha.mjs` (`npm run malha`): mapshaper, Visvalingam ponderado com 1% dos vértices e `keep-shapes`, quantização 1e5, saída determinística de 1,94 MB (643 kB com gzip; o GeoJSON equivalente teria 1,5 MB com gzip) em `src/modules/painel/dados/municipios_2024.topo.json`, publicada pelo Vite em `/app/assets/` com hash. A aba mostra qualquer indicador por município (classes por quantis, zeros numa classe própria quando passam de 5%), recorte da amostra e as camadas de resíduos do RLMM-BC e da RLM-BC
  - **Feito (08/12):** `GET /api/dashboard/mapa-indicador?indicador=&ano=` (código IBGE, valor e população do mesmo ano; 5.540 municípios com a taxa em 2010, 291 kB sem compressão, 0,12 s); a malha tem 17,9 milhões de vértices em 6.610 partes, e as 3 feições a mais são as Áreas Operacionais Lagoa dos Patos e Lagoa Mirim (saem) e Boa Esperança do Norte (MT, 5101837, posterior à lista de 5.570; fica, sem dado);
  - **Ferramenta escolhida e aprovada (08/12):** mapshaper 0.8.21 como dependência de desenvolvimento do frontend (simplificação topológica: as fronteiras compartilhadas são simplificadas juntas, sem frestas entre vizinhos; lê o `.shp` e grava TopoJSON quantizado) e `topojson-client` no navegador (~7 kB, converte para o GeoJSON do `registerMap`). Descartado: shapely + pyogrio (o `simplify` comum abre frestas entre vizinhos; o `coverage_simplify` resolve, mas grava GeoJSON, com fronteiras duplicadas, e exigiria um terceiro pacote para TopoJSON, além de GDAL e GEOS embutidos). Instaladas com a aprovação do autor (mapshaper 0.8.21, `topojson-client` 3.1.0);
  - **Insumo (07/12):** malha municipal 2024 do IBGE (`BR_Municipios_2024`, SIRGAS 2000, 5.573 feições, 277 MB) copiada para `dados_geo/BR_Municipios_2024/` (ignorada pelo git: passa do limite de 100 MB por arquivo do GitHub; origem em `~/Documents/BR_Municipios_2024`, sha256 do `.shp` `679c5818…`). Campos: `CD_MUN` (7 dígitos, chave do `cod_ibge`), `NM_MUN`, `SIGLA_UF`, `NM_REGIA`, `AREA_KM2`, além de região imediata e intermediária e arranjo populacional (`CD_RGI`, `CD_RGINT`, `CD_CONCU`);
  - ~~**Script** `backend/scripts/gerar_malha_municipal_manual.py`~~ (virou `frontend/scripts/gerar_malha.mjs`, com o mapshaper): lê o `.shp`, descarta feições que não são município (as 5.573 têm de bater com os 5.570 de `dim_municipios`; conferir as 3 a mais, possivelmente corpos d'água), simplifica a geometria preservando a topologia (alvo de 2–5 MB) e grava o TopoJSON/GeoJSON estático do frontend, versionado. **Exige dependência nova** (shapely/pyogrio, ou mapshaper via npm): perguntar antes, conforme o CLAUDE.md;
  - a malha de 2024 não é a de 2010: códigos criados depois (e os "ignorados" `xx999x9` da base de 2010) ficam sem polígono, e a aba deve avisar. Os centroides do I de Moran (API de malhas do IBGE) continuam sendo os oficiais; recalcular a partir do shape só se a malha de 2010 for adotada;
  - extensão possível, mapa dos resíduos e do I de Moran local (LISA) sobre a mesma malha, ligada à 4.12.
- [x] 5.7 (08/12) Aba "PCA": loadings e variância explicada por fator, VIF antes e depois, correlações (o ajuste legado avisa que não tem cargas)
- [x] 5.8 (08/12) Aba "Modelos": formulário do OLS, coeficientes, diagnósticos, Q-Q e resíduos × ajustados; multinível (ICC, Nakagawa, BLUPs com IC, y × ŷ condicional, marginal e fora da amostra); RF (importância por permutação, PDP, validação temporal, partição do TCC); comparação na CV
- [x] 5.8b (08/12) Telas da seleção de variáveis (`POST /ml/selecao-variaveis`: candidatas, método, critério, VIF, avaliação aninhada, ranking, caminho e OLS da melhor) e das otimizações do RF (`GET /ml/random-forest/otimizacoes`, folds externos e melhores configurações, na vista do RF)
- [ ] 5.9 Aba "2010 × 2022"
- [x] 5.10 (08/12) `npm run lint && npm run typecheck && npm run build` limpos
- [x] 5.11 (pedidos de 08/12; 09/12, branch `feat/painel-v2`) Painel v2: tema claro e escuro (tokens CSS e temas registrados do ECharts), barra lateral recolhível e conteúdo em largura total, painéis com tabela, ampliação em modal e ajuda, opções avançadas e detalhes (ressalvas, hiperparâmetros, caminho, folds) em modais, ajuda (?) com o que cada teste verifica, H₀ e como ler, cores e formas por região nos gráficos de pontos e nos BLUPs, mapa com a cor pelo sentido do indicador (vermelho desfavorável, azul favorável, violeta sem direção), multinível com 3 níveis e várias inclinações, comparação com o multinível

### Fase 6: Infra, integração e deploy (3–4 dias)
- [x] 6.1 ~~`nginx.conf` do template: `snippets/cabecalhos_seguranca.conf` e `snippets/proxy_backend.conf`, gzip, `client_max_body_size 1m`, timeouts em ordem (18 s banco < 20 s proxy < 25 s cliente), CSP correto por location, `/app/` + `/app/assets/` com cache imutável. Manter o `limit_req` do projeto, com uma zona mais estrita para `/ml/`. Decidir entre `/api-dados` e `/api` (os 4 lugares precisam bater)~~ Rate limit: 10 r/s (burst 20) na API e 1 r/s (burst 3) em `/ml/`, com resposta 429.
- [x] 6.1b (08/12: ativas, com `location = /` → 302 para `/app/`, Location relativo) Ativar as locations `/app/` e `/app/assets/` (já escritas, comentadas) quando o frontend existir. ~~Decidir entre `/api-dados` e `/api`~~ **Decidido: `/api`** (KDE, `7557ee2`; aplicado no merge a `main.py`, `nginx.conf`, snippets e healthcheck do compose; e, em 08/12, ao `config.ts` do frontend)
- [x] 6.2 ~~Compose: `${APP_BIND_IP:-127.0.0.1}`, serviço do frontend, healthcheck do backend, porta do banco só num `docker-compose.override.yml` de dev~~ Feitos o `APP_BIND_IP`, a montagem dos snippets e o healthcheck do backend.
- [ ] 6.2b ~~Serviço do frontend no compose~~ (08/12: imagem de 31,6 MB, nginx sem root na porta 8080); porta do banco só num `docker-compose.override.yml` (hoje ela é usada pelo ETL rodado no host)
- [x] 6.3 ~~Dockerfile do backend no padrão do template: `COPY src/`, `--proxy-headers --forwarded-allow-ips`, versão do uv fixa, estágio do Julia. Avaliar `read_only: true` + `tmpfs` (era o Sprint 5 original)~~ Feitos o `COPY src/`, o uv 0.11.26 fixo e o `--proxy-headers --forwarded-allow-ips`.
- [ ] 6.3b ~~Estágio do Julia (junto com a 4.1)~~ (08/12) e avaliação de `read_only: true` + `tmpfs` (o depot do Julia em `/opt` já é só leitura; o de `/tmp` só recebe algo se um cache for inválido na CPU)
- [ ] 6.4 `.env.example` (com base em `templates-stack/backend/env.example`, sem as variáveis de JWT)
- [ ] 6.5 CI no GitHub Actions: ruff, mypy, pytest, lint/typecheck/build do frontend
- [ ] 6.6 Teste de integração ponta a ponta (`docker compose up` + smoke test dos endpoints)
- [ ] 6.7 Deploy (servidor + TLS na borda) e rotina de backup do banco fora do git

### Fase 7: Documentação final (1 dia)
- [ ] README (arquitetura real, como rodar, metodologia), `frontend/readme.md` e readme de testes (`templates-stack/documentacao/modelo_readme_testes.md`)

**Próximos passos sugeridos (23/11, depois do merge):**
1. 0.8: conferir contra o `ESTUDO_2010.pdf`, que agora está na raiz. Partir da linha de base já verificada (ESTADO §4.6: o 0,617 e o 0,683 vêm de métricas diferentes).
2. 0.3: dump só de schema.
3. 2.6b: λ = 0 e inversa da Box-Cox.
4. 2.4 e 2.10.
5. 1.10: Alembic.
6. 1.11b: testes de pool e semáforo.
7. 3.2: teste de reprodutibilidade do PCA. Ganhou prioridade, porque o GNOME refatorou o `pca_extractor.py` e o ESTADO dizia que a versão anterior reproduzia o legado.

---

## 4. O que trazer do templates-stack

| Item do template | Trazer? | Por quê / adaptação |
|---|---|---|
| ~~`core/process_pool.py`~~ ✅ | **Sim** | Resolve fork vs. OpenMP, pool quebrado e referência guardada. Ganha a variante com pool Julia de 1 worker |
| ~~`core/check_thread_capacity.py`~~ ✅ | **Sim** | Substitui `check_ml_capacity` (429 em vez de 503, sem injetar o pool) |
| ~~`core/erros_http.py`~~ ✅ | **Sim** | Exceções de domínio + tradução HTTP; o `.sqlstate` funciona com o psycopg. Tirar `ConflitoVersao` e `ArquivoGrande` |
| ~~`core/repository.py`~~ ✅ | **Sim (portar)** | `infer_schema_length=None` + overload `lazy` |
| ~~`core/database.py`~~ ✅ | **Sim (portar)** | `hide_parameters`, `pool_timeout`, `pool_recycle`, rollback. Manter `connect_args` do psycopg (`connect_timeout`, `options=-c statement_timeout=18000`) em vez do `command_timeout` do asyncpg |
| ~~`core/config.py`~~ ✅ | Parcial | `EXPOR_DOCS` e tipagem. Manter os nomes `POSTGRES_*` (usados pela imagem do postgres) |
| `core/cache_async_lru.py` | **Sim** | Os dados do dashboard são estáticos por ano: cache com proteção contra stampede |
| ~~`core/logger.py`~~ ✅ | Trivial | Só a anotação de tipo de `format` |
| ~~`main.py` (padrões)~~ ✅ (sem `root_path`: o prefixo segue no `APIRouter`) | Parcial | Lifespan com `iniciar_pool`/`encerrar_pool`, docs condicionadas a `EXPOR_DOCS`, `root_path`/`servers` |
| ~~`workers/exemplo_workers.py` (contrato)~~ ✅ (em `workers/__init__.py`) | **Sim** | O docstring vira o padrão de `workers/` |
| `tests/conftest.py`, `auxiliares.py`, `tests/core/*` | **Sim (sem JWT)** | Banco bloqueado, sessão falsa, execução inline, testes de pool, semáforo e cache. O `conftest.py` do KDE já existe: juntar, não substituir (tarefa 1.11b) |
| ~~`pyproject.toml` (tool configs)~~ ✅ | **Sim** | ruff `select`, mypy pydantic + `mypy_path`, pytest, `dependency-groups` |
| ~~`backend/Dockerfile` + `.dockerignore`~~ ✅ (falta o estágio do Julia) | **Sim** | `COPY src/`, lista branca, `--forwarded-allow-ips` |
| ~~`infra/nginx/nginx.conf` + `snippets/`~~ ✅ (frontend comentado até a Fase 5) | **Sim** | Headers por location, CSP certo, gzip, timeouts, cache de assets |
| ~~`infra/docker-compose.yml`~~ ✅ (falta o serviço do frontend) | Parcial | `APP_BIND_IP`, serviço do frontend. Manter o postgres local do projeto |
| ~~`infra/nginx/certs/README.md`~~ ✅ | **Sim** | Fluxo do mkcert, sem certificado versionado |
| ~~`gitignore.modelo`~~ ✅ | **Sim** | Juntar com o atual |
| `frontend/` (configs, core/api, hooks, shared) | **Sim** | Adianta muito a Fase 5 (ECharts, cards, estados, barra de controles) |
| `documentacao/manual_componentes.md`, `modelo_readme_testes.md` | Sim | Base do `frontend/readme.md` e do readme de testes |
| `core/security.py`, `permissoes.json`, `frontend/src/core/auth/*`, `rules/permissoes.md`, `rules/pages_hub.md` | **Não** | Produto público |
| `core/protecao_origem.py` (CSRF) | Não | Sem cookie de sessão, CSRF não tem o que explorar |
| `core/cache_disco.py`, `caminho_seguro.py`, `workers/imagem_workers.py`, `entrypoint.sh`, worker ELK | Não | Sem arquivos gerados, sem upload, sem volume do host gravável |

---

## Verificação
- Agora: revisar este documento. Cada bug citado tem `arquivo:linha` para conferir.
- Por fase: ao fim de cada fase, `uv run ruff check`, `uv run mypy src` e `uv run pytest` limpos. Fase 5: `npm run lint && npm run typecheck && npm run build`. Fase 6: `docker compose config` + `docker compose up --build` + smoke test de `/api/health` e de cada endpoint pelo nginx.
- Itens que dependem de execução e que não verifiquei: se o mypy/ruff apontam mais problemas e se o `pivot(columns=)` já quebra no Polars 1.43 (ou só emite aviso).

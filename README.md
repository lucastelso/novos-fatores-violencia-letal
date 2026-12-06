# [Novos] Fatores Socioeconômicos da Violência Letal Urbana

**Uma abordagem multinível e de aprendizado de máquina em municípios brasileiros: replicação do estudo de 2010 e extensão para o Censo de 2022**

Este repositório reconstrói, como sistema aberto e reprodutível, o trabalho de conclusão de curso da especialização em Data Science & Analytics (USP/ESALQ, 2025), *Fatores socioeconômicos da Violência Letal Urbana: uma análise multinível e de aprendizado de máquina em municípios brasileiros*. O estudo original analisou 282 municípios com pelo menos 100 mil habitantes em 2010, condensou 18 indicadores socioeconômicos em cinco fatores temáticos por Análise de Componentes Principais (PCA) e comparou cinco modelos para a taxa de Mortes Violentas Intencionais (MVI) por 100 mil habitantes. O objetivo deste projeto é duplo: (i) disponibilizar publicamente todas as descritivas, modelos e testes de validação de 2010 num painel interativo; e (ii) permitir que a mesma pesquisa seja refeita com os dados do Censo de 2022, sem reescrever o código.

---

## 1. O que este projeto faz melhor do que o original

O TCC respondeu à sua pergunta de pesquisa, mas foi construído como uma sequência de notebooks e arquivos intermediários. Isso tem custos conhecidos: resultados difíceis de auditar, números publicados que não podem ser reproduzidos a partir do código sem conhecer etapas implícitas, e nenhuma forma de repetir a análise com dados novos sem retrabalho manual. As melhorias abaixo atacam esses três problemas. A coluna *Situação* distingue o que já está implementado e verificado do que está planejado (o plano detalhado fica em [`docs/diagnostico_e_roadmap.md`](docs/diagnostico_e_roadmap.md)).

### 1.1 Rigor metodológico e transparência

| Melhoria | Original (2025) | Este projeto | Situação |
|---|---|---|---|
| **Reprodução verificável dos números** | Os coeficientes publicados não podiam ser obtidos a partir do código sem conhecer etapas não documentadas | Testes automatizados reproduzem o OLS de 2010 (coeficientes com erro < 10⁻⁴, R² = 0,2118), o λ da Box-Cox (0,2138) e o teste de Shapiro-Francia do pacote de referência | Feito |
| **Correção da Tabela 10** | Os coeficientes "normalizados" do RLM-BC e do RLMM-BC eram a inversa da Box-Cox aplicada a cada coeficiente, o que não corresponde ao efeito na escala da taxa | Verificado e documentado; o painel mostra o β na escala transformada com IC 95% e o efeito marginal médio (AME) na escala da taxa, mantendo uma coluna de replicação com os números originais | Diagnóstico feito; apresentação na Etapa 4 |
| **Métricas comparáveis entre modelos** | O R² ≈ 0,617 (multinível) e o R² ≈ 0,683 (*random forest*) vinham de métricas, alvos e partições diferentes | Todos os modelos avaliados nas mesmas partições de validação cruzada repetida e com as mesmas métricas | Planejado (Etapa 4) |
| **Validação sem vazamento de informação** | PCA, padronização, λ da Box-Cox e hiperparâmetros ajustados na amostra inteira antes de qualquer partição | Transformações ajustadas apenas no treino de cada partição; a amostra completa continua sendo usada para a inferência sobre os coeficientes de 2010, como na replicação | Planejado (Etapa 4) |
| **Pressupostos verificados de forma sistemática** | Normalidade, heterocedasticidade e VIF | Acrescenta intervalos de confiança, ICC, autocorrelação espacial dos resíduos (I de Moran) e dependência parcial (PDP) para o *random forest* | Parcial |
| **Ressalvas explícitas** | Interpretações causais implícitas ("a educação exerce efeito redutor") | Toda resposta de modelo acompanha as ressalvas de associação × causalidade e de falácia ecológica | Planejado (Etapa 4) |

### 1.2 Reprodutibilidade e extensão para 2022

| Melhoria | Original (2025) | Este projeto | Situação |
|---|---|---|---|
| **Banco de dados de verdade** | Coleção de arquivos `.parquet` intermediários (brutos, filtrados, fatores) | PostgreSQL 17 com schema versionado por migrações (Alembic) e dump versionado, para que qualquer máquina suba o mesmo banco | Feito |
| **Dados longitudinais** | Uma tabela larga com o ano fixo no nome das colunas | Tabela fato em formato longo (município × indicador × ano): o Censo de 2022 entra como linhas novas, sem mudar o schema | Feito (o ETL genérico por ano vem na Etapa 2) |
| **PCA auditável e versionada** | Escores salvos sem cargas, médias ou desvios | Cada ajuste da PCA guarda cargas, variância explicada e parâmetros da padronização, o que permite projetar 2022 nas cargas de 2010 ou reajustar a PCA | Planejado (Etapas 2 e 3) |
| **Ambiente fixado** | `requirements.txt` com faixas de versão (`>=`, `<`), sem lock | `uv.lock` com todas as versões, imagem Docker com versões fixas e sementes aleatórias fixas | Feito (Julia na Etapa 5) |

### 1.3 Engenharia do sistema

| Melhoria | Original (2025) | Este projeto | Situação |
|---|---|---|---|
| **Manipulação de dados** | pandas | Polars (motor em Rust, multithread, tipagem estrita); o pandas só existe como dependência transitiva do statsmodels | Feito |
| **Modelos lineares** | `statsmodels.formula` sobre DataFrames do pandas | API matricial do statsmodels sobre arrays NumPy | Feito |
| **Modelo multinível** | `MixedLM` do statsmodels, que não convergiu com inclinações aleatórias para todos os fatores | MixedModels.jl (Julia), num processo dedicado, com pacotes pré-compilados na imagem; o MixedLM do statsmodels fica como referência nos testes | Planejado (Etapa 5) |
| **Concorrência** | Execução sequencial em notebook | E/S assíncrona (FastAPI, SQLAlchemy async, psycopg 3); modelos num *pool* de processos que se recupera da queda de um worker; fila limitada com resposta 429; cache das respostas | Feito |
| **Apresentação** | Gráficos estáticos (matplotlib/seaborn) | Painel web público (React + TypeScript + ECharts), com o gráfico observado × previsto e todos os testes de validação ao lado de cada modelo | Planejado (Etapa 6) |
| **Segurança** | Não se aplicava | API somente leitura e sem login; ETL só por linha de comando; Nginx com TLS, cabeçalhos de segurança e limite de requisições; contêineres sem root | Parcial (endurecimento final na Etapa 7) |
| **Testes** | Nenhum | 64 testes automatizados, sem banco, incluindo os valores de referência do estudo | Feito |

---

## 2. Metodologia

### 2.1 Desenho e amostra

Trata-se de um estudo observacional transversal (Kellstedt e Whitten, 2018), com o município como unidade de análise. A base de 2010 contém 5.565 municípios. Como as taxas de violência são padronizadas por 100 mil habitantes e municípios pequenos produzem taxas instáveis, a amostra se restringe aos municípios com pelo menos 100 mil habitantes: 283 em 2010, dos quais um (Moji das Cruzes/SP) não tem taxa de violência na fonte, o que resulta em **n = 282**. As conclusões valem apenas para municípios com essas características.

### 2.2 Variável dependente

Taxa de Mortes Violentas Intencionais por 100 mil habitantes (MVI, soma de Crimes Violentos Letais Intencionais e Mortes por Intervenção de Agente do Estado), calculada pelo IPEA com base no DATASUS. A série disponível vai de 2008 a 2022, o que permite tanto a validação temporal dos modelos de 2010 quanto a análise de 2022. Em 2010: média de 31,60, desvio-padrão de 22,59, mediana de 25,30 e máximo de 113,67, uma distribuição com forte assimetria positiva.

### 2.3 Variáveis explicativas e PCA temática

Dezoito indicadores (IBGE, Atlas do Desenvolvimento Humano e IPEA) apresentavam multicolinearidade grave (VIF entre 8 e 8.324). Seguindo Ribeiro e Cano (2016), aplicou-se uma PCA por tema, com padronização prévia, extraindo o primeiro componente de cada um:

| Fator | Indicadores | Variância explicada |
|---|---|---|
| População | população total e urbana | 99,99% |
| Educação | analfabetismo (15+), ensino fundamental e médio completos (25+) | 84,10% |
| Infraestrutura | energia elétrica, coleta de lixo, água encanada, rede de esgoto, água e esgotamento inadequados | 66,86% |
| Pobreza e desigualdade | Gini, Theil, proporção de pobres, extremamente pobres e vulneráveis, renda do quinto mais pobre | 68,73% |
| Emprego | população economicamente ativa, taxa de desocupação (18+) | 50,21% |

Os sinais de Infraestrutura e Emprego foram invertidos para que valores altos indiquem melhor condição. Como cada fator é extraído dentro do seu tema, a ortogonalidade é apenas parcial: os fatores continuam correlacionados entre si (maior |r| = 0,784), mas todos com VIF abaixo de 5. Dois limites de construto merecem registro: o fator População mede tamanho, e não densidade; e o fator Emprego combina, com pesos iguais, uma contagem (a PEA) e uma taxa praticamente não correlacionada com ela (r = −0,004).

### 2.4 Modelos

1. **RLM**: regressão linear múltipla por mínimos quadrados ordinários.
2. **Log-RLM**: RLM com ln(y + 1).
3. **RLM-BC**: RLM com a transformação de Box-Cox de y + 1 (λ = 0,2138 em 2010).
4. **RLMM-BC**: modelo multinível com Box-Cox, municípios no nível 1 e UFs no nível 2, intercepto e inclinação do fator Emprego aleatórios, estimado por máxima verossimilhança restrita (REML).
5. **RFR**: *random forest regressor*.

Os pressupostos dos modelos paramétricos são verificados por Shapiro-Wilk e Shapiro-Francia (normalidade dos resíduos), Breusch-Pagan (heterocedasticidade) e VIF (multicolinearidade). No modelo multinível, acrescentam-se o ICC e os R² marginal e condicional de Nakagawa e Schielzeth. Por se tratar de unidades territoriais, a autocorrelação espacial dos resíduos (I de Moran) também é testada.

### 2.5 Sobre os números de destaque do estudo original

A reprodução do código legado mostrou que os dois números de destaque do TCC não são comparáveis entre si:

- o **R² ≈ 0,617** do RLMM-BC é o quadrado da correlação entre a taxa observada e a prevista, com previsões condicionais (que incluem os efeitos aleatórios estimados de cada UF) revertidas da Box-Cox e calculadas dentro da amostra. Os R² de Nakagawa do mesmo modelo são 0,213 (marginal) e 0,517 (condicional);
- o **R² ≈ 0,683** do RFR é o desempenho do modelo contra a taxa de **2011**, com 94% dos municípios presentes no treino. O R² nos 6% de teste foi de 0,430.

Além disso, os coeficientes "normalizados" da Tabela 10 do TCC são `inv_boxcox(β, λ) − 1` aplicados a cada coeficiente separadamente. Para o intercepto, isso equivale à taxa prevista com todos os fatores em zero; para as inclinações, não equivale ao efeito na escala da taxa, porque a inversa da Box-Cox não é linear. Os detalhes e as verificações estão em [`docs/ESTADO_ATUAL.md`](docs/ESTADO_ATUAL.md) (§4.6).

### 2.6 Ressalvas de interpretação

- **Associação não é causalidade.** O desenho é observacional e transversal: os coeficientes descrevem associações condicionais, não efeitos causais. Uma afirmação causal exigiria outro desenho (painel com efeitos fixos, variáveis instrumentais, experimentos naturais).
- **Falácia ecológica.** Os dados são municipais e não autorizam inferências sobre indivíduos.
- **Desempenho preditivo.** R² calculado dentro da amostra mede ajuste, não capacidade de previsão. A capacidade preditiva é avaliada fora da amostra (validação cruzada e anos posteriores).
- **Importância de variáveis no *random forest*.** Não tem direção nem interpretação causal e é afetada por preditores correlacionados.

---

## 3. Documentação técnica

### 3.1 Arquitetura

```
Navegador ──HTTPS──▶ Nginx (TLS, cabeçalhos, limite de requisições)
                        │  /api/*      10 req/s
                        │  /api/ml/*    1 req/s
                        ▼
                  FastAPI (uvicorn, usuário sem root)
                   ├─ api/        rotas (somente leitura) e cache das respostas
                   ├─ services/   consultas SQL parametrizadas → Polars
                   ├─ workers/    funções puras despachadas ao pool de processos
                   └─ machine_learning/  motores estatísticos (statsmodels, scikit-learn)
                        │
                        ▼
                  PostgreSQL 17 (schema por migrações Alembic)
                        ▲
                  etl/ (linha de comando): carga dos dados e geração dos fatores
```

Princípios: E/S sempre assíncrona; trabalho de CPU sempre num *pool* de processos (contexto `forkserver`, uma thread de BLAS por worker, recriado se um worker morrer); nenhum endpoint de escrita (a carga de dados só roda por linha de comando); tempos-limite em ordem crescente (banco 18 s < proxy 20 s < cliente 25 s).

### 3.2 Estrutura do repositório

```
novos-fatores-violencia-letal/
├── backend/
│   ├── src/novos_fatores_violencia/
│   │   ├── api/               # rotas FastAPI (/api/dashboard, /api/ml), dependências e cache
│   │   ├── core/              # configuração, banco, pool de processos, erros HTTP, cache, logger
│   │   ├── services/          # consultas ao banco (SQL → Polars) e orquestração dos modelos
│   │   ├── workers/           # funções puras executadas no pool de processos
│   │   ├── machine_learning/  # motores: PCA temática, OLS com diagnósticos, multinível
│   │   ├── utils/             # testes estatísticos (Shapiro-Francia, Breusch-Pagan, VIF...)
│   │   ├── models/            # ORM SQLAlchemy (schema)
│   │   ├── schemas/           # contratos Pydantic da API
│   │   ├── etl/               # cargas por linha de comando
│   │   ├── dados_legado/      # dados de 2010 versionados (parquet)
│   │   └── main.py
│   ├── migrations/            # migrações Alembic
│   ├── tests/                 # pytest, sem banco
│   ├── scripts/               # scripts manuais (precisam de banco ou rede)
│   ├── Dockerfile             # build multi-stage, debian-slim, usuário sem root
│   ├── pyproject.toml, uv.lock, requirements.txt
│   └── alembic.ini
├── frontend/                  # painel React + TypeScript (Etapa 6)
├── infra/
│   ├── nginx/                 # nginx.conf, snippets, certificados locais (não versionados)
│   └── postgres/              # dump versionado e scripts de dump, restauração e schema
├── docs/
│   ├── diagnostico_e_roadmap.md   # o plano (fases e tarefas)
│   └── ESTADO_ATUAL.md            # o retrato verificado do projeto e o changelog
└── docker-compose.yml
```

### 3.3 Como reproduzir

**Pré-requisitos:** Docker com o plugin `compose`, [uv](https://docs.astral.sh/uv/) e Python 3.12.

1. **Variáveis de ambiente.** Crie um `.env` na raiz (não versionado) com `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `DB_HOST` (`localhost` para rodar comandos no host), `DB_PORT` e, opcionalmente, `MAX_WORKERS_ML`, `EXPOR_DOCS` e `APP_BIND_IP`.
2. **Certificado TLS local.** Veja [`infra/nginx/certs/README.md`](infra/nginx/certs/README.md).
3. **Banco de dados.** Restaure o dump versionado e aplique as migrações pendentes:
   ```bash
   ./infra/postgres/restaurar_banco.sh        # sobe o postgres e restaura o dump mais recente
   cd backend && uv sync && uv run alembic upgrade head && cd ..
   ```
   Um banco já existente criado antes das migrações deve ser marcado uma vez com `uv run alembic stamp 0001` antes do `upgrade`.
4. **Aplicação.**
   ```bash
   docker compose up -d --build
   ```
   A API fica em `https://localhost:8444/api` e a documentação interativa em `https://localhost:8444/api/docs` (com `EXPOR_DOCS=true`).

A partir da Etapa 2, o banco poderá ser reconstruído do zero, a partir dos dados versionados, com um único comando, sem depender do dump.

### 3.4 Desenvolvimento

```bash
cd backend
uv sync                                         # ambiente idêntico ao uv.lock
uv run pytest                                   # 64 testes, sem banco
uv run ruff check src tests scripts migrations  # estilo
uv run mypy src/novos_fatores_violencia         # tipagem estrita
```

Mudanças no schema são feitas só por migração (`uv run alembic revision -m "..."`, `upgrade` e `downgrade` escritos à mão, conferidos com `uv run alembic check`). Depois de migrar, `./infra/postgres/gerar_schema.sh` atualiza o schema de referência em `.claude/schemas/schema.sql`; depois de mudar dados, `./infra/postgres/gerar_dump.sh` gera um novo dump (apague o anterior). Depois de uma carga de dados, reinicie o backend para esvaziar o cache.

### 3.5 Endpoints atuais

| Método e rota | Descrição |
|---|---|
| `GET /api/health` | Saúde da API e do banco (503 sem banco) |
| `GET /api/dashboard/lista-indicadores` | Metadados dos indicadores |
| `GET /api/dashboard/agregar-indicador` | Indicadores por município, UF ou região, com população mínima e ano |
| `GET /api/dashboard/comparar-indicadores` | Dois indicadores lado a lado (base do gráfico de dispersão), com normalização opcional |
| `GET /api/dashboard/estatisticas-indicador` | Resumo de cinco números, média e variância por UF ou região (base dos boxplots) |
| `POST /api/ml/regressao-linear` | OLS sobre os fatores da PCA, com transformação de y, covariância robusta e diagnósticos |

### 3.6 Mudanças de stack em relação ao legado

| Legado | Este projeto |
|---|---|
| Python 3.11, NumPy 1.26 | Python 3.12, NumPy 2.5 |
| pandas | Polars |
| arquivos `.parquet` | PostgreSQL 17 + Alembic |
| `statsmodels.formula` (DataFrame do pandas) | `statsmodels.api` (arrays NumPy) |
| `MixedLM` (statsmodels) | MixedModels.jl via juliacall (Etapa 5) |
| `statstests` | Shapiro-Francia reimplementado com SciPy, testado contra o `statstests` |
| matplotlib + seaborn | React + TypeScript + Vite + ECharts (Etapa 6) |

---

## 4. Referências

- Kellstedt, P. M.; Whitten, G. D. 2018. *The fundamentals of political science research*. Cambridge University Press.
- Nakagawa, S.; Schielzeth, H. 2013. A general and simple method for obtaining R² from generalized linear mixed-effects models. *Methods in Ecology and Evolution* 4(2): 133–142.
- Ribeiro, E.; Cano, I. 2016. Vitimização letal e desigualdade no Brasil: evidências em nível municipal. *Civitas* 16(2): 285–305.
- Castellucci, L. V.; Silva, É. M. 2025. *Fatores socioeconômicos da Violência Letal Urbana: uma análise multinível e de aprendizado de máquina em municípios brasileiros*. Trabalho de Conclusão de Curso (Especialização em Data Science & Analytics), USP/ESALQ.

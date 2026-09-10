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

2. 
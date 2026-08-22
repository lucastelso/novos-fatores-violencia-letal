novos-fatores-violencia-letal/
├── .github/workflows/         # CI/CD futuro
├── legado/                    # (Ignorado no .gitignore) Código antigo (Python 3.11, Notebooks)
├── backend/                   # Diretório do projeto Python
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
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    # Banco de Dados (nomes POSTGRES_* compartilhados com a imagem do postgres)
    POSTGRES_USER: str
    POSTGRES_PASSWORD: SecretStr
    POSTGRES_DB: str
    DB_HOST: str
    DB_PORT: int

    # Workers do pool de processos (core/process_pool.py). Ausente: as CPUs disponíveis
    # menos uma, entre 1 e 4 (calcular_workers_ml). Em produção, alinhe à cota de CPU
    # do container (--cpus), que o sched_getaffinity não enxerga.
    MAX_WORKERS_ML: int | None = Field(default=None, ge=1)

    # Documentação OpenAPI (/api/docs e /api/openapi.json). EXPOR_DOCS=false desliga (404).
    EXPOR_DOCS: bool = True

    # Carrega o Julia (pool do multinível) na subida da API, e não na primeira requisição
    # (~15 s). Os testes desligam: só os que usam o Julia pagam a carga.
    AQUECER_JULIA: bool = True

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        env_ignore_empty=True,
    )

    # Propriedade comum (não computed_field): a URL tem a senha e não pode sair
    # em model_dump
    @property
    def async_database_url(self) -> URL:
        return URL.create(
            drivername="postgresql+psycopg",
            username=self.POSTGRES_USER,
            password=self.POSTGRES_PASSWORD.get_secret_value(),
            host=self.DB_HOST,
            port=self.DB_PORT,
            database=self.POSTGRES_DB,
        )


settings = Settings()

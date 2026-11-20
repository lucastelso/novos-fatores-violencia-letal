from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    # Banco de Dados (nomes POSTGRES_* compartilhados com a imagem do postgres)
    POSTGRES_USER: str
    POSTGRES_PASSWORD: SecretStr
    POSTGRES_DB: str
    DB_HOST: str
    DB_PORT: int

    # Workers do pool de processos (core/process_pool.py)
    MAX_WORKERS_ML: int = 2

    # Documentação OpenAPI (/docs, /redoc e /openapi.json). EXPOR_DOCS=false desliga (404).
    EXPOR_DOCS: bool = True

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


settings = Settings() #type: ignore

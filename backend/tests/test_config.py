"""core/config.py: leitura e validação das variáveis de ambiente."""

from typing import Any

import pytest
from pydantic import ValidationError
from pydantic_settings import SettingsConfigDict

from novos_fatores_violencia.core import database
from novos_fatores_violencia.core.config import Settings, settings

SENHA_COM_ESPECIAIS = "p@ss:w/rd#?"


class _SemArquivoEnv(Settings):
    """Mesmas regras, sem o .env do disco (só o ambiente do teste)."""

    model_config = SettingsConfigDict(env_file=None, extra="ignore", env_ignore_empty=True)


def _criar(**valores: Any) -> Settings:
    return _SemArquivoEnv(**valores)


def test_suite_aponta_para_banco_inexistente() -> None:
    # Guarda da suíte: se falhar, os testes poderiam alcançar um banco de verdade
    assert settings.DB_HOST.endswith(".invalid")
    assert database.engine.url.host == settings.DB_HOST


def test_url_do_banco_escapa_a_senha_e_usa_psycopg() -> None:
    url = _criar(POSTGRES_PASSWORD=SENHA_COM_ESPECIAIS).async_database_url

    assert url.drivername == "postgresql+psycopg"
    assert url.password == SENHA_COM_ESPECIAIS
    assert "p%40ss%3Aw%2Frd%23%3F" in url.render_as_string(hide_password=False)


def test_senha_nao_aparece_na_representacao() -> None:
    config = _criar(POSTGRES_PASSWORD=SENHA_COM_ESPECIAIS)

    assert SENHA_COM_ESPECIAIS not in repr(config)
    assert SENHA_COM_ESPECIAIS not in str(config.model_dump())
    assert SENHA_COM_ESPECIAIS not in str(config.async_database_url)


def test_max_workers_ml_precisa_ser_positivo() -> None:
    with pytest.raises(ValidationError):
        _criar(MAX_WORKERS_ML=0)


@pytest.mark.parametrize(
    "variavel", ["POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_DB", "DB_HOST", "DB_PORT"]
)
def test_variavel_obrigatoria_ausente_impede_a_inicializacao(
    variavel: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(variavel)
    with pytest.raises(ValidationError):
        _SemArquivoEnv()

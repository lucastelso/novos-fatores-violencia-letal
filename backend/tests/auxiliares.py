"""
Peças reutilizadas pelos testes: sessão de banco falsa e banco bloqueado.

Vêm do templates-stack (tests/auxiliares.py), sem as partes de JWT: o produto é
público e não tem login.
"""

from dataclasses import dataclass, field
from typing import Any, cast

from sqlalchemy.ext.asyncio import AsyncSession


@dataclass
class ResultadoFalso:
    """Imita o CursorResult do SQLAlchemy no que o código usa."""

    colunas: list[str] = field(default_factory=list)
    linhas: list[tuple[Any, ...]] = field(default_factory=list)
    rowcount: int | None = None

    def __post_init__(self) -> None:
        if self.rowcount is None:
            self.rowcount = len(self.linhas)

    def keys(self) -> list[str]:
        return list(self.colunas)

    def fetchall(self) -> list[tuple[Any, ...]]:
        return list(self.linhas)

    def scalar(self) -> Any:
        return self.linhas[0][0] if self.linhas else None


@dataclass
class ChamadaSQL:
    sql: str
    params: dict[str, Any]


class SessaoFalsa:
    """
    Substitui a AsyncSession: grava cada execute (SQL e parâmetros) e responde pelo
    primeiro trecho de SQL cadastrado que aparecer na consulta. Sem resposta
    cadastrada, devolve um resultado vazio.

    Também é "chamável", para entrar no lugar do AsyncSessionLocal:
    `async with AsyncSessionLocal() as session` recebe a própria SessaoFalsa.
    """

    def __init__(self) -> None:
        self.chamadas: list[ChamadaSQL] = []
        self.commits = 0
        self.rollbacks = 0
        self.fechamentos = 0
        self._respostas: list[tuple[str, ResultadoFalso | BaseException]] = []

    def responder(
        self,
        trecho_sql: str,
        colunas: list[str] | None = None,
        linhas: list[tuple[Any, ...]] | None = None,
        rowcount: int | None = None,
    ) -> None:
        self._respostas.append((trecho_sql, ResultadoFalso(colunas or [], linhas or [], rowcount)))

    def falhar(self, trecho_sql: str, erro: BaseException) -> None:
        self._respostas.append((trecho_sql, erro))

    def sqls(self) -> list[str]:
        return [chamada.sql for chamada in self.chamadas]

    async def execute(self, instrucao: Any, params: dict[str, Any] | None = None) -> ResultadoFalso:
        sql = str(instrucao)
        self.chamadas.append(ChamadaSQL(sql, dict(params or {})))
        for trecho, resposta in self._respostas:
            if trecho in sql:
                if isinstance(resposta, BaseException):
                    raise resposta
                return resposta
        return ResultadoFalso()

    async def commit(self) -> None:
        self.commits += 1

    async def rollback(self) -> None:
        self.rollbacks += 1

    async def close(self) -> None:
        self.fechamentos += 1

    def __call__(self) -> "SessaoFalsa":
        return self

    async def __aenter__(self) -> "SessaoFalsa":
        return self

    async def __aexit__(self, *_: object) -> None:
        return None


def como_sessao(sessao: SessaoFalsa) -> AsyncSession:
    """Para os repositórios, que esperam uma AsyncSession."""
    return cast(AsyncSession, sessao)


class BancoBloqueado:
    """No lugar do AsyncSessionLocal: qualquer tentativa de abrir sessão falha."""

    def __call__(self) -> Any:
        raise RuntimeError("Banco de dados bloqueado nos testes.")

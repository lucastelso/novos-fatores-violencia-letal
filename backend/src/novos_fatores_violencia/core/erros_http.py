"""
Erros de domínio dos serviços e a tradução deles para HTTP.

Os serviços levantam estas exceções (sem conhecer o FastAPI) e o router faz:

    return await com_erros_http(servico.fazer_algo(...))

As mensagens vão para a tela: devem ser seguras e nunca levar conteúdo de registros.
Qualquer outra exceção segue adiante e vira um 500 genérico (sem detalhe do erro).

    EntradaInvalida -> 422      NaoEncontrado -> 404      Indisponivel -> 503
    consulta cancelada por tempo limite (SQLSTATE 57014) -> 504
"""

from collections.abc import Awaitable

from fastapi import HTTPException, status
from sqlalchemy.exc import DBAPIError

from novos_fatores_violencia.core.logger import logger

# SQLSTATE do cancelamento por statement_timeout (query_canceled). O psycopg expõe o
# código em `erro.orig.sqlstate`.
_TEMPO_ESGOTADO = "57014"


class EntradaInvalida(ValueError):
    """Pedido inválido (422). A mensagem é segura para o usuário."""


class NaoEncontrado(LookupError):
    """Sem dados para o pedido (404)."""


class Indisponivel(RuntimeError):
    """Um motor de cálculo não está disponível neste ambiente, ex.: o Julia (503)."""


async def com_erros_http[T](chamada: Awaitable[T]) -> T:
    """Traduz os erros do serviço para o HTTP (tabela no topo do módulo)."""
    try:
        return await chamada
    except EntradaInvalida as erro:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(erro)
        ) from None
    except NaoEncontrado as erro:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(erro)) from None
    except Indisponivel as erro:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(erro)
        ) from None
    except DBAPIError as erro:
        if getattr(erro.orig, "sqlstate", None) == _TEMPO_ESGOTADO:
            logger.warning("Consulta cancelada por tempo limite.")
            raise HTTPException(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                detail="A consulta excedeu o tempo limite. Reduza os filtros.",
            ) from None
        raise

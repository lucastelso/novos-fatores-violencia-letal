"""
Cache em memória para funções async: TTL, limite de entradas, teto de memória e
proteção contra "cache stampede" (várias requisições pedindo o mesmo dado ao mesmo
tempo disparam UMA carga só).

Uso:

    _CACHE = AsyncLRUCache(maxsize=32, ttl=300.0, max_bytes=256 * 1024 * 1024,
                           medir=lambda df: int(df.estimated_size()))

    @_CACHE
    async def carregar(chave: str) -> pl.DataFrame: ...

    _CACHE.remover_se(lambda args: args[0] == "x")   # invalida por argumento

Ou, quando a função depende de um objeto que não deve entrar na chave (o repositório,
preso à sessão da requisição), com a chave explícita:

    df = await _CACHE.obter(("agregar", unidade, ano), lambda: repo.agregar(unidade, ano))

Dados deste projeto só mudam por ETL (CLI): depois de uma carga, reinicie o backend
para esvaziar os caches.
"""

import asyncio
import functools
import time
from collections import OrderedDict
from collections.abc import Callable, Coroutine, Hashable
from dataclasses import dataclass
from typing import Any, cast


@dataclass
class _EntradaCache:
    valor: Any  # resultado pronto ou asyncio.Task da carga em andamento
    expira_em: float
    tamanho_bytes: int = 0


class AsyncLRUCache:
    """
    Cache assíncrono por argumentos, com TTL, limite de entradas e teto opcional
    de memória (medido pela função `medir`).

    Chamadas simultâneas com a mesma chave compartilham uma única tarefa, aguardada
    com asyncio.shield: a desistência de um chamador não cancela a carga dos
    outros. Não há lock: a consulta e a criação da tarefa não têm await no meio,
    então são atômicas no event loop, e uma carga lenta não trava as demais chaves.
    """

    def __init__(
        self,
        maxsize: int = 32,
        ttl: float = 300.0,
        max_bytes: int | None = None,
        medir: Callable[[Any], int] | None = None,
    ):
        self.maxsize = maxsize
        self.ttl = ttl
        self.max_bytes = max_bytes
        self.medir = medir
        self._cache: OrderedDict[Any, _EntradaCache] = OrderedDict()
        self._bytes_em_uso = 0

    @staticmethod
    def _chave(args: tuple[Any, ...], kwargs: dict[str, Any]) -> Any:
        return (args, tuple(sorted(kwargs.items())))

    def _remover(self, chave: Any) -> None:
        entrada = self._cache.pop(chave, None)
        if entrada is not None:
            self._bytes_em_uso -= entrada.tamanho_bytes

    def _remover_vencidas(self, agora: float) -> None:
        vencidas = [
            chave
            for chave, entrada in self._cache.items()
            if entrada.expira_em <= agora
            and not isinstance(entrada.valor, asyncio.Task)
        ]
        for chave in vencidas:
            self._remover(chave)

    def _aplicar_limites(self) -> None:
        # Expulsa as menos usadas (início do OrderedDict) até caber nos limites
        while len(self._cache) > self.maxsize or (
            self.max_bytes is not None and self._bytes_em_uso > self.max_bytes
        ):
            self._remover(next(iter(self._cache)))

    def _ao_concluir(self, chave: Any, tarefa: asyncio.Task[Any]) -> None:
        entrada = self._cache.get(chave)
        if entrada is None or entrada.valor is not tarefa:
            return  # expulsa ou invalidada durante a carga
        if tarefa.cancelled() or tarefa.exception() is not None:
            self._remover(chave)  # falhas não ficam em cache
            return
        resultado = tarefa.result()
        tamanho = self.medir(resultado) if self.medir else 0
        if self.max_bytes is not None and tamanho > self.max_bytes:
            self._remover(chave)  # maior que o teto: é servido, mas não fica em cache
            return
        entrada.valor = resultado
        entrada.tamanho_bytes = tamanho
        self._bytes_em_uso += tamanho
        self._aplicar_limites()

    def remover_se(self, condicao: Callable[[tuple[Any, ...]], bool]) -> None:
        """
        Remove as entradas cujos argumentos posicionais atendem à condição (chaves
        criadas pelo decorador). Para chaves de `obter`, a condição recebe o 1º elemento.
        """
        for chave in [c for c in self._cache if condicao(c[0])]:
            self._remover(chave)

    def limpar(self) -> None:
        """Esvazia o cache (testes; depois de um ETL, prefira reiniciar o backend)."""
        self._cache.clear()
        self._bytes_em_uso = 0

    async def obter[T](self, chave: Hashable, carregar: Callable[[], Coroutine[Any, Any, T]]) -> T:
        """Valor em cache para `chave`; se ausente ou vencido, `carregar()` uma única vez."""
        agora = time.monotonic()
        self._remover_vencidas(agora)

        entrada = self._cache.get(chave)
        if entrada is not None:
            self._cache.move_to_end(chave)
            if not isinstance(entrada.valor, asyncio.Task):
                return cast(T, entrada.valor)
            tarefa = cast(asyncio.Task[T], entrada.valor)
        else:
            tarefa = asyncio.create_task(carregar())
            self._cache[chave] = _EntradaCache(tarefa, agora + self.ttl)
            tarefa.add_done_callback(functools.partial(self._ao_concluir, chave))
            self._aplicar_limites()

        return await asyncio.shield(tarefa)

    def __call__(
        self, fn: Callable[..., Coroutine[Any, Any, Any]]
    ) -> Callable[..., Coroutine[Any, Any, Any]]:
        @functools.wraps(fn)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            return await self.obter(self._chave(args, kwargs), lambda: fn(*args, **kwargs))

        return wrapper

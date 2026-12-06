"""core/cache_async_lru.py: cache assíncrono com proteção contra stampede."""

import asyncio

import pytest

from novos_fatores_violencia.core.cache_async_lru import AsyncLRUCache


@pytest.mark.asyncio
async def test_chamadas_simultaneas_compartilham_uma_carga() -> None:
    chamadas = 0
    cache = AsyncLRUCache(maxsize=4, ttl=60.0)

    @cache
    async def carregar(chave: str) -> str:
        nonlocal chamadas
        chamadas += 1
        await asyncio.sleep(0.05)
        return chave.upper()

    resultados = await asyncio.gather(*(carregar("a") for _ in range(5)))

    assert resultados == ["A"] * 5
    assert chamadas == 1
    assert await carregar("a") == "A"  # servida do cache
    assert chamadas == 1


@pytest.mark.asyncio
async def test_falha_nao_fica_em_cache_e_remover_se_invalida() -> None:
    chamadas = 0
    cache = AsyncLRUCache(maxsize=4, ttl=60.0)

    @cache
    async def carregar(chave: str) -> str:
        nonlocal chamadas
        chamadas += 1
        if chamadas == 1:
            raise RuntimeError("falha")
        return chave

    with pytest.raises(RuntimeError):
        await carregar("a")
    assert await carregar("a") == "a"
    assert chamadas == 2

    cache.remover_se(lambda args: args[0] == "a")
    await carregar("a")
    assert chamadas == 3


@pytest.mark.asyncio
async def test_expulsa_a_menos_usada_ao_passar_do_limite() -> None:
    cache = AsyncLRUCache(maxsize=2, ttl=60.0)
    chamadas: list[str] = []

    @cache
    async def carregar(chave: str) -> str:
        chamadas.append(chave)
        return chave

    for chave in ("a", "b", "c"):  # "a" sai
        await carregar(chave)
    await carregar("a")

    assert chamadas == ["a", "b", "c", "a"]


@pytest.mark.asyncio
async def test_obter_usa_a_chave_explicita_e_ignora_o_objeto_da_carga() -> None:
    # O repositório muda a cada requisição (sessão nova); a chave não pode depender dele
    cache = AsyncLRUCache(maxsize=4, ttl=60.0)
    chamadas: list[int] = []

    class Repo:
        def __init__(self, ident: int) -> None:
            self.ident = ident

        async def consultar(self, ano: int) -> int:
            chamadas.append(self.ident)
            return ano

    for ident in (1, 2, 3):
        repo = Repo(ident)
        assert await cache.obter(("consulta", 2010), lambda r=repo: r.consultar(2010)) == 2010

    assert chamadas == [1]


@pytest.mark.asyncio
async def test_ttl_vencido_recarrega_e_limpar_esvazia() -> None:
    cache = AsyncLRUCache(maxsize=4, ttl=0.0)
    chamadas = 0

    async def carregar() -> int:
        nonlocal chamadas
        chamadas += 1
        return chamadas

    assert await cache.obter("k", carregar) == 1
    assert await cache.obter("k", carregar) == 2  # ttl = 0: venceu

    cache.ttl = 60.0
    await cache.obter("j", carregar)
    cache.limpar()
    assert await cache.obter("j", carregar) == 4

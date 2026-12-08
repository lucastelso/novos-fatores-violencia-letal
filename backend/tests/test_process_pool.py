"""core/process_pool.py: pool de processos único, recriado quando um worker morre."""

import importlib
import os
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool

import pytest

from novos_fatores_violencia.core import process_pool
from novos_fatores_violencia.workers.multinivel_workers import (
    inicializar_worker_julia,
    worker_multinivel,
)
from novos_fatores_violencia.workers.regressao_workers import worker_ols_treinamento


@pytest.fixture
def pool_de_processos() -> Iterator[ProcessPoolExecutor]:
    """O pool único real, encerrado ao fim do teste."""
    pool = process_pool.iniciar_pool()
    try:
        yield pool
    finally:
        process_pool.encerrar_pool()


def test_modulos_pre_carregados_existem_e_contem_os_workers() -> None:
    # O forkserver ignora em silêncio um módulo de preload que não importa: um nome
    # errado só faria cada worker novo voltar a pagar o import no primeiro uso
    for modulo in process_pool.MODULOS_DOS_WORKERS:
        importlib.import_module(modulo)
    despachadas = {worker_ols_treinamento, worker_multinivel, inicializar_worker_julia}
    assert {f.__module__ for f in despachadas} <= set(process_pool.MODULOS_DOS_WORKERS)


def test_pool_nao_iniciado_falha_com_mensagem_clara(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(process_pool, "_pool", None)
    with pytest.raises(RuntimeError, match="não iniciado"):
        process_pool.obter_pool()


@pytest.mark.asyncio
async def test_executa_a_funcao_em_outro_processo(
    pool_de_processos: ProcessPoolExecutor,
) -> None:
    pid_do_worker = await process_pool.executar_no_pool(os.getpid)
    assert pid_do_worker != os.getpid()


@pytest.mark.asyncio
async def test_worker_morto_relanca_o_erro_e_recria_o_pool(
    pool_de_processos: ProcessPoolExecutor,
) -> None:
    original = process_pool.obter_pool()

    # O worker sai sem aviso, como num OOM ou num segfault de biblioteca nativa
    with pytest.raises(BrokenProcessPool):
        await process_pool.executar_no_pool(os._exit, 1)

    novo = process_pool.obter_pool()
    assert novo is not original
    assert await process_pool.executar_no_pool(abs, -3) == 3


def test_nao_troca_um_pool_que_outro_chamador_ja_trocou(
    pool_de_processos: ProcessPoolExecutor,
) -> None:
    atual = process_pool.obter_pool()
    antigo = ProcessPoolExecutor(max_workers=1)
    try:
        process_pool.reiniciar_pool_quebrado(antigo)
        assert process_pool.obter_pool() is atual
    finally:
        antigo.shutdown()


def test_encerrar_pool_e_idempotente() -> None:
    process_pool.iniciar_pool()
    process_pool.encerrar_pool()

    with pytest.raises(RuntimeError):
        process_pool.obter_pool()
    process_pool.encerrar_pool()


def test_importar_o_worker_julia_nao_carrega_o_julia() -> None:
    # O forkserver pré-importa multinivel_workers: se o import carregasse o Julia, todo
    # worker (do pool comum inclusive) nasceria com ele. O Julia só entra pelo initializer
    import subprocess
    import sys

    codigo = (
        "import sys; import novos_fatores_violencia.workers.multinivel_workers; "
        "print('juliacall' in sys.modules)"
    )
    saida = subprocess.run(
        [sys.executable, "-c", codigo], capture_output=True, text=True, check=True
    ).stdout.strip()

    assert saida == "False"

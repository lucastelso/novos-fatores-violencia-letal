"""
Otimização de hiperparâmetros do Random Forest (roadmap 4.9): execução (só pela CLI
`etl.otimizar_random_forest`) e leitura das otimizações gravadas (API).

A execução reparte o trabalho em tarefas (contexto da CV aninhada × lote de
configurações) despachadas ao pool, e reúne o resultado com as mesmas funções do
procedimento sequencial (`machine_learning/otimizacao_rf.py`), que é a referência dos
testes.
"""

import asyncio
import time
from collections.abc import Callable
from typing import Any, Final

import numpy as np
import numpy.typing as npt
import sklearn
from sqlalchemy import text

from novos_fatores_violencia.core.erros_http import NaoEncontrado
from novos_fatores_violencia.core.process_pool import executar_no_pool
from novos_fatores_violencia.core.repository import FetchFromDB
from novos_fatores_violencia.machine_learning.otimizacao_rf import (
    Contexto,
    descrever_espaco,
    indice_escolhido,
    resumir_otimizacao,
    sortear_configuracoes,
)
from novos_fatores_violencia.machine_learning.temas_pca import INDICADOR_Y, obter_especificacao
from novos_fatores_violencia.services.pca_service import AmostraPCA, PCAService
from novos_fatores_violencia.workers.random_forest_workers import (
    worker_avaliar_configuracoes,
    worker_avaliar_escolha,
    worker_contextos_otimizacao,
)

# Configurações por tarefa: pequeno o bastante para repartir bem entre os workers
TAMANHO_LOTE: Final = 5

COLUNAS_LISTAGEM: Final = """
    cod_otimizacao, ano_dados, especificacao, pop_minima, n_amostra, n_iter, semente,
    melhores_hiperparametros, r2_cv_completo, rmse_cv_completo, r2_externo_media,
    r2_externo_dp, rmse_externo_media, versao_sklearn, duracao_s, eh_padrao, criado_em
"""


class OtimizacaoRFService(FetchFromDB):
    async def listar(self) -> list[dict[str, Any]]:
        """Otimizações gravadas, sem o detalhe (`resultado`)."""
        linhas = await self.session.execute(
            text(f"SELECT {COLUNAS_LISTAGEM} FROM rf_otimizacao ORDER BY ano_dados, cod_otimizacao")
        )
        return [dict(linha) for linha in linhas.mappings().all()]

    async def obter(self, cod_otimizacao: str) -> dict[str, Any]:
        """Uma otimização com o detalhe; NaoEncontrado se não existir."""
        linha = (
            await self.session.execute(
                text(
                    f"SELECT {COLUNAS_LISTAGEM}, espaco_busca, resultado FROM rf_otimizacao "
                    "WHERE cod_otimizacao = :cod"
                ),
                {"cod": cod_otimizacao},
            )
        ).mappings().first()
        if linha is None:
            raise NaoEncontrado(f"Otimização {cod_otimizacao} não existe.")
        return dict(linha)

    async def padrao_do_ano(self, ano: int) -> dict[str, Any]:
        """A otimização padrão do ano; NaoEncontrado se não houver."""
        cod = (
            await self.session.execute(
                text(
                    "SELECT cod_otimizacao FROM rf_otimizacao "
                    "WHERE ano_dados = :ano AND eh_padrao"
                ),
                {"ano": ano},
            )
        ).scalar_one_or_none()
        if cod is None:
            raise NaoEncontrado(
                f"Nenhuma otimização padrão do Random Forest para {ano}; rode a CLI "
                "etl.otimizar_random_forest ou informe cod_otimizacao."
            )
        return await self.obter(str(cod))

    async def amostra(self, ano: int, pop_minima: int, especificacao: str) -> AmostraPCA:
        """Amostra do ano com as variáveis brutas da especificação."""
        return await PCAService(self.session).matriz_do_ano(ano, pop_minima, especificacao)

    async def otimizar(
        self,
        ano: int,
        especificacao: str,
        pop_minima: int,
        n_iter: int,
        semente: int,
        ao_progredir: Callable[[int, int], None] | None = None,
    ) -> dict[str, Any]:
        """
        CV aninhada no pool. Devolve o resultado de `resumir_otimizacao` mais os metadados
        da execução (amostra, espaço, semente, versão, duração). Não grava.
        """
        inicio = time.perf_counter()
        espec = obter_especificacao(especificacao)
        colunas = espec.variaveis()
        amostra = await self.amostra(ano, pop_minima, especificacao)
        if amostra.dados.height < 50:
            raise NaoEncontrado(f"Amostra de {amostra.dados.height} municípios em {ano}.")

        def _matrizes() -> tuple[npt.NDArray[np.float64], npt.NDArray[np.float64]]:
            return (
                amostra.dados.select(colunas).to_numpy().astype(np.float64),
                amostra.dados.get_column(INDICADOR_Y).to_numpy().astype(np.float64),
            )

        X, y = await asyncio.to_thread(_matrizes)
        # Encerra a transação de leitura: o cálculo leva minutos e não precisa do banco
        await self.session.rollback()
        contextos: list[Contexto] = await executar_no_pool(
            worker_contextos_otimizacao,
            X,
            y,
            colunas,
            espec.temas_como_listas(),
            dict(espec.ancoras),
            semente,
        )
        configuracoes = sortear_configuracoes(n_iter, semente)
        lotes = [
            (inicio_lote, configuracoes[inicio_lote : inicio_lote + TAMANHO_LOTE])
            for inicio_lote in range(0, n_iter, TAMANHO_LOTE)
        ]

        async def _tarefa(
            contexto: Contexto, inicio_lote: int, lote: list[dict[str, Any]]
        ) -> tuple[str, int, dict[str, npt.NDArray[np.float64]]]:
            matrizes = await executar_no_pool(
                worker_avaliar_configuracoes,
                contexto.F_treino,
                contexto.y_treino,
                lote,
                contexto.folds_internos,
                semente,
            )
            return contexto.nome, inicio_lote, matrizes

        tarefas = [_tarefa(c, i, lote) for c in contextos for i, lote in lotes]
        avaliacoes = {
            c.nome: {
                "rmse": np.empty((n_iter, len(c.folds_internos))),
                "r_quadrado": np.empty((n_iter, len(c.folds_internos))),
            }
            for c in contextos
        }
        for concluidas, futuro in enumerate(asyncio.as_completed(tarefas), start=1):
            nome, inicio_lote, matrizes = await futuro
            for chave, matriz in matrizes.items():
                avaliacoes[nome][chave][inicio_lote : inicio_lote + matriz.shape[0]] = matriz
            if ao_progredir is not None:
                ao_progredir(concluidas, len(tarefas))

        externos_ctx = contextos[1:]
        escolhas = {c.nome: indice_escolhido(avaliacoes[c.nome]["rmse"]) for c in externos_ctx}
        metricas_externas = await asyncio.gather(
            *(
                executar_no_pool(
                    worker_avaliar_escolha, c, configuracoes[escolhas[c.nome]], semente
                )
                for c in externos_ctx
            )
        )
        resultado = resumir_otimizacao(
            configuracoes,
            avaliacoes,
            {c.nome: m for c, m in zip(externos_ctx, metricas_externas, strict=True)},
            escolhas,
        )
        return {
            **resultado,
            "ano": ano,
            "especificacao": especificacao,
            "pop_minima": pop_minima,
            "n_amostra": int(y.size),
            "n_iter": n_iter,
            "semente": semente,
            "espaco_busca": descrever_espaco(),
            "versao_sklearn": sklearn.__version__,
            "duracao_s": time.perf_counter() - inicio,
        }

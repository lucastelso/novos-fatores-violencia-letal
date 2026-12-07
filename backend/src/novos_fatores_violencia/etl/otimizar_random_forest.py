"""
Otimiza os hiperparâmetros do Random Forest com validação cruzada aninhada e grava o
resultado em `rf_otimizacao` (roadmap 4.9).

    uv run python -m novos_fatores_violencia.etl.otimizar_random_forest --ano 2010 --padrao

Opções: `--especificacao` (da PCA, padrão `tcc`), `--pop-minima`, `--n-iter` (padrão 200
configurações), `--semente` (42), `--cod` (padrão `rf_<ano>[_<especificacao>]_n<n_iter>`),
`--padrao` (vira a otimização usada pela API quando o pedido não dá `cod_otimizacao`) e
`--substituir` (refaz uma otimização de mesmo nome).

Custo: 6 contextos (completo + 5 externos) × n_iter configurações × 15 folds internos.
Com 200 configurações são 18 mil ajustes, cerca de 8 minutos com 4 workers (medido com
4 configurações: 40 s num processo). O trabalho é repartido entre os workers do pool
(`MAX_WORKERS_ML`). Pressupõe o ano carregado (`etl.carregar`). Depois, reinicie o
backend (cache).
"""

import argparse
import asyncio
import json
import re
from collections.abc import Sequence
from typing import Any

from sqlalchemy import text

from novos_fatores_violencia.core.database import AsyncSessionLocal, engine
from novos_fatores_violencia.core.erros_http import NaoEncontrado
from novos_fatores_violencia.core.logger import logger
from novos_fatores_violencia.core.process_pool import encerrar_pool, iniciar_pool
from novos_fatores_violencia.etl.carregar import ErroDeCarga, iniciar_carga
from novos_fatores_violencia.machine_learning.temas_pca import (
    ESPECIFICACAO_TCC,
    ESPECIFICACOES,
    POP_MINIMA_PADRAO,
)
from novos_fatores_violencia.services.otimizacao_rf_service import OtimizacaoRFService

PADRAO_COD = re.compile(r"[a-z0-9_]{1,50}")
N_ITER_PADRAO = 200
SEMENTE_PADRAO = 42

SQL_INSERIR = """
    INSERT INTO rf_otimizacao
        (cod_otimizacao, ano_dados, especificacao, pop_minima, n_amostra, n_iter, semente,
         espaco_busca, melhores_hiperparametros, r2_cv_completo, rmse_cv_completo,
         r2_externo_media, r2_externo_dp, rmse_externo_media, resultado, versao_sklearn,
         duracao_s, eh_padrao)
    VALUES
        (:cod, :ano, :especificacao, :pop_minima, :n_amostra, :n_iter, :semente,
         CAST(:espaco AS jsonb), CAST(:melhores AS jsonb), :r2_cv, :rmse_cv,
         :r2_ext, :r2_ext_dp, :rmse_ext, CAST(:resultado AS jsonb), :versao,
         :duracao, :padrao)
"""


def cod_padrao(ano: int, especificacao: str, n_iter: int) -> str:
    """`rf_<ano>_n<n_iter>`; fora da especificação do TCC, `rf_<ano>_<espec>_n<n_iter>`."""
    meio = "" if especificacao == ESPECIFICACAO_TCC else f"_{especificacao}"
    return f"rf_{ano}{meio}_n{n_iter}"


def parametros_insercao(cod: str, resultado: dict[str, Any], padrao: bool) -> dict[str, Any]:
    """Linha de `rf_otimizacao` a partir do resultado do serviço."""
    detalhe = {k: resultado[k] for k in ("cv_completo", "externo", "ranking")}
    return {
        "cod": cod,
        "ano": resultado["ano"],
        "especificacao": resultado["especificacao"],
        "pop_minima": resultado["pop_minima"],
        "n_amostra": resultado["n_amostra"],
        "n_iter": resultado["n_iter"],
        "semente": resultado["semente"],
        "espaco": json.dumps(resultado["espaco_busca"]),
        "melhores": json.dumps(resultado["melhores_hiperparametros"]),
        "r2_cv": resultado["cv_completo"]["r_quadrado"],
        "rmse_cv": resultado["cv_completo"]["rmse"],
        "r2_ext": resultado["externo"]["r_quadrado_media"],
        "r2_ext_dp": resultado["externo"]["r_quadrado_dp"],
        "rmse_ext": resultado["externo"]["rmse_media"],
        "resultado": json.dumps(detalhe),
        "versao": resultado["versao_sklearn"],
        "duracao": resultado["duracao_s"],
        "padrao": padrao,
    }


async def otimizar(args: argparse.Namespace) -> None:
    especificacao = args.especificacao or ESPECIFICACAO_TCC
    cod = args.cod or cod_padrao(args.ano, especificacao, args.n_iter)

    async with AsyncSessionLocal() as sessao:
        existe = (
            await sessao.execute(
                text("SELECT 1 FROM rf_otimizacao WHERE cod_otimizacao = :cod"), {"cod": cod}
            )
        ).scalar_one_or_none()
        if existe and not args.substituir:
            raise ErroDeCarga(f"A otimização {cod} já existe. Use --substituir para refazê-la.")

        def _progresso(feitas: int, total: int) -> None:
            if feitas == total or feitas % max(1, total // 20) == 0:
                logger.info("Otimização %s: %d de %d tarefas.", cod, feitas, total)

        logger.info(
            "Otimização %s: %d configurações, especificação %s, semente %d.",
            cod,
            args.n_iter,
            especificacao,
            args.semente,
        )
        resultado = await OtimizacaoRFService(sessao).otimizar(
            args.ano, especificacao, args.pop_minima, args.n_iter, args.semente, _progresso
        )

        await iniciar_carga(sessao)
        await sessao.execute(
            text("DELETE FROM rf_otimizacao WHERE cod_otimizacao = :cod"), {"cod": cod}
        )
        if args.padrao:
            await sessao.execute(
                text(
                    "UPDATE rf_otimizacao SET eh_padrao = false "
                    "WHERE ano_dados = :ano AND eh_padrao"
                ),
                {"ano": args.ano},
            )
        await sessao.execute(text(SQL_INSERIR), parametros_insercao(cod, resultado, args.padrao))
        await sessao.commit()

    externo = resultado["externo"]
    logger.info(
        "Otimização %s gravada%s em %.0f s. Escolhidos: %s",
        cod,
        " (padrão do ano)" if args.padrao else "",
        resultado["duracao_s"],
        resultado["melhores_hiperparametros"],
    )
    logger.info(
        "  CV do contexto completo (otimista): R² %.3f, RMSE %.2f",
        resultado["cv_completo"]["r_quadrado"],
        resultado["cv_completo"]["rmse"],
    )
    logger.info(
        "  Folds externos (estimativa do procedimento): R² %.3f ± %.3f, RMSE %.2f ± %.2f",
        externo["r_quadrado_media"],
        externo["r_quadrado_dp"],
        externo["rmse_media"],
        externo["rmse_dp"],
    )


async def main(argv: Sequence[str] | None = None) -> None:
    args = _argumentos(argv)
    iniciar_pool()
    try:
        await otimizar(args)
    finally:
        encerrar_pool()
        await engine.dispose()


def _cod(valor: str) -> str:
    if not PADRAO_COD.fullmatch(valor):
        raise argparse.ArgumentTypeError("use só minúsculas, dígitos e _ (até 50)")
    return valor


def _positivo(valor: str) -> int:
    numero = int(valor)
    if numero < 1:
        raise argparse.ArgumentTypeError("precisa ser ≥ 1")
    return numero


def _argumentos(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="python -m novos_fatores_violencia.etl.otimizar_random_forest",
        description="Otimiza o Random Forest com CV aninhada e grava o resultado.",
    )
    parser.add_argument("--ano", type=int, required=True, help="ano dos dados")
    parser.add_argument(
        "--especificacao",
        choices=sorted(ESPECIFICACOES),
        help=f"especificação da PCA (padrão: {ESPECIFICACAO_TCC})",
    )
    parser.add_argument(
        "--pop-minima",
        type=int,
        default=POP_MINIMA_PADRAO,
        help=f"população mínima da amostra (padrão: {POP_MINIMA_PADRAO})",
    )
    parser.add_argument(
        "--n-iter",
        type=_positivo,
        default=N_ITER_PADRAO,
        help=f"configurações sorteadas (padrão: {N_ITER_PADRAO})",
    )
    parser.add_argument(
        "--semente", type=int, default=SEMENTE_PADRAO, help="semente do sorteio e das partições"
    )
    parser.add_argument("--cod", type=_cod, help="nome da otimização")
    parser.add_argument("--padrao", action="store_true", help="vira a otimização padrão do ano")
    parser.add_argument(
        "--substituir", action="store_true", help="refaz uma otimização de mesmo nome"
    )
    return parser.parse_args(argv)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (ErroDeCarga, NaoEncontrado) as erro:
        raise SystemExit(f"Otimização interrompida: {erro}") from None

"""
Worker da regressão multinível (MixedModels.jl via juliacall). Segue o contrato de
workers/__init__.py, com a exceção do Julia (CLAUDE.md): roda só no pool Julia de um
worker (core/process_pool.py), cujo initializer é `inicializar_worker_julia`.

Nada de Julia no import: o forkserver pré-importa este módulo, e o Julia não pode estar
carregado no processo que faz o fork. Cada worker carrega o Julia uma vez
(`modulo_julia`, em cache por processo), num módulo próprio do juliacall, sem variáveis
no `Main`, e paga a compilação do primeiro ajuste no initializer (`_aquecer`).

Ambiente: com PYTHON_JULIACALL_EXE e PYTHON_JULIACALL_PROJECT definidos juntos, o
juliacall usa esse executável e esse projeto e não chama o juliapkg, então nada é
resolvido nem instalado em runtime. Na imagem, os dois vêm do Dockerfile. Fora dela, o
padrão é o `julia` do PATH e o projeto `backend/julia` (Project.toml e Manifest.toml
versionados), instanciado uma vez com
`julia --project=backend/julia -e 'using Pkg; Pkg.instantiate()'`.
"""

import functools
import os
import shutil
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Final

import numpy as np
import numpy.typing as npt

from novos_fatores_violencia.machine_learning.autocorrelacao_espacial import K_VIZINHOS_PADRAO
from novos_fatores_violencia.machine_learning.mixed_models_regression import (
    SEM_SUPERIOR,
    AjusteMisto,
    MultinivelEngine,
    TermoAleatorio,
    codificar_grupos,
    previsor_multinivel,
)
from novos_fatores_violencia.machine_learning.regression_models import (
    TESTS_NORMALIDADE,
    TRANSFORMATIONS,
)
from novos_fatores_violencia.machine_learning.validacao import (
    Especificacao,
    FabricaPrevisor,
    comparar_previsores,
)
from novos_fatores_violencia.workers import limitar_threads_blas

ARQUIVO_JULIA: Final = Path(__file__).resolve().parents[1] / "machine_learning" / "multinivel.jl"
# backend/julia, a partir de backend/src/novos_fatores_violencia/workers
PROJETO_JULIA_PADRAO: Final = Path(__file__).resolve().parents[3] / "julia"


class JuliaIndisponivel(RuntimeError):
    """Julia ou o projeto com o MixedModels ausentes neste ambiente."""


def _configurar_ambiente() -> None:
    """Executável e projeto do Julia (ver o docstring do módulo); uma thread de Julia."""
    os.environ.setdefault("PYTHON_JULIACALL_PROJECT", str(PROJETO_JULIA_PADRAO))
    if "PYTHON_JULIACALL_EXE" not in os.environ:
        executavel = shutil.which("julia")
        if executavel is None:
            raise JuliaIndisponivel("Executável do Julia não encontrado.")
        os.environ["PYTHON_JULIACALL_EXE"] = executavel
    if not (Path(os.environ["PYTHON_JULIACALL_PROJECT"]) / "Manifest.toml").is_file():
        raise JuliaIndisponivel("Projeto Julia sem Manifest.toml.")
    os.environ.setdefault("PYTHON_JULIACALL_THREADS", "1")
    os.environ.setdefault("PYTHON_JULIACALL_STARTUP_FILE", "no")


@functools.cache
def modulo_julia() -> Any:
    """O módulo `Multinivel` (multinivel.jl), carregado uma vez por processo."""
    _configurar_ambiente()
    import juliacall

    escopo = juliacall.newmodule("NovosFatoresViolencia")
    escopo.include(str(ARQUIVO_JULIA))
    multinivel = escopo.Multinivel
    multinivel.configurar()
    return multinivel


def ajustar_julia(
    y: npt.NDArray[np.float64],
    X: npt.NDArray[np.float64],
    grupos: npt.NDArray[np.int64],
    aleatorias: npt.NDArray[np.int64],
    reml: bool,
    superiores: npt.NDArray[np.int64] = SEM_SUPERIOR,
) -> AjusteMisto:
    """`FuncaoAjuste` do motor: chama `Multinivel.ajustar` e copia a saída para numpy."""
    saida = modulo_julia().ajustar(
        np.ascontiguousarray(y, dtype=np.float64),
        np.asfortranarray(X, dtype=np.float64),
        np.ascontiguousarray(grupos, dtype=np.int64),
        np.ascontiguousarray(aleatorias, dtype=np.int64),
        bool(reml),
        np.ascontiguousarray(superiores, dtype=np.int64),
    )
    nomes = [str(nome) for nome in saida.nomes_coeficientes]
    if len(nomes) != X.shape[1] + 1 or nomes[0] != "(Intercept)":
        raise RuntimeError(f"Ordem inesperada dos efeitos fixos: {nomes}")

    def _numpy(valor: Any) -> npt.NDArray[np.float64]:
        return np.array(valor, dtype=np.float64, copy=True)

    # Julia devolve k × G e k × k × G; o motor usa os grupos na primeira dimensão
    termos = {
        str(t.nome): TermoAleatorio(
            cov=_numpy(t.cov),
            niveis=np.array(t.niveis, dtype=np.int64, copy=True),
            blups=_numpy(t.blups).T.copy(),
            var_condicional=np.moveaxis(_numpy(t.var_condicional), 2, 0).copy(),
        )
        for t in saida.termos
    }
    return AjusteMisto(
        beta=_numpy(saida.coeficientes),
        erros_padrao=_numpy(saida.erros_padrao),
        vcov=_numpy(saida.vcov),
        sigma2=float(saida.sigma2),
        termos=termos,
        ajustado=_numpy(saida.ajustado),
        objetivo=float(saida.objetivo),
        singular=bool(saida.singular),
        convergencia=str(saida.convergencia),
        n_avaliacoes=int(saida.n_avaliacoes),
    )


def versoes() -> dict[str, str]:
    """Versões do Julia e do MixedModels.jl (para os metadados da resposta)."""
    return {str(k): str(v) for k, v in modulo_julia().versoes().items()}


def _aquecer() -> None:
    """
    Compila os métodos dos ajustes usados pela API (modelo com inclinação aleatória e
    modelo nulo, REML e ML) com dados sintéticos: sem isso, a primeira requisição pagaria
    vários segundos de compilação.
    """
    rng = np.random.default_rng(0)
    n, n_grupos = 120, 12
    grupos = np.arange(n, dtype=np.int64) % n_grupos + 1
    X = rng.standard_normal((n, 5))
    efeito_grupo = rng.standard_normal(n_grupos)[grupos - 1]
    y = X @ np.linspace(-1, 1, 5) + efeito_grupo + rng.standard_normal(n)
    superiores = (grupos - 1) % 4 + 1  # 4 grupos superiores, cada um com 3 grupos
    for reml in (True, False):
        ajustar_julia(y, X, grupos, np.array([4], dtype=np.int64), reml)
        ajustar_julia(y, X, grupos, np.empty(0, dtype=np.int64), reml)
        ajustar_julia(y, np.empty((n, 0)), grupos, np.empty(0, dtype=np.int64), reml)
    # 3 níveis (modelo final e nulo, REML)
    ajustar_julia(y, X, grupos, np.array([4], dtype=np.int64), True, superiores)
    ajustar_julia(y, np.empty((n, 0)), grupos, np.empty(0, dtype=np.int64), True, superiores)


def inicializar_worker_julia() -> None:
    """Initializer do pool Julia: 1 thread de BLAS, Julia carregado e métodos compilados."""
    limitar_threads_blas()
    modulo_julia()
    _aquecer()


def worker_aquecer_julia() -> dict[str, str]:
    """Tarefa vazia despachada na subida da API, para o initializer rodar antes do 1º uso."""
    return versoes()


def worker_multinivel(
    X: npt.NDArray[np.float64],
    y: npt.NDArray[np.float64],
    feature_names: list[str],
    rotulos_grupo: list[str],
    aleatorias: Sequence[str],
    labels: list[str],
    codigos: list[int],
    transformation: TRANSFORMATIONS,
    reml: bool,
    test_norm: TESTS_NORMALIDADE,
    coordenadas: tuple[npt.NDArray[np.float64], npt.NDArray[np.float64]] | None = None,
    k_vizinhos: int = K_VIZINHOS_PADRAO,
    rotulos_superior: list[str] | None = None,
) -> dict[str, Any]:
    """
    Função PURA (do ponto de vista do chamador). Ajusta o modelo final, o nulo e a
    validação cruzada pelo MixedModels.jl e devolve o payload da API. Com
    `rotulos_superior` (a região de cada município), o modelo tem 3 níveis.
    """
    engine = MultinivelEngine(ajustar_julia).fit(
        X=X,
        y=y,
        feature_names=feature_names,
        rotulos_grupo=rotulos_grupo,
        aleatorias=aleatorias,
        labels=labels,
        codigos=codigos,
        transformation=transformation,
        reml=reml,
        test_norm=test_norm,
        coordenadas=coordenadas,
        k_vizinhos=k_vizinhos,
        rotulos_superior=rotulos_superior,
    )
    resultado = engine.extract_api_metrics()
    resultado["metadados"]["versoes"] = versoes()
    return resultado


# Modelos multinível da validação comum: o do TCC (inclinação do Emprego por UF) e só com o
# intercepto aleatório (roadmap 4.13). Box-Cox e REML nos dois.
INCLINACOES_COMPARACAO: Final[dict[str, tuple[str, ...]]] = {
    "rlmm_bc": ("emprego",),
    "rlmm_bc_intercepto": (),
}

RESSALVA_MULTINIVEL_COMPARACAO: Final = (
    "No multinível, a previsão fora da amostra usa o efeito da UF estimado no treino (o "
    "município cuja UF não está no treino recebe só os efeitos fixos): os demais modelos "
    "não recebem a UF, então a vantagem dele é da informação regional, não dos fatores."
)


def worker_comparar_multinivel(
    X_bruto: npt.NDArray[np.float64],
    y: npt.NDArray[np.float64],
    colunas: list[str],
    especificacoes: dict[str, dict[str, Any]],
    modelos: list[str],
    ufs: list[str],
    codigos: list[int],
    rotulos: list[str],
) -> dict[str, Any]:
    """
    Função PURA (pool Julia). Os modelos multinível na validação comum, com a PCA
    reajustada no treino de cada fold, como os outros (validacao.comparar_previsores).
    Mesmo formato de worker_comparar_modelos.
    """
    grupos, _ = codificar_grupos(ufs)

    def _fabrica(modelo: str) -> FabricaPrevisor:
        def _para(especificacao: Especificacao) -> Any:
            temas = list(especificacao.temas)
            indices = [temas.index(t) for t in INCLINACOES_COMPARACAO[modelo] if t in temas]
            return previsor_multinivel(ajustar_julia, grupos, indices)

        return _para

    resultado = comparar_previsores(
        X_bruto,
        y,
        colunas,
        {
            nome: Especificacao(temas=e["temas"], ancoras=e["ancoras"])
            for nome, e in especificacoes.items()
        },
        {modelo: _fabrica(modelo) for modelo in modelos},
    )
    observado = y.tolist()
    for item in resultado["resultados"]:
        previsto = item.pop("previsto_oof")
        item["observado_previsto"] = [
            {"cod_ibge": c, "unidade": u, "observado": o, "previsto": p}
            for c, u, o, p in zip(codigos, rotulos, observado, previsto, strict=True)
        ]
    resultado["ressalvas"] = [RESSALVA_MULTINIVEL_COMPARACAO]
    return resultado

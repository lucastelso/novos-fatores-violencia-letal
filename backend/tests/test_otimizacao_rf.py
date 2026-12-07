"""
Otimização do Random Forest com CV aninhada (roadmap 4.9), sem banco: espaço de busca,
procedimento sequencial (a referência), o serviço que reparte o trabalho no pool (tem de
dar o mesmo resultado) e a CLI.
"""

import json

import numpy as np
import pytest
from scipy.stats import randint

from novos_fatores_violencia.core.process_pool import encerrar_pool, iniciar_pool
from novos_fatores_violencia.etl.otimizar_random_forest import (
    _argumentos,
    cod_padrao,
    parametros_insercao,
)
from novos_fatores_violencia.machine_learning import otimizacao_rf
from novos_fatores_violencia.machine_learning.otimizacao_rf import (
    descrever_espaco,
    indice_escolhido,
    otimizar_sequencial,
    sortear_configuracoes,
)
from novos_fatores_violencia.machine_learning.random_forest import HIPERPARAMETROS_TCC
from novos_fatores_violencia.machine_learning.temas_pca import ESPECIFICACOES
from novos_fatores_violencia.machine_learning.validacao import Especificacao
from novos_fatores_violencia.services.otimizacao_rf_service import OtimizacaoRFService
from novos_fatores_violencia.services.pca_service import AmostraPCA


def test_espaco_de_busca_contem_o_modelo_do_tcc() -> None:
    espaco = descrever_espaco()
    json.dumps(espaco)  # gravável em JSONB
    for nome, valor in HIPERPARAMETROS_TCC.items():
        faixa = espaco[nome]
        if "valores" in faixa:
            assert valor in faixa["valores"]
        else:
            assert faixa["min"] <= valor <= faixa["max"]


def test_sorteio_e_reprodutivel_e_em_tipos_nativos() -> None:
    a = sortear_configuracoes(5, 42)

    assert a == sortear_configuracoes(5, 42)
    assert a != sortear_configuracoes(5, 7)
    json.dumps(a)
    assert all(isinstance(c["n_estimators"], int) for c in a)


@pytest.fixture
def espaco_rapido(monkeypatch: pytest.MonkeyPatch) -> None:
    # Árvores poucas e rasas: o procedimento é o mesmo, só mais barato
    monkeypatch.setitem(otimizacao_rf.ESPACO_BUSCA, "n_estimators", randint(5, 9))
    monkeypatch.setitem(otimizacao_rf.ESPACO_BUSCA, "max_depth", randint(2, 5))


def dados_sinteticos() -> tuple[np.ndarray, np.ndarray, list[str], Especificacao]:
    rng = np.random.default_rng(5)
    X = rng.normal(size=(80, 3))
    y = np.maximum(0, 20 + 8 * X[:, 0] - 4 * X[:, 2] + rng.normal(scale=3, size=80))
    especificacao = Especificacao({"a": ["x0", "x1"], "b": ["x2"]}, {"a": "x0", "b": "x2"})
    return X, y, ["x0", "x1", "x2"], especificacao


def test_cv_aninhada_escolhe_pelo_menor_rmse_e_estima_fora(espaco_rapido: None) -> None:
    X, y, colunas, especificacao = dados_sinteticos()

    resultado = otimizar_sequencial(X, y, colunas, especificacao, n_iter=3, semente=1)

    melhor = resultado["ranking"][0]
    assert resultado["melhores_hiperparametros"] == melhor["hiperparametros"]
    assert resultado["cv_completo"]["rmse"] == pytest.approx(melhor["rmse_media"])
    assert [r["rmse_media"] for r in resultado["ranking"]] == sorted(
        r["rmse_media"] for r in resultado["ranking"]
    )
    externo = resultado["externo"]
    assert len(externo["por_fold"]) == 5
    assert externo["r_quadrado_media"] == pytest.approx(
        np.mean([f["r_quadrado"] for f in externo["por_fold"]])
    )
    # Reprodutível com a mesma semente
    assert otimizar_sequencial(X, y, colunas, especificacao, n_iter=3, semente=1) == resultado


def test_indice_escolhido_desempata_pela_primeira() -> None:
    assert indice_escolhido(np.array([[2.0, 2.0], [1.0, 3.0], [3.0, 1.0]])) == 0


def test_cli_nomeia_e_monta_a_linha_gravavel(espaco_rapido: None) -> None:
    assert cod_padrao(2010, "tcc", 200) == "rf_2010_n200"
    assert cod_padrao(2010, "taxa_pea", 50) == "rf_2010_taxa_pea_n50"
    assert _argumentos(["--ano", "2010"]).n_iter == 200
    with pytest.raises(SystemExit):
        _argumentos(["--ano", "2010", "--n-iter", "0"])

    X, y, colunas, especificacao = dados_sinteticos()
    resultado = otimizar_sequencial(X, y, colunas, especificacao, n_iter=2, semente=1)
    linha = parametros_insercao(
        "rf_teste",
        {
            **resultado, "ano": 2010, "especificacao": "tcc", "pop_minima": 100_000,
            "n_amostra": 80, "n_iter": 2, "semente": 1, "espaco_busca": descrever_espaco(),
            "versao_sklearn": "1.9.0", "duracao_s": 1.0,
        },
        padrao=True,
    )
    assert json.loads(linha["melhores"]) == resultado["melhores_hiperparametros"]
    assert set(json.loads(linha["resultado"])) == {"cv_completo", "externo", "ranking"}


class SessaoMinima:
    async def rollback(self) -> None:
        return None


class OtimizacaoComAmostra(OtimizacaoRFService):
    def __init__(self, amostra: AmostraPCA) -> None:
        super().__init__(SessaoMinima())  # type: ignore[arg-type]
        self._amostra = amostra

    async def amostra(self, ano: int, pop_minima: int, especificacao: str) -> AmostraPCA:
        return self._amostra


@pytest.mark.asyncio
async def test_otimizacao_no_pool_e_igual_a_sequencial(
    amostra_bruta_2010: AmostraPCA, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Configurações baratas: o sorteio roda no processo principal e as configurações
    # sorteadas vão para os workers
    monkeypatch.setitem(otimizacao_rf.ESPACO_BUSCA, "n_estimators", randint(5, 9))
    monkeypatch.setitem(otimizacao_rf.ESPACO_BUSCA, "max_depth", randint(2, 5))
    espec = ESPECIFICACOES["tcc"]
    amostra = AmostraPCA(amostra_bruta_2010.dados.head(120), 120, 0, 0)
    progresso: list[tuple[int, int]] = []

    iniciar_pool()
    try:
        paralelo = await OtimizacaoComAmostra(amostra).otimizar(
            2010, "tcc", 100_000, n_iter=7, semente=3,
            ao_progredir=lambda feitas, total: progresso.append((feitas, total)),
        )
    finally:
        encerrar_pool()

    sequencial = otimizar_sequencial(
        amostra.dados.select(espec.variaveis()).to_numpy(),
        amostra.dados["taxa_mvi"].to_numpy(),
        espec.variaveis(),
        Especificacao(espec.temas, espec.ancoras),
        n_iter=7,
        semente=3,
    )
    for chave in ("melhores_hiperparametros", "cv_completo", "externo", "ranking"):
        assert paralelo[chave] == sequencial[chave]
    # 6 contextos × 2 lotes (7 configurações em lotes de 5)
    assert progresso[-1] == (12, 12)
    assert paralelo["n_amostra"] == 120

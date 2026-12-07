"""
Random Forest do TCC (roadmap 4.5), sem banco.

Referências do `modelo_rf_683.pkl` (scikit-learn 1.5.2), lidas com o venv legado em
06/12/2026: índices do teste da partição 94/6, R² de treino (0,723) e de teste (0,430),
importâncias por impureza (Tabela 11 do ESTUDO_2010.pdf, ±0,05 ponto percentual) e a
série da Figura 20 (ESTADO §4.5).
"""

from typing import Any

import numpy as np
import polars as pl
import pytest

from novos_fatores_violencia.etl.fontes import DADOS_LEGADO
from novos_fatores_violencia.machine_learning.random_forest import (
    HIPERPARAMETROS_TCC,
    avaliar_random_forest,
    particao_tcc,
)

# Ordem das colunas do TCC (X_train do pickle)
FATORES = [
    "fator_populacao",
    "fator_educacao",
    "fator_infraestrutura",
    "fator_pobreza_desigualdade",
    "fator_emprego",
]
# Índices do conjunto de teste no pickle (linhas ordenadas por código IBGE)
TESTE_TCC = [9, 42, 45, 77, 92, 93, 124, 179, 213, 223, 226, 233, 250, 251, 261, 264, 268]
# Importâncias por impureza do pickle, na ordem de FATORES (Tabela 11: 16,02; 19,56;
# 21,98; 22,92; 19,52 %)
TABELA_11 = [0.16061, 0.19593, 0.21981, 0.22885, 0.19480]
# R² do modelo da partição 94/6 contra a taxa de cada ano (Figura 20; ESTADO §4.5)
FIGURA_20 = {2010: 0.706, 2011: 0.683, 2012: 0.645, 2016: 0.603, 2019: 0.287, 2022: -0.009}


@pytest.fixture(scope="module")
def rf_tcc(fatores_2010: pl.DataFrame) -> dict[str, Any]:
    serie = pl.read_parquet(DADOS_LEGADO / "taxas_mvi_2008_2022.parquet")
    dados = fatores_2010.sort("cod").join(
        serie.select(pl.col("COD").alias("cod"), pl.col("^TAXA_.*$")), on="cod", how="left"
    )
    series = {
        ano: dados[f"TAXA_{ano}"].cast(pl.Float64).to_numpy() for ano in range(2008, 2023)
    }
    return avaliar_random_forest(
        dados.select(FATORES).to_numpy(), dados["taxa_violencia"].to_numpy(), FATORES,
        HIPERPARAMETROS_TCC, series,
    )


def test_particao_e_a_do_tcc() -> None:
    treino, teste = particao_tcc(282)

    assert sorted(teste.tolist()) == TESTE_TCC
    assert treino.size == 265


def test_reproduz_o_modelo_do_tcc(rf_tcc: dict[str, Any]) -> None:
    particao = rf_tcc["particao_tcc"]
    assert particao["r_quadrado_treino"] == pytest.approx(0.7232, abs=1e-4)
    assert particao["teste"]["r_quadrado"] == pytest.approx(0.4296, abs=1e-4)
    importancias = [i["impureza_particao_tcc"] for i in rf_tcc["importancias"]]
    assert importancias == pytest.approx(TABELA_11, abs=5e-4)
    temporal = {t["ano"]: t["r_quadrado_particao_tcc"] for t in rf_tcc["validacao_temporal"]}
    assert {ano: temporal[ano] for ano in FIGURA_20} == pytest.approx(FIGURA_20, abs=1e-3)


def test_fora_da_amostra_o_rf_do_tcc_cai_para_0_22(rf_tcc: dict[str, Any]) -> None:
    # Mesmo número da validação comum (tests/test_validacao.py), agora com os escores do TCC
    assert rf_tcc["dentro_amostra"]["r_quadrado"] == pytest.approx(0.734, abs=1e-3)
    assert rf_tcc["fora_amostra"]["folds"]["r_quadrado"]["media"] == pytest.approx(0.221, abs=1e-3)


def test_validacao_temporal_mede_persistencia(rf_tcc: dict[str, Any]) -> None:
    # Achado de 06/12: anos anteriores aos dados têm R² parecido com 2011
    temporal = {t["ano"]: t["r_quadrado_particao_tcc"] for t in rf_tcc["validacao_temporal"]}
    assert temporal[2008] == pytest.approx(0.640, abs=1e-3)
    assert temporal[2009] == pytest.approx(0.636, abs=1e-3)


def test_pdp_e_permutacao_cobrem_os_cinco_fatores(rf_tcc: dict[str, Any]) -> None:
    assert [d["fator"] for d in rf_tcc["dependencia_parcial"]] == FATORES
    assert all(len(d["grade"]) == len(d["media"]) > 2 for d in rf_tcc["dependencia_parcial"])
    assert all(np.isfinite(i["permutacao"]) for i in rf_tcc["importancias"])

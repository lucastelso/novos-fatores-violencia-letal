"""
Baixa os centroides municipais do IBGE e grava o parquet versionado.

    uv run python scripts/baixar_centroides_ibge_manual.py

Uma única requisição à API de malhas do IBGE (v3, metadados da malha municipal vigente)
devolve, para cada município, o centroide calculado pelo IBGE (longitude e latitude em
graus decimais, SIRGAS 2000) e a área em km². O resultado vai para
`dados_legado/centroides_municipios_ibge.parquet` (cod_ibge, latitude, longitude,
area_km2), carregado no banco por `etl.carga_centroides` e usado nos pesos espaciais do
I de Moran.

Precisa de rede; por isso fica fora do pytest e da imagem. Rodar de novo só quando a
malha mudar (município novo): o parquet é o dado de referência, e o script imprime o
sha256 para conferência no ESTADO.
"""

import asyncio
import hashlib
import sys
from pathlib import Path
from typing import Any, Final

import httpx
import polars as pl

URL: Final = (
    "https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR/metadados"
    "?intrarregiao=municipio"
)
DESTINO: Final = (
    Path(__file__).resolve().parents[1]
    / "src"
    / "novos_fatores_violencia"
    / "dados_legado"
    / "centroides_municipios_ibge.parquet"
)
# Retângulo envolvente do território brasileiro (com folga), para recusar lixo
LATITUDE: Final = (-34.0, 5.5)
LONGITUDE: Final = (-74.5, -28.5)
MINIMO_MUNICIPIOS: Final = 5_570


async def baixar() -> list[dict[str, Any]]:
    async with httpx.AsyncClient(
        timeout=60, headers={"User-Agent": "python-httpx"}, follow_redirects=True
    ) as cliente:
        resposta = await cliente.get(URL)
        resposta.raise_for_status()
        registros: list[dict[str, Any]] = resposta.json()
        return registros


def tabela(registros: list[dict[str, Any]]) -> pl.DataFrame:
    area_em_km2 = all(r["area"]["unidade"]["id"] == "km2" for r in registros)
    if not area_em_km2:
        raise ValueError("A API devolveu área numa unidade diferente de km².")
    df = (
        pl.DataFrame(
            {
                "cod_ibge": [int(r["id"]) for r in registros],
                "latitude": [float(r["centroide"]["latitude"]) for r in registros],
                "longitude": [float(r["centroide"]["longitude"]) for r in registros],
                "area_km2": [float(r["area"]["dimensao"]) for r in registros],
            },
            schema={
                "cod_ibge": pl.Int32,
                "latitude": pl.Float64,
                "longitude": pl.Float64,
                "area_km2": pl.Float64,
            },
        )
        .sort("cod_ibge")
    )
    if df.height < MINIMO_MUNICIPIOS or df.get_column("cod_ibge").n_unique() != df.height:
        raise ValueError(f"{df.height} registros, esperados ≥ {MINIMO_MUNICIPIOS} códigos únicos.")
    fora = df.filter(
        ~pl.col("latitude").is_between(*LATITUDE) | ~pl.col("longitude").is_between(*LONGITUDE)
    )
    if not fora.is_empty():
        raise ValueError(f"{fora.height} centroides fora do território brasileiro.")
    return df


def main() -> None:
    registros = asyncio.run(baixar())
    df = tabela(registros)
    df.write_parquet(DESTINO, compression="zstd", statistics=False)
    sha256 = hashlib.sha256(DESTINO.read_bytes()).hexdigest()
    print(f"{df.height} municípios → {DESTINO.name} (sha256 {sha256})")


if __name__ == "__main__":
    try:
        main()
    except (httpx.HTTPError, ValueError) as erro:
        sys.exit(f"Falhou: {erro}")

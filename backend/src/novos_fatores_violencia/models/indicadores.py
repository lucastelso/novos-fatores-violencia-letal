"""
Modelos ORM das tabelas do PostgreSQL.

O ORM descreve o schema para o Alembic (migrations/) e para os ETLs; as consultas do
caminho quente são SQL puro via core/repository.py. Mudou um modelo, escreva a migração
correspondente e rode `alembic check` (não há create_all em lugar nenhum).
"""

from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Double,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    MetaData,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    false,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

POSTGRES_NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

metadata_obj = MetaData(naming_convention=POSTGRES_NAMING_CONVENTION)

# Precisão dupla nativa (f64 no Arrow/Polars), devolvida como float e não Decimal
DUPLA: Double[float] = Double(asdecimal=False)

# Faixa aceita para anos de referência (CHECK nas tabelas com ano)
ANO_VALIDO = "BETWEEN 1990 AND 2100"


class Base(DeclarativeBase):
    metadata = metadata_obj


class DimensaoIndicadores(Base):
    """Dimensão das variáveis brutas (IBGE, Atlas DH, IPEA, DATASUS)."""

    __tablename__ = "dim_indicadores"

    id_dim_indicador: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Código da série no Ipeadata; nulo quando o indicador vem de outra fonte
    id_ipea: Mapped[str | None] = mapped_column(String(20), nullable=True, unique=True)
    cod_indicador: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    nome_indicador: Mapped[str] = mapped_column(String(255), nullable=False)
    explicacao_indicador: Mapped[str | None] = mapped_column(Text, nullable=True)
    fonte_indicador: Mapped[str | None] = mapped_column(Text, nullable=True)

    __table_args__ = (
        Index("ix_dim_indicadores_id_ipea", "id_ipea"),
        Index("ix_dim_indicadores_cod_indicador", "cod_indicador"),
        UniqueConstraint("id_ipea", "cod_indicador", name="uq_dim_indicadores_ipea_cod"),
    )


class DimensaoMunicipios(Base):
    """
    Dimensão espacial: um registro por código IBGE de 7 dígitos. Latitude e longitude são
    o centroide do IBGE (graus decimais), base dos pesos espaciais do I de Moran.
    """

    __tablename__ = "dim_municipios"

    id_dim_municipio: Mapped[int] = mapped_column(Integer, primary_key=True)
    cod_ibge: Mapped[int] = mapped_column(Integer, nullable=False, unique=True)
    nome_municipio: Mapped[str] = mapped_column(String(255), nullable=False)
    uf: Mapped[str] = mapped_column(String(2), nullable=False)
    regiao: Mapped[str] = mapped_column(String(20), nullable=False)
    latitude: Mapped[float | None] = mapped_column(DUPLA, nullable=True)
    longitude: Mapped[float | None] = mapped_column(DUPLA, nullable=True)

    __table_args__ = (
        Index("ix_dim_municipios_cod_ibge", "cod_ibge"),
        Index("ix_dim_municipios_id_dim_municipio", "id_dim_municipio"),
        Index("ix_dim_municipios_uf", "uf"),
        CheckConstraint("(latitude IS NULL) = (longitude IS NULL)", name="coordenadas_completas"),
        CheckConstraint(
            "latitude BETWEEN -90 AND 90 AND longitude BETWEEN -180 AND 180",
            name="coordenadas_validas",
        ),
    )


class FatoIndicadoresBrutos(Base):
    """
    Observações brutas em formato longo (município × indicador × ano), antes da PCA.
    Um ano novo (ex.: o Censo de 2022) entra como linhas novas, sem mudar o schema.
    """

    __tablename__ = "fato_indicadores_brutos"

    id_fato: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_dim_municipio: Mapped[int] = mapped_column(
        Integer, ForeignKey("dim_municipios.id_dim_municipio"), nullable=False
    )
    id_dim_indicador: Mapped[int] = mapped_column(
        Integer, ForeignKey("dim_indicadores.id_dim_indicador"), nullable=False
    )
    ano_referencia: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    valor_indicador: Mapped[float] = mapped_column(DUPLA, nullable=False)

    __table_args__ = (
        Index("ix_fato_indicadores_ano_municipio", "ano_referencia", "id_dim_municipio"),
        UniqueConstraint(
            "ano_referencia", "id_dim_municipio", "id_dim_indicador", name="uq_fato_ano_mun_ind"
        ),
        CheckConstraint(f"ano_referencia {ANO_VALIDO}", name="ano_valido"),
    )


class DimensaoFatoresPCA(Base):
    """Metadados dos fatores temáticos gerados pela PCA."""

    __tablename__ = "dim_fatores_pca"

    id_dim_fator: Mapped[int] = mapped_column(Integer, primary_key=True)
    cod_fator: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    nome_fator: Mapped[str] = mapped_column(String(255), nullable=False)
    construcao_fator: Mapped[str | None] = mapped_column(Text, nullable=True)
    explicacao_fator: Mapped[str | None] = mapped_column(Text, nullable=True)


class AjustePCA(Base):
    """
    Um ajuste da PCA temática: ano dos dados, amostra e origem dos escores.

    - `legado`: escores do TCC (`dados_legado/fatores_pca.parquet`), sem cargas gravadas;
    - `recalculado`: PCA ajustada pelo pipeline sobre os dados do ano;
    - `projetado`: dados do ano projetados nas cargas e no scaler de `id_ajuste_base`
      (ex.: 2022 nos componentes de 2010, para comparar anos na mesma métrica).

    Só um ajuste por ano é o padrão (`eh_padrao`), usado quando a API não pede outro.
    """

    __tablename__ = "pca_ajuste"

    id_pca_ajuste: Mapped[int] = mapped_column(Integer, primary_key=True)
    cod_ajuste: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    ano_dados: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    origem: Mapped[str] = mapped_column(String(20), nullable=False)
    id_ajuste_base: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("pca_ajuste.id_pca_ajuste"), nullable=True
    )
    # Composição dos temas (machine_learning/temas_pca.ESPECIFICACOES); 'tcc' = a do estudo
    especificacao: Mapped[str] = mapped_column(
        String(30), nullable=False, server_default=text("'tcc'")
    )
    pop_minima: Mapped[int] = mapped_column(Integer, nullable=False)
    n_amostra: Mapped[int] = mapped_column(Integer, nullable=False)
    random_state: Mapped[int | None] = mapped_column(Integer, nullable=True)
    versao_sklearn: Mapped[str | None] = mapped_column(String(20), nullable=True)
    eh_padrao: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=false())
    descricao: Mapped[str | None] = mapped_column(Text, nullable=True)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    __table_args__ = (
        CheckConstraint("origem IN ('legado', 'recalculado', 'projetado')", name="origem_valida"),
        CheckConstraint(
            "(origem = 'projetado') = (id_ajuste_base IS NOT NULL)", name="base_so_na_projecao"
        ),
        CheckConstraint(f"ano_dados {ANO_VALIDO}", name="ano_valido"),
        CheckConstraint("n_amostra > 0", name="amostra_positiva"),
        Index(
            "uq_pca_ajuste_padrao_por_ano",
            "ano_dados",
            unique=True,
            postgresql_where=text("eh_padrao"),
        ),
    )


class FatorAjustePCA(Base):
    """Variância de cada fator temático num ajuste (Tabela 5 do TCC, para 2010)."""

    __tablename__ = "pca_fator_ajuste"

    id_pca_ajuste: Mapped[int] = mapped_column(
        Integer, ForeignKey("pca_ajuste.id_pca_ajuste", ondelete="CASCADE"), primary_key=True
    )
    id_dim_fator: Mapped[int] = mapped_column(
        Integer, ForeignKey("dim_fatores_pca.id_dim_fator"), primary_key=True
    )
    # Autovalor do 1º componente do tema (variância dos escores) e fração da variância
    autovalor: Mapped[float] = mapped_column(DUPLA, nullable=False)
    variancia_explicada: Mapped[float] = mapped_column(DUPLA, nullable=False)
    sinal_invertido: Mapped[bool] = mapped_column(Boolean, nullable=False)

    __table_args__ = (
        CheckConstraint(
            "variancia_explicada > 0 AND variancia_explicada <= 1", name="variancia_valida"
        ),
    )


class CargaPCA(Base):
    """
    Artefatos por indicador que permitem auditar e reaplicar um ajuste: o coeficiente do
    autovetor (já com o sinal do fator) e a média e o desvio do StandardScaler (ddof = 0).
    Escore = Σ coeficiente · (x − média) / desvio. A carga fatorial (correlação entre a
    variável e o fator) é coeficiente · √autovalor.
    """

    __tablename__ = "pca_carga"

    id_pca_ajuste: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_dim_indicador: Mapped[int] = mapped_column(
        Integer, ForeignKey("dim_indicadores.id_dim_indicador"), primary_key=True
    )
    id_dim_fator: Mapped[int] = mapped_column(Integer, nullable=False)
    coeficiente: Mapped[float] = mapped_column(DUPLA, nullable=False)
    media: Mapped[float] = mapped_column(DUPLA, nullable=False)
    desvio: Mapped[float] = mapped_column(DUPLA, nullable=False)

    __table_args__ = (
        # Cada indicador pertence a um fator que existe no mesmo ajuste
        ForeignKeyConstraint(
            ["id_pca_ajuste", "id_dim_fator"],
            ["pca_fator_ajuste.id_pca_ajuste", "pca_fator_ajuste.id_dim_fator"],
            ondelete="CASCADE",
        ),
        CheckConstraint("desvio > 0", name="desvio_positivo"),
    )


class ConsolidadoModelagem(Base):
    """
    Tabela desnormalizada para a modelagem: a matriz X (fatores da PCA) e o vetor Y
    (taxa de MVI do ano) alinhados por ajuste da PCA, município e ano. Apagar um ajuste
    apaga os seus escores.
    """

    __tablename__ = "consolidado_modelagem"

    id_consolidado: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_pca_ajuste: Mapped[int] = mapped_column(
        Integer, ForeignKey("pca_ajuste.id_pca_ajuste", ondelete="CASCADE"), nullable=False
    )
    id_dim_municipio: Mapped[int] = mapped_column(
        Integer, ForeignKey("dim_municipios.id_dim_municipio"), nullable=False
    )
    ano_referencia: Mapped[int] = mapped_column(SmallInteger, nullable=False)

    taxa_violencia: Mapped[float | None] = mapped_column(DUPLA, nullable=True)

    fator_populacao: Mapped[float | None] = mapped_column(DUPLA, nullable=True)
    fator_educacao: Mapped[float | None] = mapped_column(DUPLA, nullable=True)
    fator_infraestrutura: Mapped[float | None] = mapped_column(DUPLA, nullable=True)
    fator_pobreza_desigualdade: Mapped[float | None] = mapped_column(DUPLA, nullable=True)
    fator_emprego: Mapped[float | None] = mapped_column(DUPLA, nullable=True)

    municipio: Mapped["DimensaoMunicipios"] = relationship(lazy="selectin")

    __table_args__ = (
        Index("ix_consolidado_ano_taxa", "ano_referencia", "taxa_violencia"),
        UniqueConstraint(
            "id_pca_ajuste",
            "ano_referencia",
            "id_dim_municipio",
            name="uq_consolidado_ajuste_ano_mun",
        ),
        CheckConstraint("taxa_violencia >= 0", name="taxa_nao_negativa"),
        CheckConstraint(f"ano_referencia {ANO_VALIDO}", name="ano_valido"),
    )


class OtimizacaoRF(Base):
    """
    Otimização de hiperparâmetros do Random Forest com CV aninhada (roadmap 4.9), gravada
    pela CLI `etl.otimizar_random_forest`. A API usa `melhores_hiperparametros` quando o
    pedido escolhe a origem "otimizado"; `resultado` guarda o desempenho otimista (CV do
    contexto completo), o estimado (folds externos), a escolha de cada fold externo e o
    ranking das configurações.
    """

    __tablename__ = "rf_otimizacao"

    id_rf_otimizacao: Mapped[int] = mapped_column(Integer, primary_key=True)
    cod_otimizacao: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    ano_dados: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    especificacao: Mapped[str] = mapped_column(String(30), nullable=False)
    pop_minima: Mapped[int] = mapped_column(Integer, nullable=False)
    n_amostra: Mapped[int] = mapped_column(Integer, nullable=False)
    n_iter: Mapped[int] = mapped_column(Integer, nullable=False)
    semente: Mapped[int] = mapped_column(Integer, nullable=False)
    espaco_busca: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    melhores_hiperparametros: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    r2_cv_completo: Mapped[float] = mapped_column(DUPLA, nullable=False)
    rmse_cv_completo: Mapped[float] = mapped_column(DUPLA, nullable=False)
    r2_externo_media: Mapped[float] = mapped_column(DUPLA, nullable=False)
    r2_externo_dp: Mapped[float] = mapped_column(DUPLA, nullable=False)
    rmse_externo_media: Mapped[float] = mapped_column(DUPLA, nullable=False)
    resultado: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    versao_sklearn: Mapped[str] = mapped_column(String(20), nullable=False)
    duracao_s: Mapped[float] = mapped_column(DUPLA, nullable=False)
    eh_padrao: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=false())
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    __table_args__ = (
        CheckConstraint(f"ano_dados {ANO_VALIDO}", name="ano_valido"),
        CheckConstraint("n_iter > 0", name="n_iter_positivo"),
        CheckConstraint("n_amostra > 0", name="amostra_positiva"),
        Index(
            "uq_rf_otimizacao_padrao_por_ano",
            "ano_dados",
            unique=True,
            postgresql_where=text("eh_padrao"),
        ),
    )

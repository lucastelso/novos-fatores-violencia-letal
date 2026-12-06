"""
Modelos ORM das tabelas do PostgreSQL.

O ORM descreve o schema para o Alembic (migrations/) e para os ETLs; as consultas do
caminho quente são SQL puro via core/repository.py. Mudou um modelo, escreva a migração
correspondente e rode `alembic check` (não há create_all em lugar nenhum).
"""

from sqlalchemy import (
    Double,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
)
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
    """Dimensão espacial: um registro por código IBGE de 7 dígitos."""

    __tablename__ = "dim_municipios"

    id_dim_municipio: Mapped[int] = mapped_column(Integer, primary_key=True)
    cod_ibge: Mapped[int] = mapped_column(Integer, nullable=False, unique=True)
    nome_municipio: Mapped[str] = mapped_column(String(255), nullable=False)
    uf: Mapped[str] = mapped_column(String(2), nullable=False)
    regiao: Mapped[str] = mapped_column(String(20), nullable=False)

    __table_args__ = (
        Index("ix_dim_municipios_cod_ibge", "cod_ibge"),
        Index("ix_dim_municipios_id_dim_municipio", "id_dim_municipio"),
        Index("ix_dim_municipios_uf", "uf"),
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
    )


class DimensaoFatoresPCA(Base):
    """Metadados dos fatores temáticos gerados pela PCA."""

    __tablename__ = "dim_fatores_pca"

    id_dim_fator: Mapped[int] = mapped_column(Integer, primary_key=True)
    cod_fator: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    nome_fator: Mapped[str] = mapped_column(String(255), nullable=False)
    construcao_fator: Mapped[str | None] = mapped_column(Text, nullable=True)
    explicacao_fator: Mapped[str | None] = mapped_column(Text, nullable=True)


class ConsolidadoModelagem(Base):
    """
    Tabela desnormalizada para a modelagem: a matriz X (fatores da PCA) e o vetor Y
    (taxa de violência letal) alinhados por município e ano.
    """

    __tablename__ = "consolidado_modelagem"

    id_consolidado: Mapped[int] = mapped_column(Integer, primary_key=True)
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
        UniqueConstraint("ano_referencia", "id_dim_municipio", name="uq_consolidado_ano_mun"),
    )

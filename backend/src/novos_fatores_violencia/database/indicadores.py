from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy import (
    MetaData, String, Integer, Text, 
    ForeignKey, Index, UniqueConstraint, Float, SmallInteger, Double
)
POSTGRES_NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s"
}

metadata_obj = MetaData(naming_convention=POSTGRES_NAMING_CONVENTION)

class Base(DeclarativeBase):
    metadata = metadata_obj

class DimensaoIndicadores(Base):
    """Tabela de dimensão para as variáveis originais brutas (IBGE/IPEA)."""
    __tablename__ = "dim_indicadores"

    id_dim_indicador: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_ipea: Mapped[str] = mapped_column(String(20), nullable=False, unique=True)
    cod_indicador: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    nome_indicador: Mapped[str] = mapped_column(String(255), nullable=False)
    explicacao_indicador: Mapped[str] = mapped_column(Text, nullable=True)
    fonte_indicador: Mapped[str] = mapped_column(Text, nullable=True)

    __table_args__ = (
        Index('ix_dim_indicadores_id_ipea', 'id_ipea'),
        Index('ix_dim_indicadores_cod_indicador', 'cod_indicador'),
        UniqueConstraint('id_ipea', 'cod_indicador', name='uq_dim_indicadores_ipea_cod')
    )

class DimensaoMunicipios(Base):
    """Tabela de dimensão espacial."""
    __tablename__ = "dim_municipios"

    id_dim_municipio: Mapped[int] = mapped_column(Integer, primary_key=True)
    cod_ibge: Mapped[str] = mapped_column(String(7), nullable=False, unique=True)
    nome_municipio: Mapped[str] = mapped_column(String(255), nullable=False)
    uf: Mapped[str] = mapped_column(String(2), nullable=False)
    regiao: Mapped[str] = mapped_column(String(20), nullable=False)
    
    __table_args__ = (
        Index('ix_dim_municipios_cod_ibge', 'cod_ibge'),
        Index('ix_dim_municipios_id_dim_municipio', 'id_dim_municipio'),
        Index('ix_dim_municipios_uf', 'uf'),
    )

class FatoIndicadoresBrutos(Base):
    """
    Armazena as observações brutas antes da transformação por componentes principais (PCA).
    Utiliza Float (Double Precision) para compatibilidade nativa com f64 (Arrow/Polars).
    """
    __tablename__ = "fato_indicadores_brutos"

    id_fato: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_dim_municipio: Mapped[int] = mapped_column(Integer, ForeignKey("dim_municipios.id_dim_municipio"), nullable=False)
    id_dim_indicador: Mapped[int] = mapped_column(Integer, ForeignKey("dim_indicadores.id_dim_indicador"), nullable=False)
    ano_referencia: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    valor_indicador: Mapped[float] = mapped_column(Double(asdecimal=False), nullable=False)

    __table_args__ = (
        Index('ix_fato_indicadores_ano_municipio', 'ano_referencia', 'id_dim_municipio'),
        UniqueConstraint('ano_referencia', 'id_dim_municipio', 'id_dim_indicador', name='uq_fato_ano_mun_ind')
    )

class DimensaoFatoresPCA(Base):
    """Metadados dos fatores gerados pela Análise de Componentes Principais."""
    __tablename__ = "dim_fatores_pca"

    id_dim_fator: Mapped[int] = mapped_column(Integer, primary_key=True)
    cod_fator: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    nome_fator: Mapped[str] = mapped_column(String(255), nullable=False)
    construcao_fator: Mapped[str] = mapped_column(Text, nullable=True)
    explicacao_fator: Mapped[str] = mapped_column(Text, nullable=True)

class ConsolidadoModelagem(Base):
    """
    Tabela Desnormalizada (One Big Table) exclusiva para Machine Learning e Estatística.
    Aqui temos a Matriz X (Fatores) e o Vetor Y (Taxa de Violência) alinhados.
    Essa tabela deve ser atualizada de forma assíncrona pelo backend sempre que novos dados do Censo (2022) passarem pelo pipeline de PCA.
    """
    __tablename__ = "consolidado_modelagem"

    id_consolidado: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_dim_municipio: Mapped[int] = mapped_column(Integer, ForeignKey("dim_municipios.id_dim_municipio"), nullable=False)
    ano_referencia: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    
    # Variável Dependente (Y)
    taxa_violencia: Mapped[float] = mapped_column(Float(asdecimal=False), nullable=True)
    
    # Variáveis Independentes (Fatores PCA - X)
    fator_populacao: Mapped[float] = mapped_column(Float(asdecimal=False), nullable=True)
    fator_educacao: Mapped[float] = mapped_column(Float(asdecimal=False), nullable=True)
    fator_infraestrutura: Mapped[float] = mapped_column(Float(asdecimal=False), nullable=True)
    fator_pobreza_desigualdade: Mapped[float] = mapped_column(Float(asdecimal=False), nullable=True)
    fator_emprego: Mapped[float] = mapped_column(Float(asdecimal=False), nullable=True)

    # Relacionamento ORM (útil para consultas aninhadas via FastAPI)
    municipio: Mapped["DimensaoMunicipios"] = relationship(lazy="selectin")

    __table_args__ = (
        Index('ix_consolidado_ano_uf', 'ano_referencia', 'taxa_violencia'),
        UniqueConstraint('ano_referencia', 'id_dim_municipio', name='uq_consolidado_ano_mun')
    )
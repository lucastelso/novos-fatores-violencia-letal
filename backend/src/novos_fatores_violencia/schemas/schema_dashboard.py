from pydantic import BaseModel, Field


class APIResponse[T](BaseModel):
    """Esquema genérico para a estrutura padrão de stats: resposta, dados: []"""
    status: str
    dados: list[T]



class ListaIndicadores(BaseModel):
    """Resposta padrão para a lista de metadados dos indicadores"""
    cod_indicador: str
    nome_indicador: str
    explicacao_indicador: str | None = None
    fonte_indicador: str | None = None

class AgregarIndicador(BaseModel):
    """
    Resposta padrão padra a agregação de todos os indicadores dado
    uma determinada população e unidade de agrupamento.
    uf e cod_ibge só vêm preenchidos quando a unidade é o município.
    """
    unidade: str
    uf: str | None = None
    cod_ibge: int | None = None
    cod_indicador: str
    nome_indicador: str
    valor_agregado: float

class ValorMunicipio(BaseModel):
    """Um indicador num município (mapa); a população é a do mesmo ano, se houver."""
    cod_ibge: int
    valor: float
    populacao: float | None = None

class CompararIndicadores(BaseModel):
    """Resposta padrão para a comparação de dois indicadores pela api"""
    unidade: str
    valor_indicador_1: float = Field(..., description="Valor computado para o indicador 1")
    valor_indicador_2: float = Field(..., description="Valor computado para o indicador 2")

class EstatisticasIndicador(BaseModel):
    """
    Resposta padrão para estatísticas descritivas dos indicadores.
    Estrutura otimizada para renderização nativa de Boxplots no Frontend.
    """
    unidade: str
    nome_indicador: str

    # Os 5 Números de Resumo de Tukey (Boxplot)
    minimo: float | None = None
    q1: float | None = None
    mediana: float | None = None
    q3: float | None = None
    maximo: float | None = None

    # Momentos Estatísticos Adicionais
    media: float | None = None
    variancia: float | None = None
    desvio_padrao: float | None = None

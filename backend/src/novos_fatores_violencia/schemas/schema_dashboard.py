from typing import Generic, TypeVar, List, Optional
from pydantic import BaseModel, Field

# Variável de tipo genérico para a a estrutura da resposta da API
T = TypeVar('T')

class APIResponse(BaseModel, Generic[T]):
    """Esquema genérico para a estrutura padrão de stats: resposta, dados: []"""
    status: str
    dados: List[T]



class ListaIndicadores(BaseModel):
    """Resposta padrão para a lista de metadados dos indicadores"""
    cod_indicador: str
    nome_indicador: str
    explicacao_indicador: str
    fonte_indicador: str

class AgregarIndicador(BaseModel):
    """
    Resposta padrão padra a agregação de todos os indicadores dado
    uma determinada população e unidade de agrupamento 
    """
    unidade: str
    uf: str
    cod_ibge: int
    cod_indicador: str
    nome_indicador: str
    valor_agregado: float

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
    minimo: Optional[float] = None
    q1: Optional[float] = None
    mediana: Optional[float] = None
    q3: Optional[float] = None
    maximo: Optional[float] = None
    
    # Momentos Estatísticos Adicionais
    media: Optional[float] = None
    variancia: Optional[float] = None
    desvio_padrao: Optional[float] = None
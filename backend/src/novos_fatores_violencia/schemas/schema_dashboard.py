from typing import Generic, TypeVar, List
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

from typing import Optional

class EstatisticasIndicador(BaseModel):
    """Resposta padrão para estatisticas dos indicadores"""
    unidade: str
    nome_indicador: str
    media: Optional[float] = None
    mediana: Optional[float] = None
    q1: Optional[float] = None
    q2: Optional[float] = None
    q3: Optional[float] = None
    q4: Optional[float] = None
    variancia: Optional[float] = None
    desvio_padrao: Optional[float] = None

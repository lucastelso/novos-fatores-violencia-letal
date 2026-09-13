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
    indicador1: float
    indicador2: float

class EstatisticasIndicador(BaseModel):
    """Resposta padrõa para estatisticas dos indicadores"""
    unidade: str
    nome_indicador: str
    media: float
    mediana: float
    q1: float
    q2: float
    q3: float
    q4: float
    variancia: float
    desvio_padrao: float

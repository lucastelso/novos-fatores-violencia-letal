from typing import Generic, TypeVar, List
from pydantic import BaseModel, Field

# Definimos uma variável de tipo genérico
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


# O seu dado estatístico específico
class EstatisticaIndicador(BaseModel):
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

# Como utilizar no retorno da sua função (ex: no FastAPI):
# @app.get("/estatisticas", response_model=APIResponse[EstatisticaIndicador])
# def get_estatisticas():
#     ...
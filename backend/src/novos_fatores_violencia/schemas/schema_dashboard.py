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


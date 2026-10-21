import os

# Settings() é instanciado no import do pacote. Valores fictícios: nenhum teste
# abre conexão com o banco (o repositório é substituído quando necessário).
for _variavel, _valor in {
    "POSTGRES_USER": "teste",
    "POSTGRES_PASSWORD": "teste",
    "POSTGRES_DB": "teste",
    "DB_HOST": "localhost",
    "DB_PORT": "5432",
}.items():
    os.environ.setdefault(_variavel, _valor)

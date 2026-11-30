"""Objetos compartilhados pelo app inteiro.

`db` e a conexao com o banco. Ele fica aqui (e nao no __init__.py) para
que os modelos e as rotas possam importa-lo sem import circular.
"""

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

# Nomes fixos para indices e chaves: deixa o banco previsivel e facilita
# migracoes no futuro.
CONVENCAO_DE_NOMES = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=CONVENCAO_DE_NOMES)


db = SQLAlchemy(model_class=Base)

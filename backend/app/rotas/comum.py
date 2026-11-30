"""Pecas usadas por todas as rotas de dados.

Controle de acesso: toda busca filtra pelo usuario logado. Se alguem pedir o
id de algo de outra pessoa, a resposta e 404 ("nao encontrado"), igual a um
id que nao existe. Assim ninguem consegue nem descobrir que aquilo existe.
"""

from flask import g
from sqlalchemy import select

from ..extensoes import db
from ..seguranca.validacao import ErroApi


def do_usuario(modelo, registro_id: int):
    """Busca um registro com `usuario_id` do usuario logado, ou responde 404."""
    registro = db.session.scalar(
        select(modelo).where(modelo.id == registro_id, modelo.usuario_id == g.usuario.id)
    )
    if registro is None:
        raise ErroApi(404, "Não encontrado.")
    return registro


def aplicar(registro, mudancas: dict) -> None:
    """Copia os campos enviados para o registro."""
    for campo, valor in mudancas.items():
        setattr(registro, campo, valor)

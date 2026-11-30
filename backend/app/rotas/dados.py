"""Contas e projetos do usuario logado.

Controle de acesso: toda consulta filtra por `usuario_id = usuario logado`.
Se alguem pedir o id de uma conta de outra pessoa, a resposta e 404
("nao encontrada"), igual a um id que nao existe. Assim ninguem consegue
nem descobrir que aquele registro existe.

Por enquanto: listar, ver e excluir. Criar e editar entram na proxima etapa.
"""

from flask import Blueprint, g
from sqlalchemy import select

from ..extensoes import db
from ..modelos import Conta, Projeto
from ..seguranca.sessoes import exige_login
from ..seguranca.validacao import ErroApi

bp = Blueprint("dados", __name__)


def _do_usuario(modelo, registro_id: int):
    registro = db.session.scalar(
        select(modelo).where(modelo.id == registro_id, modelo.usuario_id == g.usuario.id)
    )
    if registro is None:
        raise ErroApi(404, "Não encontrado.")
    return registro


def conta_json(c: Conta) -> dict:
    return {
        "id": c.id, "nome": c.nome, "valor_centavos": c.valor_centavos,
        "dia_vencimento": c.dia_vencimento, "categoria": c.categoria,
        "inicio_mes": c.inicio_mes, "fim_mes": c.fim_mes, "parcelado": c.parcelado,
        "desconto_folha": c.desconto_folha, "observacao": c.observacao, "ativo": c.ativo,
    }


def projeto_json(p: Projeto) -> dict:
    return {
        "id": p.id, "nome": p.nome, "descricao": p.descricao, "meta_centavos": p.meta_centavos,
        "prazo_mes": p.prazo_mes, "cor": p.cor, "status": p.status,
        "guardado_centavos": sum(a.valor_centavos for a in p.aportes),
        "etapas": [{"id": e.id, "texto": e.texto, "status": e.status, "ordem": e.ordem} for e in p.etapas],
    }


@bp.get("/contas")
@exige_login()
def listar_contas():
    contas = db.session.scalars(
        select(Conta).where(Conta.usuario_id == g.usuario.id).order_by(Conta.dia_vencimento, Conta.nome)
    )
    return {"contas": [conta_json(c) for c in contas]}


@bp.get("/contas/<int:conta_id>")
@exige_login()
def ver_conta(conta_id: int):
    return {"conta": conta_json(_do_usuario(Conta, conta_id))}


@bp.delete("/contas/<int:conta_id>")
@exige_login()
def excluir_conta(conta_id: int):
    db.session.delete(_do_usuario(Conta, conta_id))
    db.session.commit()
    return {"ok": True}


@bp.get("/projetos")
@exige_login()
def listar_projetos():
    projetos = db.session.scalars(
        select(Projeto).where(Projeto.usuario_id == g.usuario.id).order_by(Projeto.criado_em)
    )
    return {"projetos": [projeto_json(p) for p in projetos]}


@bp.get("/projetos/<int:projeto_id>")
@exige_login()
def ver_projeto(projeto_id: int):
    return {"projeto": projeto_json(_do_usuario(Projeto, projeto_id))}


@bp.delete("/projetos/<int:projeto_id>")
@exige_login()
def excluir_projeto(projeto_id: int):
    db.session.delete(_do_usuario(Projeto, projeto_id))
    db.session.commit()
    return {"ok": True}

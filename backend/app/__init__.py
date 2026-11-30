"""Em Dia - API de controle financeiro.

Este arquivo monta a aplicacao Flask (padrao "application factory"):
cada parte da API fica num arquivo proprio dentro de `rotas/` e e
registrada aqui.
"""

import os
import sqlite3

from flask import Flask, jsonify
from sqlalchemy import event
from sqlalchemy.engine import Engine
from werkzeug.exceptions import HTTPException

from .extensoes import db
from .seguranca.validacao import ErroApi


@event.listens_for(Engine, "connect")
def _ligar_chaves_estrangeiras(conexao, _registro):
    # O SQLite so respeita as ligacoes entre tabelas (chaves estrangeiras)
    # quando isto e ligado em cada conexao.
    if isinstance(conexao, sqlite3.Connection):
        cursor = conexao.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


_MENSAGENS_HTTP = {
    400: "Requisição inválida.",
    404: "Não encontrado.",
    405: "Método não permitido.",
    413: "Os dados enviados são grandes demais.",
}


def create_app(config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.json.ensure_ascii = False  # devolve acentos normais no JSON

    # O banco fica em backend/instance/emdia.db (pasta fora do git).
    os.makedirs(app.instance_path, exist_ok=True)
    app.config.update(
        SQLALCHEMY_DATABASE_URI="sqlite:///" + os.path.join(app.instance_path, "emdia.db"),
        MAX_CONTENT_LENGTH=64 * 1024,  # nenhum formulario do app passa disso
        COOKIE_SEGURO=True,  # cookie so trafega por HTTPS; o run.py desliga no seu PC
    )
    if config:
        app.config.update(config)

    db.init_app(app)
    from . import modelos  # noqa: F401  (registra as tabelas no db)

    with app.app_context():
        db.create_all()  # cria as tabelas que faltarem; nao apaga dados

    from .comandos import registrar_comandos
    from .rotas.auth import bp as auth_bp
    from .rotas.contas import bp as contas_bp
    from .rotas.projetos import bp as projetos_bp
    from .rotas.saude import bp as saude_bp
    from .seguranca.cabecalhos import registrar_cabecalhos

    registrar_comandos(app)
    registrar_cabecalhos(app)
    app.register_blueprint(saude_bp, url_prefix="/api")
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(contas_bp, url_prefix="/api")
    app.register_blueprint(projetos_bp, url_prefix="/api")

    @app.errorhandler(ErroApi)
    def erro_api(e: ErroApi):
        db.session.rollback()
        return jsonify(e.como_json()), e.status

    @app.errorhandler(HTTPException)
    def erro_http(e: HTTPException):
        return jsonify({"erro": _MENSAGENS_HTTP.get(e.code, "Erro na requisição.")}), e.code

    @app.errorhandler(Exception)
    def erro_inesperado(e: Exception):
        # Nunca mostra detalhes internos para quem esta do outro lado.
        db.session.rollback()
        app.logger.exception("Erro inesperado")
        return jsonify({"erro": "Algo deu errado do nosso lado. Tente de novo."}), 500

    return app

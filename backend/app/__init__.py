"""Em Dia - API de controle financeiro.

Este arquivo monta a aplicacao Flask (padrao "application factory"):
cada parte da API fica num arquivo proprio dentro de `rotas/` e e
registrada aqui.
"""

import os
import sqlite3

from flask import Flask
from sqlalchemy import event
from sqlalchemy.engine import Engine

from .extensoes import db


@event.listens_for(Engine, "connect")
def _ligar_chaves_estrangeiras(conexao, _registro):
    # O SQLite so respeita as ligacoes entre tabelas (chaves estrangeiras)
    # quando isto e ligado em cada conexao.
    if isinstance(conexao, sqlite3.Connection):
        cursor = conexao.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


def create_app(config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.json.ensure_ascii = False  # devolve acentos normais no JSON

    # O banco fica em backend/instance/emdia.db (pasta fora do git).
    os.makedirs(app.instance_path, exist_ok=True)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(app.instance_path, "emdia.db")
    if config:
        app.config.update(config)

    db.init_app(app)
    from . import modelos  # noqa: F401  (registra as tabelas no db)

    with app.app_context():
        db.create_all()  # cria as tabelas que faltarem; nao apaga dados

    from .comandos import registrar_comandos
    from .rotas.saude import bp as saude_bp

    registrar_comandos(app)
    app.register_blueprint(saude_bp, url_prefix="/api")

    return app

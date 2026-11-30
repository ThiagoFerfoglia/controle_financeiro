"""Em Dia - API de controle financeiro.

Este arquivo monta a aplicacao Flask (padrao "application factory"):
cada parte da API fica num arquivo proprio dentro de `rotas/` e e
registrada aqui.
"""

from flask import Flask


def create_app(config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.json.ensure_ascii = False  # devolve acentos normais no JSON

    if config:
        app.config.update(config)

    from .rotas.saude import bp as saude_bp

    app.register_blueprint(saude_bp, url_prefix="/api")

    return app

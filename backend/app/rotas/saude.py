"""Rota de saude: responde se a API esta no ar."""

from datetime import datetime

from flask import Blueprint

bp = Blueprint("saude", __name__)


@bp.get("/saude")
def saude():
    return {
        "status": "ok",
        "app": "Em Dia",
        "horario": datetime.now().isoformat(timespec="seconds"),
    }

import time

import pyotp
import pytest

from app import create_app
from app.extensoes import db

SENHA_BOA = "Cafe!Forte2026"


@pytest.fixture
def app():
    # Cada teste usa um banco novo, so na memoria: nunca toca no emdia.db.
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://", "COOKIE_SEGURO": False})
    with app.app_context():
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def codigo_do_app(segredo: str, passos_a_frente: int = 0) -> str:
    """Codigo de 6 digitos como o app autenticador mostraria."""
    return pyotp.TOTP(segredo).at(int(time.time()) + 30 * passos_a_frente)


class Pessoa:
    """Ajuda os testes a cadastrar e logar alguem de ponta a ponta."""

    def __init__(self, app, email: str, nome: str = "Pessoa Teste"):
        self.client = app.test_client()
        self.email, self.nome = email, nome
        self.csrf = None
        self.segredo = None
        self.codigos = []

    def post(self, url, json=None, csrf=True):
        headers = {"X-CSRF-Token": self.csrf} if csrf and self.csrf else {}
        return self.client.post(url, json=json if json is not None else {}, headers=headers)

    def cadastrar_completo(self):
        r = self.post("/api/auth/cadastro", {"nome": self.nome, "email": self.email, "senha": SENHA_BOA})
        assert r.status_code == 201, r.get_json()
        self.csrf = r.get_json()["csrf"]
        r = self.post("/api/auth/2fa/configurar")
        assert r.status_code == 200, r.get_json()
        self.segredo = r.get_json()["segredo"]
        r = self.post("/api/auth/2fa/ativar", {"codigo": codigo_do_app(self.segredo)})
        assert r.status_code == 200, r.get_json()
        dados = r.get_json()
        self.csrf, self.codigos = dados["csrf"], dados["codigos_recuperacao"]
        return self


@pytest.fixture
def pessoa(app):
    return Pessoa(app, "ana@exemplo.com", "Ana Souza").cadastrar_completo()

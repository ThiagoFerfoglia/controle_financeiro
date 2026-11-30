from datetime import datetime, timedelta

import pytest
from sqlalchemy import select

from app.extensoes import db
from app.modelos import Sessao, Usuario
from app.seguranca.senhas import problemas_da_senha

from .conftest import SENHA_BOA, Pessoa, codigo_do_app


# ---------- Senhas fortes ----------

@pytest.mark.parametrize("senha", ["Ab1!x", "semnumero!Abc", "SEMMINUSCULA1!", "semmaiuscula1!", "SemSimbolo123"])
def test_senha_fraca_e_recusada(senha):
    assert problemas_da_senha(senha) != []


def test_senha_de_6_caracteres_completa_e_aceita():
    assert problemas_da_senha("Ab1!xY") == []


def test_senha_com_palavra_facil_e_recusada():
    assert any("fáceis" in p for p in problemas_da_senha("MinhaSenha!2026"))


def test_senha_com_nome_ou_email_e_recusada():
    assert any("nome" in p for p in problemas_da_senha("Thiago!Forte99", "thiago@x.com", "Thiago"))


def test_senha_forte_e_aceita():
    assert problemas_da_senha(SENHA_BOA, "ana@exemplo.com", "Ana Souza") == []


def test_cadastro_com_senha_fraca_explica_o_que_falta(client):
    r = client.post("/api/auth/cadastro", json={"nome": "Ana", "email": "ana@exemplo.com", "senha": "123"})
    assert r.status_code == 422
    assert "senha" in r.get_json()["campos"]
    assert len(r.get_json()["regras"]) >= 3


def test_senha_guardada_so_como_hash_argon2(app, pessoa):
    usuario = db.session.scalar(select(Usuario).where(Usuario.email == "ana@exemplo.com"))
    assert usuario.senha_hash.startswith("$argon2id$")
    assert SENHA_BOA not in usuario.senha_hash


def test_email_repetido_e_recusado(app, pessoa):
    r = Pessoa(app, "ANA@exemplo.com").post(
        "/api/auth/cadastro", {"nome": "Outra", "email": "ANA@exemplo.com", "senha": SENHA_BOA}
    )
    assert r.status_code == 409


# ---------- Login + 2FA ----------

def test_fluxo_completo_de_login_com_2fa(app, pessoa):
    novo = Pessoa(app, pessoa.email)
    r = novo.post("/api/auth/login", {"email": "ana@exemplo.com", "senha": SENHA_BOA})
    assert r.status_code == 200
    assert r.get_json()["etapa"] == "2fa"
    novo.csrf = r.get_json()["csrf"]

    # So com a senha ainda nao da para ver os dados
    assert novo.client.get("/api/contas").status_code == 401

    r = novo.post("/api/auth/2fa/verificar", {"codigo": codigo_do_app(pessoa.segredo, 1)})
    assert r.status_code == 200, r.get_json()
    assert novo.client.get("/api/contas").status_code == 200


def test_senha_errada_tem_mensagem_generica(app, pessoa):
    r = Pessoa(app, "x").post("/api/auth/login", {"email": "ana@exemplo.com", "senha": "Errada!123abc"})
    r2 = Pessoa(app, "x").post("/api/auth/login", {"email": "naoexiste@exemplo.com", "senha": "Errada!123abc"})
    assert r.status_code == r2.status_code == 401
    assert r.get_json()["erro"] == r2.get_json()["erro"]  # nao revela quais e-mails existem


def test_cinco_senhas_erradas_bloqueiam_a_conta(app, pessoa):
    tentativa = Pessoa(app, "x")
    for _ in range(4):
        assert tentativa.post("/api/auth/login", {"email": pessoa.email, "senha": "Errada!123abc"}).status_code == 401
    assert tentativa.post("/api/auth/login", {"email": pessoa.email, "senha": "Errada!123abc"}).status_code == 429
    # Bloqueada, nem a senha certa entra
    assert tentativa.post("/api/auth/login", {"email": pessoa.email, "senha": SENHA_BOA}).status_code == 429


def test_bloqueio_dura_45_segundos(app, pessoa):
    tentativa = Pessoa(app, "x")
    for _ in range(5):
        r = tentativa.post("/api/auth/login", {"email": pessoa.email, "senha": "Errada!123abc"})
    assert r.status_code == 429
    assert "45 s" in r.get_json()["erro"]
    usuario = db.session.scalar(select(Usuario).where(Usuario.email == pessoa.email))
    restante = (usuario.bloqueado_ate - datetime.now()).total_seconds()
    assert 40 < restante <= 45


def test_bloqueio_acaba_depois_do_tempo(app, pessoa):
    usuario = db.session.scalar(select(Usuario).where(Usuario.email == pessoa.email))
    usuario.bloqueado_ate = datetime.now() - timedelta(seconds=1)
    db.session.commit()
    assert Pessoa(app, "x").post("/api/auth/login", {"email": pessoa.email, "senha": SENHA_BOA}).status_code == 200


def test_codigo_2fa_errado_conta_como_tentativa(app, pessoa):
    novo = Pessoa(app, pessoa.email)
    novo.csrf = novo.post("/api/auth/login", {"email": pessoa.email, "senha": SENHA_BOA}).get_json()["csrf"]
    for _ in range(4):
        assert novo.post("/api/auth/2fa/verificar", {"codigo": "000000"}).status_code == 400
    assert novo.post("/api/auth/2fa/verificar", {"codigo": "000000"}).status_code == 429


def test_mesmo_codigo_2fa_nao_pode_ser_reusado(app, pessoa):
    codigo = codigo_do_app(pessoa.segredo, 1)
    primeiro = Pessoa(app, pessoa.email)
    primeiro.csrf = primeiro.post("/api/auth/login", {"email": pessoa.email, "senha": SENHA_BOA}).get_json()["csrf"]
    assert primeiro.post("/api/auth/2fa/verificar", {"codigo": codigo}).status_code == 200

    segundo = Pessoa(app, pessoa.email)
    segundo.csrf = segundo.post("/api/auth/login", {"email": pessoa.email, "senha": SENHA_BOA}).get_json()["csrf"]
    assert segundo.post("/api/auth/2fa/verificar", {"codigo": codigo}).status_code == 400


def test_codigo_de_recuperacao_funciona_uma_vez(app, pessoa):
    codigo = pessoa.codigos[0]
    for esperado in (200, 400):
        novo = Pessoa(app, pessoa.email)
        novo.csrf = novo.post("/api/auth/login", {"email": pessoa.email, "senha": SENHA_BOA}).get_json()["csrf"]
        r = novo.post("/api/auth/2fa/verificar", {"codigo": codigo})
        assert r.status_code == esperado
    assert len(pessoa.codigos) == 8


def test_logout_encerra_a_sessao(app, pessoa):
    assert pessoa.client.get("/api/auth/eu").status_code == 200
    assert pessoa.post("/api/auth/logout").status_code == 200
    assert pessoa.client.get("/api/auth/eu").status_code == 401


def test_token_da_sessao_nao_fica_no_banco(app, pessoa):
    cookie = pessoa.client.get_cookie("emdia_sessao", path="/api")
    assert cookie is not None and cookie.http_only and cookie.same_site == "Strict"
    hashes = list(db.session.scalars(select(Sessao.token_hash)))
    assert cookie.value not in hashes


def test_sessao_expirada_nao_vale(app, pessoa):
    for s in db.session.scalars(select(Sessao)):
        s.expira_em = datetime.now() - timedelta(seconds=1)
    db.session.commit()
    assert pessoa.client.get("/api/auth/eu").status_code == 401

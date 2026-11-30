from sqlalchemy import select

from app.extensoes import db
from app.modelos import Conta, Projeto, Usuario

from .conftest import Pessoa


def _criar_conta(email: str, nome: str) -> int:
    usuario = db.session.scalar(select(Usuario).where(Usuario.email == email))
    conta = Conta(usuario=usuario, nome=nome, valor_centavos=10000, dia_vencimento=10,
                  categoria="moradia", inicio_mes="2026-01")
    projeto = Projeto(usuario=usuario, nome=f"Projeto de {nome}", meta_centavos=100000, prazo_mes="2027-01")
    db.session.add_all([conta, projeto])
    db.session.commit()
    return conta.id


# ---------- Cada um ve so o que e seu ----------

def test_cada_um_ve_so_as_proprias_contas(app, pessoa):
    outra = Pessoa(app, "bia@exemplo.com", "Bia Lima").cadastrar_completo()
    _criar_conta("ana@exemplo.com", "Luz da Ana")
    _criar_conta("bia@exemplo.com", "Luz da Bia")

    nomes_ana = [c["nome"] for c in pessoa.client.get("/api/contas").get_json()["contas"]]
    nomes_bia = [c["nome"] for c in outra.client.get("/api/contas").get_json()["contas"]]
    assert nomes_ana == ["Luz da Ana"]
    assert nomes_bia == ["Luz da Bia"]


def test_nao_da_para_ver_nem_excluir_conta_de_outra_pessoa(app, pessoa):
    Pessoa(app, "bia@exemplo.com", "Bia Lima").cadastrar_completo()
    id_da_bia = _criar_conta("bia@exemplo.com", "Luz da Bia")

    assert pessoa.client.get(f"/api/contas/{id_da_bia}").status_code == 404
    r = pessoa.client.delete(f"/api/contas/{id_da_bia}", headers={"X-CSRF-Token": pessoa.csrf})
    assert r.status_code == 404
    assert db.session.get(Conta, id_da_bia) is not None


def test_dono_consegue_excluir_conta_e_projeto(app, pessoa):
    conta_id = _criar_conta("ana@exemplo.com", "Luz da Ana")
    projeto_id = db.session.scalar(select(Projeto.id))
    h = {"X-CSRF-Token": pessoa.csrf}

    assert pessoa.client.delete(f"/api/contas/{conta_id}", headers=h).status_code == 200
    assert pessoa.client.delete(f"/api/projetos/{projeto_id}", headers=h).status_code == 200
    assert pessoa.client.get("/api/contas").get_json()["contas"] == []
    assert pessoa.client.get("/api/projetos").get_json()["projetos"] == []


def test_sem_login_nada_e_acessivel(client):
    for url in ("/api/contas", "/api/projetos", "/api/contas/1", "/api/auth/eu"):
        assert client.get(url).status_code == 401


# ---------- CSRF ----------

def test_acao_sem_token_csrf_e_recusada(app, pessoa):
    conta_id = _criar_conta("ana@exemplo.com", "Luz da Ana")
    assert pessoa.client.delete(f"/api/contas/{conta_id}").status_code == 403
    assert pessoa.client.delete(f"/api/contas/{conta_id}", headers={"X-CSRF-Token": "falso"}).status_code == 403
    assert db.session.get(Conta, conta_id) is not None


# ---------- Injecao e XSS ----------

def test_sql_injection_no_login_nao_funciona(app, pessoa):
    for email in ("' OR '1'='1", "ana@exemplo.com' --", "\" OR 1=1; DROP TABLE usuarios; --"):
        r = Pessoa(app, "x").post("/api/auth/login", {"email": email, "senha": "' OR '1'='1"})
        assert r.status_code == 401
    assert db.session.scalar(select(Usuario).where(Usuario.email == "ana@exemplo.com")) is not None


def test_script_no_nome_e_recusado(client):
    r = client.post("/api/auth/cadastro", json={
        "nome": "<script>alert(1)</script>", "email": "x@exemplo.com", "senha": "Cafe!Forte2026",
    })
    assert r.status_code == 422
    assert "nome" in r.get_json()["campos"]


def test_campos_extras_e_tipos_errados_sao_recusados(client):
    r = client.post("/api/auth/cadastro", json={
        "nome": "Ana", "email": "x@exemplo.com", "senha": "Cafe!Forte2026", "admin": True,
    })
    assert r.status_code == 422 and "admin" in r.get_json()["campos"]

    r = client.post("/api/auth/cadastro", json={"nome": 123, "email": "x@exemplo.com", "senha": "Cafe!Forte2026"})
    assert r.status_code == 422 and "nome" in r.get_json()["campos"]


def test_corpo_que_nao_e_json_e_recusado(client):
    r = client.post("/api/auth/login", data="email=a&senha=b", content_type="application/x-www-form-urlencoded")
    assert r.status_code == 415


def test_requisicao_gigante_e_recusada(client):
    r = client.post("/api/auth/login", json={"email": "a" * 100_000, "senha": "x"})
    assert r.status_code == 413


# ---------- Cabecalhos (CSP e outros) ----------

def test_cabecalhos_de_seguranca_em_toda_resposta(client):
    for url in ("/api/saude", "/api/contas", "/rota-que-nao-existe"):
        h = client.get(url).headers
        assert "default-src 'none'" in h["Content-Security-Policy"]
        assert "frame-ancestors 'none'" in h["Content-Security-Policy"]
        assert h["X-Content-Type-Options"] == "nosniff"
        assert h["X-Frame-Options"] == "DENY"
        assert h["Referrer-Policy"] == "no-referrer"


def test_erro_nao_vaza_detalhes_internos(client):
    r = client.get("/rota-que-nao-existe")
    assert r.status_code == 404
    assert r.get_json() == {"erro": "Não encontrado."}

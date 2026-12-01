"""Criar, editar, pagar e organizar: contas, mes, perfil, projetos, etapas e aportes."""

from datetime import date

import pytest

from .conftest import Pessoa

HOJE = date(2026, 11, 20)

CONTA = {
    "nome": "Condomínio", "valor_centavos": 39000, "dia_vencimento": 10,
    "categoria": "moradia", "inicio_mes": "2026-01",
}
PROJETO = {"nome": "Reserva", "meta_centavos": 600000, "prazo_mes": "2027-04"}


@pytest.fixture(autouse=True)
def hoje_fixo(app):
    app.config["HOJE_FIXO"] = HOJE


def enviar(pessoa: Pessoa, metodo: str, url: str, json=None):
    return pessoa.client.open(url, method=metodo, json=json, headers={"X-CSRF-Token": pessoa.csrf})


def nova_conta(pessoa, **mudancas) -> dict:
    r = enviar(pessoa, "POST", "/api/contas", {**CONTA, **mudancas})
    assert r.status_code == 201, r.get_json()
    return r.get_json()["conta"]


def novo_projeto(pessoa, **mudancas) -> dict:
    r = enviar(pessoa, "POST", "/api/projetos", {**PROJETO, **mudancas})
    assert r.status_code == 201, r.get_json()
    return r.get_json()["projeto"]


# ---------- Contas ----------

def test_criar_e_editar_conta(pessoa):
    conta = nova_conta(pessoa)
    assert conta["nome"] == "Condomínio" and conta["fim_mes"] is None and conta["ativo"] is True

    r = enviar(pessoa, "PATCH", f"/api/contas/{conta['id']}", {"valor_centavos": 41000, "observacao": "Reajuste"})
    assert r.status_code == 200
    editada = r.get_json()["conta"]
    assert editada["valor_centavos"] == 41000 and editada["observacao"] == "Reajuste"
    assert editada["nome"] == "Condomínio"  # o que nao foi enviado fica igual

    r = enviar(pessoa, "PATCH", f"/api/contas/{conta['id']}", {"observacao": None})
    assert r.get_json()["conta"]["observacao"] is None


@pytest.mark.parametrize("campo,valor", [
    ("valor_centavos", 0), ("valor_centavos", -100), ("valor_centavos", "390"),
    ("dia_vencimento", 32), ("dia_vencimento", 0), ("categoria", "viagem"),
    ("inicio_mes", "2026-13"), ("inicio_mes", "11/2026"), ("nome", ""), ("nome", "<b>x</b>"),
])
def test_conta_com_dado_invalido_e_recusada(pessoa, campo, valor):
    r = enviar(pessoa, "POST", "/api/contas", {**CONTA, campo: valor})
    assert r.status_code == 422
    assert campo in r.get_json()["campos"]


def test_conta_parcelada_precisa_de_fim_e_fim_depois_do_inicio(pessoa):
    r = enviar(pessoa, "POST", "/api/contas", {**CONTA, "parcelado": True})
    assert r.status_code == 422 and "fim_mes" in r.get_json()["campos"]
    r = enviar(pessoa, "POST", "/api/contas", {**CONTA, "fim_mes": "2025-12"})
    assert r.status_code == 422 and "fim_mes" in r.get_json()["campos"]


def test_editar_nao_aceita_null_em_campo_obrigatorio(pessoa):
    conta = nova_conta(pessoa)
    r = enviar(pessoa, "PATCH", f"/api/contas/{conta['id']}", {"nome": None})
    assert r.status_code == 422 and "nome" in r.get_json()["campos"]


# ---------- Mes, status e pagamentos ----------

def _status(pessoa, mes="2026-11") -> dict:
    dados = pessoa.client.get(f"/api/mes/{mes}").get_json()
    return {c["nome"]: c["status"] for c in dados["contas"]}


def test_status_de_cada_conta_no_mes(pessoa):
    # Hoje e 20/11/2026
    nova_conta(pessoa, nome="Venceu", dia_vencimento=10)
    nova_conta(pessoa, nome="Vence hoje", dia_vencimento=20)
    nova_conta(pessoa, nome="Vence em 3 dias", dia_vencimento=23)
    nova_conta(pessoa, nome="Longe", dia_vencimento=28)
    nova_conta(pessoa, nome="Holerite", dia_vencimento=5, desconto_folha=True)

    assert _status(pessoa) == {
        "Venceu": "vencida", "Vence hoje": "vence_em_breve", "Vence em 3 dias": "vence_em_breve",
        "Longe": "pendente", "Holerite": "folha",
    }
    assert set(_status(pessoa, "2026-12").values()) == {"pendente", "folha"}


def test_conta_so_aparece_entre_inicio_e_fim(pessoa):
    nova_conta(pessoa, nome="Parcelada", inicio_mes="2026-06", fim_mes="2026-11", parcelado=True)
    nova_conta(pessoa, nome="Pausada")
    pausada = [c for c in pessoa.client.get("/api/contas").get_json()["contas"] if c["nome"] == "Pausada"][0]
    enviar(pessoa, "PATCH", f"/api/contas/{pausada['id']}", {"ativo": False})

    assert list(_status(pessoa, "2026-05")) == []
    assert list(_status(pessoa, "2026-12")) == []
    novembro = pessoa.client.get("/api/mes/2026-11").get_json()["contas"]
    assert [c["nome"] for c in novembro] == ["Parcelada"]
    assert novembro[0]["parcela"] == {"numero": 6, "total": 6}


def test_dia_31_vira_ultimo_dia_do_mes(pessoa):
    nova_conta(pessoa, dia_vencimento=31)
    assert pessoa.client.get("/api/mes/2026-11").get_json()["contas"][0]["vencimento"] == "2026-11-30"
    assert pessoa.client.get("/api/mes/2027-02").get_json()["contas"][0]["vencimento"] == "2027-02-28"


def test_pagar_desfazer_e_resumo(pessoa):
    luz = nova_conta(pessoa, nome="Luz", valor_centavos=20000, dia_vencimento=10)
    nova_conta(pessoa, nome="Água", valor_centavos=10000, dia_vencimento=25)
    enviar(pessoa, "PATCH", "/api/perfil", {"renda_piso_centavos": 299000})

    r = enviar(pessoa, "POST", f"/api/contas/{luz['id']}/pagamentos", {"mes": "2026-11"})
    assert r.status_code == 201
    assert r.get_json()["pagamento"] == {"mes": "2026-11", "pago_em": "2026-11-20", "valor_pago_centavos": 20000}

    mes = pessoa.client.get("/api/mes/2026-11").get_json()
    assert _status(pessoa) == {"Luz": "pago", "Água": "pendente"}
    assert mes["resumo"] == {
        "total_centavos": 30000, "pago_centavos": 20000, "folha_centavos": 0, "falta_centavos": 10000,
        "renda_piso_centavos": 299000, "renda_extra_centavos": 0, "sobra_centavos": 269000,
        "qtd_pagas": 1, "qtd_total": 2, "qtd_atencao": 0,
    }

    # Pagar de novo no mesmo mes e recusado
    assert enviar(pessoa, "POST", f"/api/contas/{luz['id']}/pagamentos", {"mes": "2026-11"}).status_code == 409

    assert enviar(pessoa, "DELETE", f"/api/contas/{luz['id']}/pagamentos/2026-11").status_code == 200
    assert _status(pessoa)["Luz"] == "vencida"
    assert enviar(pessoa, "DELETE", f"/api/contas/{luz['id']}/pagamentos/2026-11").status_code == 404


def test_pagamento_com_data_e_valor_diferentes(pessoa):
    conta = nova_conta(pessoa)
    r = enviar(pessoa, "POST", f"/api/contas/{conta['id']}/pagamentos",
               {"mes": "2026-11", "pago_em": "2026-11-08", "valor_pago_centavos": 39550})
    assert r.get_json()["pagamento"]["pago_em"] == "2026-11-08"
    assert r.get_json()["pagamento"]["valor_pago_centavos"] == 39550

    r = enviar(pessoa, "POST", f"/api/contas/{conta['id']}/pagamentos", {"mes": "2026-10", "pago_em": "08/11/2026"})
    assert r.status_code == 422 and "pago_em" in r.get_json()["campos"]


def test_nao_paga_conta_fora_do_periodo(pessoa):
    conta = nova_conta(pessoa, inicio_mes="2026-06")
    r = enviar(pessoa, "POST", f"/api/contas/{conta['id']}/pagamentos", {"mes": "2026-05"})
    assert r.status_code == 422


def test_mes_invalido_na_url(pessoa):
    assert pessoa.client.get("/api/mes/2026-13").status_code == 400
    assert pessoa.client.get("/api/mes/abc").status_code == 400


def test_excluir_conta_apaga_pagamentos(pessoa):
    conta = nova_conta(pessoa)
    enviar(pessoa, "POST", f"/api/contas/{conta['id']}/pagamentos", {"mes": "2026-11"})
    assert enviar(pessoa, "DELETE", f"/api/contas/{conta['id']}").status_code == 200
    assert pessoa.client.get("/api/mes/2026-11").get_json()["contas"] == []


# ---------- Perfil ----------

def test_perfil(pessoa):
    r = enviar(pessoa, "PATCH", "/api/perfil", {"nome": "Ana S.", "renda_extra_centavos": 111000})
    assert r.status_code == 200
    perfil = pessoa.client.get("/api/perfil").get_json()["perfil"]
    assert perfil["nome"] == "Ana S." and perfil["renda_extra_centavos"] == 111000
    assert enviar(pessoa, "PATCH", "/api/perfil", {"renda_piso_centavos": -1}).status_code == 422
    assert enviar(pessoa, "PATCH", "/api/perfil", {"email": "outro@x.com"}).status_code == 422


# ---------- Projetos ----------

def test_criar_e_editar_projeto(pessoa):
    p = novo_projeto(pessoa)
    assert p["cor"] == "c1" and p["status"] == "ativo" and p["guardado_centavos"] == 0
    # De novembro/2026 a abril/2027 sao 6 meses: 6000 / 6 = 1000 por mes
    assert p["meses_restantes"] == 6 and p["por_mes_centavos"] == 100000

    r = enviar(pessoa, "PATCH", f"/api/projetos/{p['id']}", {"status": "pausado", "cor": "c3"})
    assert r.get_json()["projeto"]["status"] == "pausado"
    assert enviar(pessoa, "PATCH", f"/api/projetos/{p['id']}", {"status": "cancelado"}).status_code == 422


def test_aportes_atualizam_o_progresso(pessoa):
    p = novo_projeto(pessoa)
    r = enviar(pessoa, "POST", f"/api/projetos/{p['id']}/aportes", {"valor_centavos": 40000, "nota": "13o"})
    assert r.status_code == 201
    p = r.get_json()["projeto"]
    assert p["guardado_centavos"] == 40000 and p["falta_centavos"] == 560000 and p["percentual"] == 6
    assert p["aportes"][0]["data"] == "2026-11-20"

    r = enviar(pessoa, "POST", f"/api/projetos/{p['id']}/aportes", {"valor_centavos": 0})
    assert r.status_code == 422

    r = enviar(pessoa, "DELETE", f"/api/aportes/{p['aportes'][0]['id']}")
    assert r.get_json()["projeto"]["guardado_centavos"] == 0


def _quadro(projeto: dict) -> dict:
    quadro = {"a_fazer": [], "em_andamento": [], "concluida": []}
    for e in projeto["etapas"]:
        quadro[e["status"]].append(e["texto"])
    return quadro


def test_quadro_de_etapas(pessoa):
    p = novo_projeto(pessoa)
    for texto in ("Abrir conta", "Definir valor", "Guardar 13o"):
        r = enviar(pessoa, "POST", f"/api/projetos/{p['id']}/etapas", {"texto": texto})
    p = r.get_json()["projeto"]
    ids = {e["texto"]: e["id"] for e in p["etapas"]}
    assert _quadro(p)["a_fazer"] == ["Abrir conta", "Definir valor", "Guardar 13o"]

    # Arrastar "Guardar 13o" para o topo da mesma coluna
    p = enviar(pessoa, "PATCH", f"/api/etapas/{ids['Guardar 13o']}", {"posicao": 0}).get_json()["projeto"]
    assert _quadro(p)["a_fazer"] == ["Guardar 13o", "Abrir conta", "Definir valor"]

    # Mover "Abrir conta" para concluida
    p = enviar(pessoa, "PATCH", f"/api/etapas/{ids['Abrir conta']}", {"status": "concluida"}).get_json()["projeto"]
    assert _quadro(p) == {"a_fazer": ["Guardar 13o", "Definir valor"], "em_andamento": [], "concluida": ["Abrir conta"]}
    assert p["etapas_concluidas"] == 1 and p["etapas_total"] == 3
    assert [e["ordem"] for e in p["etapas"] if e["status"] == "a_fazer"] == [0, 1]

    # Renomear e excluir
    p = enviar(pessoa, "PATCH", f"/api/etapas/{ids['Definir valor']}", {"texto": "Definir R$ 6.000"}).get_json()["projeto"]
    assert "Definir R$ 6.000" in _quadro(p)["a_fazer"]
    p = enviar(pessoa, "DELETE", f"/api/etapas/{ids['Guardar 13o']}").get_json()["projeto"]
    assert _quadro(p)["a_fazer"] == ["Definir R$ 6.000"]
    assert p["etapas"][0]["ordem"] == 0


# ---------- Ninguem mexe no que e do outro ----------

def test_nao_da_para_mexer_em_nada_de_outra_pessoa(app, pessoa):
    bia = Pessoa(app, "bia@exemplo.com", "Bia Lima").cadastrar_completo()
    conta = nova_conta(pessoa)
    projeto = novo_projeto(pessoa)
    projeto = enviar(pessoa, "POST", f"/api/projetos/{projeto['id']}/etapas", {"texto": "Etapa"}).get_json()["projeto"]
    projeto = enviar(pessoa, "POST", f"/api/projetos/{projeto['id']}/aportes", {"valor_centavos": 100}).get_json()["projeto"]
    etapa_id, aporte_id = projeto["etapas"][0]["id"], projeto["aportes"][0]["id"]

    tentativas = [
        ("PATCH", f"/api/contas/{conta['id']}", {"valor_centavos": 1}),
        ("POST", f"/api/contas/{conta['id']}/pagamentos", {"mes": "2026-11"}),
        ("PATCH", f"/api/contas/{conta['id']}/pagamentos/2026-11", {"valor_pago_centavos": 1}),
        ("DELETE", f"/api/contas/{conta['id']}/pagamentos/2026-11", None),
        ("PATCH", f"/api/projetos/{projeto['id']}", {"nome": "Meu"}),
        ("POST", f"/api/projetos/{projeto['id']}/etapas", {"texto": "x"}),
        ("POST", f"/api/projetos/{projeto['id']}/aportes", {"valor_centavos": 1}),
        ("PATCH", f"/api/etapas/{etapa_id}", {"status": "concluida"}),
        ("DELETE", f"/api/etapas/{etapa_id}", None),
        ("DELETE", f"/api/aportes/{aporte_id}", None),
    ]
    for metodo, url, corpo in tentativas:
        assert enviar(bia, metodo, url, corpo).status_code == 404, (metodo, url)

    assert bia.client.get("/api/mes/2026-11").get_json()["contas"] == []
    # Tudo da Ana continua igual
    p = pessoa.client.get(f"/api/projetos/{projeto['id']}").get_json()["projeto"]
    assert p["nome"] == "Reserva" and len(p["etapas"]) == 1 and len(p["aportes"]) == 1


def test_criar_sem_csrf_e_recusado(pessoa):
    r = pessoa.client.post("/api/contas", json=CONTA)
    assert r.status_code == 403
    assert pessoa.client.get("/api/contas").get_json()["contas"] == []


def test_folha_nao_entra_no_falta_pagar(pessoa):
    nova_conta(pessoa, nome="Aluguel", valor_centavos=150000, dia_vencimento=25)
    nova_conta(pessoa, nome="Consignado", valor_centavos=58313, dia_vencimento=5, desconto_folha=True)

    resumo = pessoa.client.get("/api/mes/2026-11").get_json()["resumo"]
    assert resumo["total_centavos"] == 208313
    assert resumo["folha_centavos"] == 58313
    assert resumo["falta_centavos"] == 150000
    assert resumo["pago_centavos"] == 0


def test_pagar_com_outro_valor_e_corrigir_depois(pessoa):
    luz = nova_conta(pessoa, nome="Luz", valor_centavos=20000, dia_vencimento=10)

    r = enviar(pessoa, "POST", f"/api/contas/{luz['id']}/pagamentos", {"mes": "2026-11", "valor_pago_centavos": 21437})
    assert r.get_json()["pagamento"]["valor_pago_centavos"] == 21437

    r = enviar(pessoa, "PATCH", f"/api/contas/{luz['id']}/pagamentos/2026-11", {"valor_pago_centavos": 19990})
    assert r.status_code == 200
    assert r.get_json()["pagamento"] == {"mes": "2026-11", "pago_em": "2026-11-20", "valor_pago_centavos": 19990}
    assert pessoa.client.get("/api/mes/2026-11").get_json()["resumo"]["pago_centavos"] == 19990

    # Valor invalido, mes sem pagamento e conta de outra pessoa
    assert enviar(pessoa, "PATCH", f"/api/contas/{luz['id']}/pagamentos/2026-11", {"valor_pago_centavos": 0}).status_code == 422
    assert enviar(pessoa, "PATCH", f"/api/contas/{luz['id']}/pagamentos/2026-12", {"valor_pago_centavos": 100}).status_code == 404

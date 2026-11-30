from datetime import date

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.dados_exemplo import popular_exemplo
from app.extensoes import db
from app.modelos import Aporte, Conta, Etapa, Pagamento, Projeto, Usuario


def contar(modelo) -> int:
    return db.session.scalar(select(func.count()).select_from(modelo))


def test_dados_de_exemplo_criam_tudo(app):
    senhas = popular_exemplo()

    assert set(senhas) == {"thiago@exemplo.com", "esposa@exemplo.com"}
    assert contar(Usuario) == 2
    assert contar(Conta) == 11
    assert contar(Projeto) == 4
    assert contar(Etapa) == 12
    assert contar(Aporte) == 3


def test_cada_usuario_tem_as_proprias_contas(app):
    popular_exemplo()
    esposa = db.session.scalar(select(Usuario).where(Usuario.email == "esposa@exemplo.com"))

    assert sorted(c.nome for c in esposa.contas) == ["Condomínio (negociação)", "Luz", "Tenda pós-chaves"]


def test_senha_nunca_fica_em_texto(app):
    senhas = popular_exemplo()
    thiago = db.session.scalar(select(Usuario).where(Usuario.email == "thiago@exemplo.com"))

    assert thiago.senha_hash.startswith("$argon2id$")
    assert senhas["thiago@exemplo.com"] not in thiago.senha_hash


def test_novembro_tem_internet_e_luz_em_aberto(app):
    popular_exemplo()

    pagas = set(db.session.scalars(
        select(Conta.nome).join(Pagamento).where(Pagamento.mes == "2026-11")
    ))
    assert "Internet Vivo" not in pagas
    assert "Luz" not in pagas
    assert "Financiamento Caixa" in pagas


def test_dinheiro_fica_em_centavos(app):
    popular_exemplo()

    emprestimo = db.session.scalar(select(Conta).where(Conta.nome == "Empréstimo Nubank"))
    assert emprestimo.valor_centavos == 63143


def test_nao_deixa_pagar_a_mesma_conta_duas_vezes_no_mes(app):
    popular_exemplo()
    caixa = db.session.scalar(select(Conta).where(Conta.nome == "Financiamento Caixa"))

    db.session.add(Pagamento(conta=caixa, mes="2026-11", pago_em=date(2026, 11, 12), valor_pago_centavos=97700))
    with pytest.raises(IntegrityError):
        db.session.commit()


def test_apagar_conta_apaga_os_pagamentos_dela(app):
    popular_exemplo()
    caixa = db.session.scalar(select(Conta).where(Conta.nome == "Financiamento Caixa"))

    db.session.delete(caixa)
    db.session.commit()

    assert db.session.scalar(
        select(func.count()).select_from(Pagamento).where(Pagamento.conta_id == caixa.id)
    ) == 0

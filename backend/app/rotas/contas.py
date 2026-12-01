"""Contas fixas, o mes (pagamentos e resumo) e o perfil de renda.

    GET    /api/contas                          lista todas as contas
    POST   /api/contas                          cria
    GET    /api/contas/<id>                     ve uma
    PATCH  /api/contas/<id>                     edita (so os campos enviados)
    DELETE /api/contas/<id>                     exclui (com os pagamentos)

    GET    /api/mes/<AAAA-MM>                   contas do mes com status + resumo
    POST   /api/contas/<id>/pagamentos          marca como paga num mes
    PATCH  /api/contas/<id>/pagamentos/<mes>    corrige valor ou data do pagamento
    DELETE /api/contas/<id>/pagamentos/<mes>    desfaz o pagamento

    GET    /api/perfil                          nome, e-mail e renda
    PATCH  /api/perfil                          edita nome e renda
"""

from typing import Annotated, Literal

from flask import Blueprint, g
from pydantic import Field

from ..extensoes import db
from ..modelos import CATEGORIAS, Conta, Pagamento
from ..regras import aparece_no_mes, hoje, linhas_do_mes, resumo_do_mes
from ..seguranca.sessoes import exige_login
from ..seguranca.validacao import Data, Entrada, ErroApi, Mes, TextoLimpo, ler_json, mes_valido
from .comum import aplicar, do_usuario

bp = Blueprint("contas", __name__)

LIMITE_CENTAVOS = 100_000_000_00  # R$ 100 milhoes: barra valores absurdos

Nome = Annotated[TextoLimpo, Field(min_length=1, max_length=80)]
Valor = Annotated[int, Field(gt=0, le=LIMITE_CENTAVOS)]
Renda = Annotated[int, Field(ge=0, le=LIMITE_CENTAVOS)]
Dia = Annotated[int, Field(ge=1, le=31)]
Categoria = Literal[CATEGORIAS]  # type: ignore[valid-type]
Observacao = Annotated[TextoLimpo, Field(max_length=200)]


class ContaNova(Entrada):
    nome: Nome
    valor_centavos: Valor
    dia_vencimento: Dia
    categoria: Categoria
    inicio_mes: Mes
    fim_mes: Mes | None = None
    parcelado: bool = False
    desconto_folha: bool = False
    observacao: Observacao | None = None


class ContaEdicao(Entrada):
    # Tudo opcional: so muda o que for enviado. Enviar null so vale
    # para os campos que podem ficar vazios (fim_mes e observacao).
    nome: Nome = None
    valor_centavos: Valor = None
    dia_vencimento: Dia = None
    categoria: Categoria = None
    inicio_mes: Mes = None
    fim_mes: Mes | None = None
    parcelado: bool = None
    desconto_folha: bool = None
    observacao: Observacao | None = None
    ativo: bool = None


class PagamentoNovo(Entrada):
    mes: Mes
    pago_em: Data = None  # vazio = hoje
    valor_pago_centavos: Valor = None  # vazio = valor da conta


class PagamentoEdicao(Entrada):
    pago_em: Data = None
    valor_pago_centavos: Valor = None


class PerfilEdicao(Entrada):
    nome: Nome = None
    renda_piso_centavos: Renda = None
    renda_extra_centavos: Renda = None


def _conferir_conta(conta: Conta) -> None:
    campos = {}
    if conta.fim_mes and conta.fim_mes < conta.inicio_mes:
        campos["fim_mes"] = "O último mês não pode ser antes do primeiro."
    if conta.parcelado and not conta.fim_mes:
        campos["fim_mes"] = "Conta parcelada precisa do mês da última parcela."
    if campos:
        raise ErroApi(422, "Confira os campos destacados.", campos)


def conta_json(c: Conta) -> dict:
    return {
        "id": c.id, "nome": c.nome, "valor_centavos": c.valor_centavos,
        "dia_vencimento": c.dia_vencimento, "categoria": c.categoria,
        "inicio_mes": c.inicio_mes, "fim_mes": c.fim_mes, "parcelado": c.parcelado,
        "desconto_folha": c.desconto_folha, "observacao": c.observacao, "ativo": c.ativo,
    }


def pagamento_json(p: Pagamento | None) -> dict | None:
    if p is None:
        return None
    return {"mes": p.mes, "pago_em": p.pago_em.isoformat(), "valor_pago_centavos": p.valor_pago_centavos}


# ---------- Contas ----------

@bp.get("/contas")
@exige_login()
def listar_contas():
    contas = sorted(g.usuario.contas, key=lambda c: (c.dia_vencimento, c.nome.lower()))
    return {"contas": [conta_json(c) for c in contas]}


@bp.post("/contas")
@exige_login()
def criar_conta():
    dados = ler_json(ContaNova)
    conta = Conta(usuario=g.usuario, **dados.model_dump())
    _conferir_conta(conta)
    db.session.add(conta)
    db.session.commit()
    return {"conta": conta_json(conta)}, 201


@bp.get("/contas/<int:conta_id>")
@exige_login()
def ver_conta(conta_id: int):
    return {"conta": conta_json(do_usuario(Conta, conta_id))}


@bp.patch("/contas/<int:conta_id>")
@exige_login()
def editar_conta(conta_id: int):
    conta = do_usuario(Conta, conta_id)
    aplicar(conta, ler_json(ContaEdicao).model_dump(exclude_unset=True))
    _conferir_conta(conta)
    db.session.commit()
    return {"conta": conta_json(conta)}


@bp.delete("/contas/<int:conta_id>")
@exige_login()
def excluir_conta(conta_id: int):
    db.session.delete(do_usuario(Conta, conta_id))
    db.session.commit()
    return {"ok": True}


# ---------- Mes e pagamentos ----------

@bp.get("/mes/<mes>")
@exige_login()
def ver_mes(mes: str):
    try:
        mes_valido(mes)
    except ValueError as e:
        raise ErroApi(400, str(e)) from None
    linhas = linhas_do_mes(g.usuario, mes)
    return {
        "mes": mes,
        "contas": [
            {
                **conta_json(l["conta"]),
                "vencimento": l["vencimento"].isoformat(),
                "status": l["status"],
                "pagamento": pagamento_json(l["pagamento"]),
                "parcela": l["parcela"],
            }
            for l in linhas
        ],
        "resumo": resumo_do_mes(g.usuario, linhas),
    }


@bp.post("/contas/<int:conta_id>/pagamentos")
@exige_login()
def pagar(conta_id: int):
    conta = do_usuario(Conta, conta_id)
    dados = ler_json(PagamentoNovo)
    if not aparece_no_mes(conta, dados.mes):
        raise ErroApi(422, "Essa conta não aparece nesse mês.", {"mes": "Fora do período da conta."})
    if any(p.mes == dados.mes for p in conta.pagamentos):
        raise ErroApi(409, "Essa conta já está paga nesse mês.")
    pagamento = Pagamento(
        mes=dados.mes,
        pago_em=dados.pago_em or hoje(),
        valor_pago_centavos=dados.valor_pago_centavos or conta.valor_centavos,
    )
    conta.pagamentos.append(pagamento)
    db.session.commit()
    return {"pagamento": pagamento_json(pagamento)}, 201


@bp.patch("/contas/<int:conta_id>/pagamentos/<mes>")
@exige_login()
def editar_pagamento(conta_id: int, mes: str):
    """Contas variam (luz, agua): corrige o valor pago ou a data."""
    conta = do_usuario(Conta, conta_id)
    pagamento = next((p for p in conta.pagamentos if p.mes == mes), None)
    if pagamento is None:
        raise ErroApi(404, "Não há pagamento dessa conta nesse mês.")
    aplicar(pagamento, ler_json(PagamentoEdicao).model_dump(exclude_unset=True))
    db.session.commit()
    return {"pagamento": pagamento_json(pagamento)}


@bp.delete("/contas/<int:conta_id>/pagamentos/<mes>")
@exige_login()
def desfazer_pagamento(conta_id: int, mes: str):
    conta = do_usuario(Conta, conta_id)
    pagamento = next((p for p in conta.pagamentos if p.mes == mes), None)
    if pagamento is None:
        raise ErroApi(404, "Não há pagamento dessa conta nesse mês.")
    conta.pagamentos.remove(pagamento)
    db.session.commit()
    return {"ok": True}


# ---------- Perfil ----------

def perfil_json() -> dict:
    u = g.usuario
    return {
        "nome": u.nome, "email": u.email,
        "renda_piso_centavos": u.renda_piso_centavos, "renda_extra_centavos": u.renda_extra_centavos,
    }


@bp.get("/perfil")
@exige_login()
def ver_perfil():
    return {"perfil": perfil_json()}


@bp.patch("/perfil")
@exige_login()
def editar_perfil():
    aplicar(g.usuario, ler_json(PerfilEdicao).model_dump(exclude_unset=True))
    db.session.commit()
    return {"perfil": perfil_json()}

"""Cadastro, login, dois fatores e logout.

Fluxo do primeiro acesso:
    POST /api/auth/cadastro          nome, e-mail e senha forte
    POST /api/auth/2fa/configurar    devolve o QR code para o app autenticador
    POST /api/auth/2fa/ativar        confere o 1o codigo e entrega os codigos de recuperacao

Fluxo dos proximos acessos:
    POST /api/auth/login             e-mail e senha
    POST /api/auth/2fa/verificar     codigo do app (ou um codigo de recuperacao)

    GET  /api/auth/eu                quem esta logado
    POST /api/auth/logout            sai deste aparelho
"""

from typing import Annotated

from flask import Blueprint, g, jsonify
from pydantic import Field
from sqlalchemy import select

from ..extensoes import db
from ..modelos import Usuario
from ..seguranca import dois_fatores as dfa
from ..seguranca.senhas import HASH_FALSO, conferir_senha, gerar_hash, precisa_novo_hash, problemas_da_senha
from ..seguranca.sessoes import (
    apagar_cookie, criar_sessao, erro_bloqueado, exige_login, gravar_cookie,
    segundos_de_bloqueio, registrar_falha, registrar_sucesso,
)
from ..seguranca.validacao import Email, Entrada, ErroApi, TextoLimpo, ler_json

bp = Blueprint("auth", __name__)

MSG_LOGIN_INVALIDO = "E-mail ou senha incorretos."
MSG_CODIGO_INVALIDO = "Código incorreto ou expirado. Confira o app e tente de novo."


class CadastroEntrada(Entrada):
    nome: Annotated[TextoLimpo, Field(min_length=1, max_length=80)]
    email: Annotated[Email, Field(max_length=254)]
    senha: Annotated[str, Field(max_length=128)]


class LoginEntrada(Entrada):
    email: Annotated[str, Field(max_length=254)]
    senha: Annotated[str, Field(max_length=128)]


class CodigoEntrada(Entrada):
    codigo: Annotated[str, Field(min_length=1, max_length=20)]


def usuario_json(u: Usuario) -> dict:
    return {"id": u.id, "nome": u.nome, "email": u.email, "dois_fatores_ativo": u.totp_ativo}


def _entrar_de_vez(usuario: Usuario, status: int = 200, **extra):
    """Troca a sessao parcial por uma completa (novo token: evita sequestro de sessao)."""
    db.session.delete(g.sessao)
    registrar_sucesso(usuario)
    sessao, token = criar_sessao(usuario, completa=True)
    db.session.commit()
    resposta = jsonify({"usuario": usuario_json(usuario), "csrf": sessao.csrf_token, **extra})
    gravar_cookie(resposta, token, completa=True)
    return resposta, status


@bp.post("/cadastro")
def cadastro():
    dados = ler_json(CadastroEntrada)
    problemas = problemas_da_senha(dados.senha, dados.email, dados.nome)
    if problemas:
        raise ErroApi(422, "A senha precisa ser mais forte.", {"senha": " ".join(problemas)}, regras=problemas)
    if db.session.scalar(select(Usuario.id).where(Usuario.email == dados.email)):
        raise ErroApi(409, "Este e-mail já tem cadastro.", {"email": "Este e-mail já tem cadastro."})

    usuario = Usuario(nome=dados.nome, email=dados.email, senha_hash=gerar_hash(dados.senha))
    db.session.add(usuario)
    sessao, token = criar_sessao(usuario, completa=False)
    db.session.commit()

    resposta = jsonify({"usuario": usuario_json(usuario), "etapa": "configurar_2fa", "csrf": sessao.csrf_token})
    gravar_cookie(resposta, token, completa=False)
    return resposta, 201


@bp.post("/login")
def login():
    dados = ler_json(LoginEntrada)
    email = dados.email.strip().lower()
    usuario = db.session.scalar(select(Usuario).where(Usuario.email == email))

    if usuario is None:
        conferir_senha(HASH_FALSO, dados.senha)  # gasta o mesmo tempo de um login real
        raise ErroApi(401, MSG_LOGIN_INVALIDO)
    if segundos := segundos_de_bloqueio(usuario):
        raise erro_bloqueado(segundos)
    if not conferir_senha(usuario.senha_hash, dados.senha):
        registrar_falha(usuario)
        if segundos := segundos_de_bloqueio(usuario):
            raise erro_bloqueado(segundos)
        raise ErroApi(401, MSG_LOGIN_INVALIDO)

    if precisa_novo_hash(usuario.senha_hash):
        usuario.senha_hash = gerar_hash(dados.senha)
    sessao, token = criar_sessao(usuario, completa=False)
    db.session.commit()

    etapa = "2fa" if usuario.totp_ativo else "configurar_2fa"
    resposta = jsonify({"etapa": etapa, "csrf": sessao.csrf_token})
    gravar_cookie(resposta, token, completa=False)
    return resposta


@bp.post("/2fa/configurar")
@exige_login(parcial=True)
def configurar_2fa():
    usuario = g.usuario
    if usuario.totp_ativo:
        raise ErroApi(409, "A verificação em duas etapas já está ativa.")
    usuario.totp_segredo = dfa.novo_segredo()
    usuario.totp_ultimo_passo = None
    db.session.commit()
    link = dfa.link_para_app(usuario.totp_segredo, usuario.email)
    return {"segredo": usuario.totp_segredo, "link": link, "qr_svg": dfa.qr_code_svg(link)}


@bp.post("/2fa/ativar")
@exige_login(parcial=True)
def ativar_2fa():
    usuario = g.usuario
    dados = ler_json(CodigoEntrada)
    if usuario.totp_ativo:
        raise ErroApi(409, "A verificação em duas etapas já está ativa.")
    if not usuario.totp_segredo:
        raise ErroApi(400, "Gere o QR code antes de ativar.", etapa="configurar_2fa")
    if segundos := segundos_de_bloqueio(usuario):
        raise erro_bloqueado(segundos)
    if not dfa.conferir_codigo_app(usuario, dados.codigo):
        registrar_falha(usuario)
        raise ErroApi(400, MSG_CODIGO_INVALIDO, {"codigo": MSG_CODIGO_INVALIDO})

    usuario.totp_ativo = True
    codigos = dfa.gerar_codigos_recuperacao(usuario)
    return _entrar_de_vez(usuario, codigos_recuperacao=codigos)


@bp.post("/2fa/verificar")
@exige_login(parcial=True)
def verificar_2fa():
    usuario = g.usuario
    dados = ler_json(CodigoEntrada)
    if not usuario.totp_ativo:
        raise ErroApi(400, "Configure a verificação em duas etapas primeiro.", etapa="configurar_2fa")
    if segundos := segundos_de_bloqueio(usuario):
        raise erro_bloqueado(segundos)

    usou_recuperacao = False
    if not dfa.conferir_codigo_app(usuario, dados.codigo):
        usou_recuperacao = dfa.usar_codigo_recuperacao(usuario, dados.codigo)
        if not usou_recuperacao:
            registrar_falha(usuario)
            if segundos := segundos_de_bloqueio(usuario):
                raise erro_bloqueado(segundos)
            raise ErroApi(400, MSG_CODIGO_INVALIDO, {"codigo": MSG_CODIGO_INVALIDO})

    extra = {"codigos_restantes": dfa.codigos_restantes(usuario)} if usou_recuperacao else {}
    return _entrar_de_vez(usuario, **extra)


@bp.get("/eu")
@exige_login()
def eu():
    return {"usuario": usuario_json(g.usuario), "csrf": g.sessao.csrf_token}


@bp.post("/logout")
@exige_login(parcial=True)
def logout():
    db.session.delete(g.sessao)
    db.session.commit()
    resposta = jsonify({"ok": True})
    apagar_cookie(resposta)
    return resposta

"""Sessoes de login e controle de acesso.

Como funciona:
1. Ao entrar, o servidor gera um token aleatorio e manda num cookie
   HttpOnly (JavaScript nao consegue ler, o que protege contra roubo por XSS)
   e SameSite=Strict (o navegador nao envia o cookie a partir de outros sites).
2. No banco fica so o hash do token. Se o banco vazar, as sessoes nao vazam.
3. Toda requisicao que MUDA dados precisa do cabecalho X-CSRF-Token, que o
   frontend recebe no login. Outro site nao tem como saber esse valor.
4. A sessao so da acesso aos dados depois do segundo fator (2FA).
5. Muitas tentativas erradas bloqueiam a conta por alguns segundos.
"""

import hashlib
import math
import secrets
from datetime import datetime, timedelta
from functools import wraps

from flask import current_app, g, request
from sqlalchemy import select

from ..extensoes import db
from ..modelos import Sessao, Usuario
from .validacao import ErroApi

COOKIE = "emdia_sessao"
DURACAO_SESSAO = timedelta(days=14)  # renovada a cada uso
DURACAO_PARCIAL = timedelta(minutes=10)  # tempo para digitar o codigo do 2FA
MAX_TENTATIVAS = 5
TEMPO_BLOQUEIO = timedelta(seconds=45)
_METODOS_QUE_MUDAM = {"POST", "PUT", "PATCH", "DELETE"}


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


# ---------- Bloqueio por tentativas ----------

def segundos_de_bloqueio(usuario: Usuario) -> int:
    """0 se a conta esta liberada; senao, quantos segundos faltam."""
    if usuario.bloqueado_ate and usuario.bloqueado_ate > datetime.now():
        segundos = (usuario.bloqueado_ate - datetime.now()).total_seconds()
        return max(1, math.ceil(segundos))
    return 0


def registrar_falha(usuario: Usuario) -> None:
    usuario.tentativas_falhas += 1
    if usuario.tentativas_falhas >= MAX_TENTATIVAS:
        usuario.bloqueado_ate = datetime.now() + TEMPO_BLOQUEIO
        usuario.tentativas_falhas = 0
        usuario.sessoes.clear()  # derruba logins pela metade
    db.session.commit()


def registrar_sucesso(usuario: Usuario) -> None:
    usuario.tentativas_falhas = 0
    usuario.bloqueado_ate = None
    usuario.ultimo_login_em = datetime.now()


def erro_bloqueado(segundos: int) -> ErroApi:
    return ErroApi(429, f"Muitas tentativas erradas. Tente de novo em {segundos} s.")


# ---------- Sessoes ----------

def criar_sessao(usuario: Usuario, completa: bool) -> tuple[Sessao, str]:
    """Cria a sessao e devolve (sessao, token). O token vai so para o cookie."""
    token = secrets.token_urlsafe(32)
    sessao = Sessao(
        usuario=usuario,
        token_hash=_hash_token(token),
        csrf_token=secrets.token_urlsafe(32),
        dois_fatores_ok=completa,
        expira_em=datetime.now() + (DURACAO_SESSAO if completa else DURACAO_PARCIAL),
        agente=(request.user_agent.string or "")[:200],
    )
    db.session.add(sessao)
    return sessao, token


def gravar_cookie(resposta, token: str, completa: bool) -> None:
    duracao = DURACAO_SESSAO if completa else DURACAO_PARCIAL
    resposta.set_cookie(
        COOKIE, token,
        max_age=int(duracao.total_seconds()),
        httponly=True,
        secure=current_app.config["COOKIE_SEGURO"],
        samesite="Strict",
        path="/api",
    )


def apagar_cookie(resposta) -> None:
    resposta.delete_cookie(COOKIE, path="/api", samesite="Strict",
                           secure=current_app.config["COOKIE_SEGURO"], httponly=True)


def sessao_atual() -> Sessao | None:
    token = request.cookies.get(COOKIE)
    if not token or len(token) > 100:
        return None
    sessao = db.session.scalar(select(Sessao).where(Sessao.token_hash == _hash_token(token)))
    if sessao is None:
        return None
    if sessao.expira_em <= datetime.now():
        db.session.delete(sessao)
        db.session.commit()
        return None
    return sessao


def exige_login(parcial: bool = False):
    """Protege uma rota.

    parcial=False: precisa estar 100% logado (senha + 2FA). Padrao.
    parcial=True: basta ter passado pela senha (usado nas telas do 2FA).
    """

    def decorador(funcao):
        @wraps(funcao)
        def protegida(*args, **kwargs):
            sessao = sessao_atual()
            if sessao is None:
                raise ErroApi(401, "Faça login para continuar.", etapa="login")
            if not sessao.dois_fatores_ok and not parcial:
                raise ErroApi(401, "Confirme o código de dois fatores.", etapa="2fa")
            if request.method in _METODOS_QUE_MUDAM:
                enviado = request.headers.get("X-CSRF-Token", "")
                if not secrets.compare_digest(enviado, sessao.csrf_token):
                    raise ErroApi(403, "Sessão inválida. Recarregue a página e tente de novo.")
            agora = datetime.now()
            sessao.ultimo_uso_em = agora
            if sessao.dois_fatores_ok:
                sessao.expira_em = agora + DURACAO_SESSAO
            db.session.commit()
            g.sessao = sessao
            g.usuario = sessao.usuario
            return funcao(*args, **kwargs)

        return protegida

    return decorador

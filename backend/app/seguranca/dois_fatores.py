"""Autenticacao de dois fatores (2FA) com app autenticador.

Funciona com Google Authenticator, Microsoft Authenticator, Authy etc.
O app gera um codigo de 6 digitos que muda a cada 30 segundos (TOTP).
Para nao ficar trancado fora se perder o celular, a pessoa recebe codigos
de recuperacao de uso unico.
"""

import hashlib
import io
import re
import secrets
import time
from datetime import datetime

import pyotp
import qrcode
import qrcode.image.svg

from ..modelos import CodigoRecuperacao, Usuario

EMISSOR = "Em Dia"
QTD_CODIGOS_RECUPERACAO = 8
_ALFABETO_RECUPERACAO = "abcdefghjkmnpqrstuvwxyz23456789"  # sem letras/numeros parecidos


def novo_segredo() -> str:
    return pyotp.random_base32()


def link_para_app(segredo: str, email: str) -> str:
    """Link otpauth:// que o app autenticador entende (vai dentro do QR code)."""
    return pyotp.TOTP(segredo).provisioning_uri(name=email, issuer_name=EMISSOR)


def qr_code_svg(texto: str) -> str:
    imagem = qrcode.make(texto, image_factory=qrcode.image.svg.SvgPathImage, box_size=8, border=2)
    saida = io.BytesIO()
    imagem.save(saida)
    return saida.getvalue().decode()


def conferir_codigo_app(usuario: Usuario, codigo: str) -> bool:
    """Confere o codigo de 6 digitos. Aceita o codigo anterior e o seguinte
    (relogio do celular um pouco fora) e nunca aceita o mesmo codigo duas vezes."""
    codigo = re.sub(r"\s", "", codigo or "")
    if not usuario.totp_segredo or not re.fullmatch(r"\d{6}", codigo):
        return False
    totp = pyotp.TOTP(usuario.totp_segredo)
    passo_atual = int(time.time()) // totp.interval
    ultimo_usado = usuario.totp_ultimo_passo if usuario.totp_ultimo_passo is not None else -1
    for passo in (passo_atual - 1, passo_atual, passo_atual + 1):
        if passo <= ultimo_usado:
            continue
        if secrets.compare_digest(totp.at(passo * totp.interval), codigo):
            usuario.totp_ultimo_passo = passo
            return True
    return False


def _hash_codigo(codigo: str) -> str:
    normalizado = re.sub(r"[\s-]", "", codigo.lower())
    return hashlib.sha256(normalizado.encode()).hexdigest()


def gerar_codigos_recuperacao(usuario: Usuario) -> list[str]:
    """Cria novos codigos (apaga os antigos). Os codigos so aparecem UMA vez."""
    usuario.codigos_recuperacao.clear()
    codigos = []
    for _ in range(QTD_CODIGOS_RECUPERACAO):
        bruto = "".join(secrets.choice(_ALFABETO_RECUPERACAO) for _ in range(10))
        codigo = f"{bruto[:5]}-{bruto[5:]}"
        codigos.append(codigo)
        usuario.codigos_recuperacao.append(CodigoRecuperacao(codigo_hash=_hash_codigo(codigo)))
    return codigos


def usar_codigo_recuperacao(usuario: Usuario, codigo: str) -> bool:
    alvo = _hash_codigo(codigo or "")
    for item in usuario.codigos_recuperacao:
        if item.usado_em is None and secrets.compare_digest(item.codigo_hash, alvo):
            item.usado_em = datetime.now()
            return True
    return False


def codigos_restantes(usuario: Usuario) -> int:
    return sum(1 for c in usuario.codigos_recuperacao if c.usado_em is None)

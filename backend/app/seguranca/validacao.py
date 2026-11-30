"""Validacao e limpeza de tudo o que chega do navegador.

Defesas contra ataques comuns:
- SQL Injection: o app nunca monta SQL juntando texto. Todas as consultas
  passam pelo SQLAlchemy, que envia os valores separados do comando
  (consultas parametrizadas). Um e-mail como  ' OR 1=1 --  vira so texto.
- XSS: a API responde apenas JSON, campos de texto recusam < > e
  caracteres de controle, e o React escapa tudo o que mostra na tela.
- Campos inesperados sao recusados, todo texto tem tamanho maximo e o
  corpo da requisicao e limitado (MAX_CONTENT_LENGTH).
"""

import re
import unicodedata
from datetime import date
from typing import Annotated, Any, TypeVar

from flask import request
from pydantic import AfterValidator, BaseModel, ConfigDict, ValidationError

_PROIBIDOS = re.compile(r"[<>\x00-\x1f\x7f]")
_EMAIL = re.compile(r"^[^@\s<>\"']+@[^@\s<>\"']+\.[a-z]{2,}$")
_MES = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")


class ErroApi(Exception):
    """Erro que vira uma resposta JSON clara para o usuario."""

    def __init__(self, status: int, mensagem: str, campos: dict[str, str] | None = None, **extra: Any):
        super().__init__(mensagem)
        self.status = status
        self.mensagem = mensagem
        self.campos = campos or {}
        self.extra = extra

    def como_json(self) -> dict:
        dados = {"erro": self.mensagem, **self.extra}
        if self.campos:
            dados["campos"] = self.campos
        return dados


def _texto_limpo(valor: str) -> str:
    valor = unicodedata.normalize("NFC", valor).strip()
    if _PROIBIDOS.search(valor):
        raise ValueError("Não use os caracteres < > nem quebras de linha.")
    return valor


def _email_valido(valor: str) -> str:
    valor = valor.strip().lower()
    if not _EMAIL.fullmatch(valor):
        raise ValueError("Informe um e-mail válido, como nome@exemplo.com.")
    return valor


def mes_valido(valor: str) -> str:
    """Mes no formato AAAA-MM, entre 2000 e 2100."""
    achado = _MES.fullmatch(valor)
    if not achado or not 2000 <= int(achado.group(1)) <= 2100:
        raise ValueError("Informe o mês no formato AAAA-MM, como 2026-11.")
    return valor


def _data_valida(valor: str) -> date:
    try:
        data = date.fromisoformat(valor)
    except ValueError:
        raise ValueError("Informe a data no formato AAAA-MM-DD, como 2026-11-30.") from None
    if not 2000 <= data.year <= 2100:
        raise ValueError("Informe uma data entre 2000 e 2100.")
    return data


TextoLimpo = Annotated[str, AfterValidator(_texto_limpo)]
Mes = Annotated[str, AfterValidator(mes_valido)]
Data = Annotated[str, AfterValidator(_data_valida)]  # chega texto, sai date
Email = Annotated[str, AfterValidator(_email_valido)]


class Entrada(BaseModel):
    """Base de todo formulario: recusa campos a mais e textos gigantes."""

    model_config = ConfigDict(extra="forbid", str_max_length=500, strict=True)


M = TypeVar("M", bound=Entrada)

_MENSAGENS = {
    "missing": "Campo obrigatório.",
    "extra_forbidden": "Campo não permitido.",
    "string_type": "Envie um texto.",
    "int_type": "Envie um número inteiro.",
    "bool_type": "Envie verdadeiro ou falso.",
}


def _traduzir(erro: dict) -> str:
    tipo, ctx = erro["type"], erro.get("ctx", {})
    if tipo == "value_error":
        return str(ctx.get("error", "Valor inválido."))
    if tipo == "greater_than":
        return "Informe um valor maior que zero." if ctx.get("gt") == 0 else f"Use um valor maior que {ctx.get('gt')}."
    if tipo == "greater_than_equal":
        return "O valor não pode ser negativo." if ctx.get("ge") == 0 else f"Use um valor a partir de {ctx.get('ge')}."
    if tipo == "less_than_equal":
        return f"Use um valor até {ctx.get('le')}."
    if tipo == "literal_error":
        return f"Escolha uma das opções: {ctx.get('expected')}."
    if tipo == "string_too_long":
        return f"Use no máximo {ctx.get('max_length')} caracteres."
    if tipo == "string_too_short":
        return "Campo obrigatório." if ctx.get("min_length") == 1 else f"Use pelo menos {ctx.get('min_length')} caracteres."
    return _MENSAGENS.get(tipo, "Valor inválido.")


def ler_json(modelo: type[M]) -> M:
    """Le o corpo JSON da requisicao e valida com o `modelo`."""
    if not request.is_json:
        raise ErroApi(415, "Envie os dados em formato JSON.")
    dados = request.get_json(silent=True)
    if not isinstance(dados, dict):
        raise ErroApi(400, "Os dados enviados não são um JSON válido.")
    try:
        return modelo.model_validate(dados)
    except ValidationError as e:
        campos = {}
        for erro in e.errors():
            campo = ".".join(str(p) for p in erro["loc"]) or "geral"
            campos.setdefault(campo, _traduzir(erro))
        raise ErroApi(422, "Confira os campos destacados.", campos) from None

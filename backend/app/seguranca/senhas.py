"""Senhas: regras de senha forte e hash com Argon2id.

O hash e uma "impressao digital" de mao unica: da para conferir se a senha
digitada bate, mas nao da para voltar do hash para a senha. Argon2id e o
algoritmo recomendado hoje (vencedor da Password Hashing Competition) e
gasta memoria de proposito, o que torna ataques de forca bruta caros.
"""

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

_hasher = PasswordHasher()  # Argon2id com os parametros recomendados pela biblioteca

SENHA_MIN = 10
SENHA_MAX = 128

# Pedacos que tornam uma senha facil de adivinhar.
_TRECHOS_FRACOS = (
    "senha", "password", "123456", "654321", "qwerty", "abcdef", "abc123",
    "111111", "000000", "emdia", "admin", "brasil", "iloveyou",
)

# Hash usado quando o e-mail nao existe, para o login demorar o mesmo tempo
# nos dois casos (assim ninguem descobre quais e-mails tem cadastro).
HASH_FALSO = _hasher.hash("senha-que-nao-pertence-a-ninguem")


def problemas_da_senha(senha: str, email: str = "", nome: str = "") -> list[str]:
    """Lista o que falta para a senha ser forte. Lista vazia = senha aceita."""
    problemas = []
    if len(senha) < SENHA_MIN:
        problemas.append(f"Use pelo menos {SENHA_MIN} caracteres.")
    if len(senha) > SENHA_MAX:
        problemas.append(f"Use no máximo {SENHA_MAX} caracteres.")
    if not any(c.islower() for c in senha):
        problemas.append("Inclua uma letra minúscula.")
    if not any(c.isupper() for c in senha):
        problemas.append("Inclua uma letra maiúscula.")
    if not any(c.isdigit() for c in senha):
        problemas.append("Inclua um número.")
    if all(c.isalnum() for c in senha):
        problemas.append("Inclua um símbolo, como ! @ # $ %.")

    minuscula = senha.lower()
    if any(trecho in minuscula for trecho in _TRECHOS_FRACOS):
        problemas.append("Evite palavras e sequências fáceis, como 'senha' ou '123456'.")
    pessoais = [email.split("@")[0].lower(), *nome.lower().split()]
    if any(len(p) >= 3 and p in minuscula for p in pessoais):
        problemas.append("Não use seu nome ou seu e-mail na senha.")
    return problemas


def gerar_hash(senha: str) -> str:
    return _hasher.hash(senha)


def conferir_senha(senha_hash: str, senha: str) -> bool:
    try:
        return _hasher.verify(senha_hash, senha)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def precisa_novo_hash(senha_hash: str) -> bool:
    """True quando os parametros do Argon2 ficaram mais fortes desde o cadastro."""
    return _hasher.check_needs_rehash(senha_hash)

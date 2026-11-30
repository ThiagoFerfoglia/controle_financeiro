"""Tabelas do banco de dados.

Cada classe aqui vira uma tabela no SQLite. Regras gerais:

- Cada usuario e dono dos proprios dados. Contas e projetos tem `usuario_id`
  e TODA consulta filtra por ele: ninguem ve o que e do outro.
- Dinheiro e guardado em CENTAVOS, como numero inteiro (R$ 390,00 = 39000).
- Mes e guardado como texto "AAAA-MM" (ex.: "2026-11").
- Nao existe status "pendente" gravado: uma conta esta pendente no mes quando
  NAO ha linha em `pagamentos` para ela naquele mes.
- Senhas, tokens de sessao e codigos de recuperacao NUNCA sao guardados
  como texto: so o hash deles.

Mapa das ligacoes:

    usuarios 1--N contas
    usuarios 1--N projetos
    usuarios 1--N sessoes
    usuarios 1--N codigos_recuperacao
    contas   1--N pagamentos (no maximo 1 pagamento por conta por mes)
    projetos 1--N etapas
    projetos 1--N aportes
"""

from datetime import date, datetime

from sqlalchemy import CheckConstraint, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .extensoes import db

CATEGORIAS = ("moradia", "educacao", "cartao", "dividas", "servicos", "consumo")
STATUS_PROJETO = ("ativo", "pausado", "concluido")
STATUS_ETAPA = ("a_fazer", "em_andamento", "concluida")
CORES = ("c1", "c2", "c3", "c4", "c5", "c6")


class Usuario(db.Model):
    """Uma pessoa com login. Cada uma cuida so das proprias contas."""

    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(80))
    email: Mapped[str] = mapped_column(String(254), unique=True)  # sempre minusculo
    senha_hash: Mapped[str] = mapped_column(String(255))  # Argon2id

    # Autenticacao de dois fatores (app autenticador, codigo de 6 digitos)
    totp_segredo: Mapped[str | None] = mapped_column(String(64))
    totp_ativo: Mapped[bool] = mapped_column(default=False)
    totp_ultimo_passo: Mapped[int | None]  # impede reusar o mesmo codigo

    # Protecao contra tentativa e erro de senha
    tentativas_falhas: Mapped[int] = mapped_column(default=0)
    bloqueado_ate: Mapped[datetime | None]

    renda_piso_centavos: Mapped[int] = mapped_column(default=0)  # renda garantida
    renda_extra_centavos: Mapped[int] = mapped_column(default=0)  # media de hora extra
    criado_em: Mapped[datetime] = mapped_column(default=datetime.now)
    ultimo_login_em: Mapped[datetime | None]

    contas: Mapped[list["Conta"]] = relationship(back_populates="usuario", cascade="all, delete-orphan")
    projetos: Mapped[list["Projeto"]] = relationship(back_populates="usuario", cascade="all, delete-orphan")
    sessoes: Mapped[list["Sessao"]] = relationship(back_populates="usuario", cascade="all, delete-orphan")
    codigos_recuperacao: Mapped[list["CodigoRecuperacao"]] = relationship(
        back_populates="usuario", cascade="all, delete-orphan"
    )


class Sessao(db.Model):
    """Login ativo em um aparelho. O navegador guarda o token num cookie
    protegido; o banco guarda so o hash do token."""

    __tablename__ = "sessoes"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    csrf_token: Mapped[str] = mapped_column(String(64))
    dois_fatores_ok: Mapped[bool] = mapped_column(default=False)  # passou do 2FA?
    criada_em: Mapped[datetime] = mapped_column(default=datetime.now)
    expira_em: Mapped[datetime]
    ultimo_uso_em: Mapped[datetime] = mapped_column(default=datetime.now)
    agente: Mapped[str | None] = mapped_column(String(200))  # navegador/aparelho

    usuario: Mapped[Usuario] = relationship(back_populates="sessoes")


class CodigoRecuperacao(db.Model):
    """Codigo de uso unico para entrar se perder o celular do 2FA."""

    __tablename__ = "codigos_recuperacao"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"))
    codigo_hash: Mapped[str] = mapped_column(String(64))
    usado_em: Mapped[datetime | None]

    usuario: Mapped[Usuario] = relationship(back_populates="codigos_recuperacao")


class Conta(db.Model):
    """Conta recorrente (todo mes), com ou sem data para acabar."""

    __tablename__ = "contas"
    __table_args__ = (
        CheckConstraint("valor_centavos > 0", name="valor_positivo"),
        CheckConstraint("dia_vencimento BETWEEN 1 AND 31", name="dia_valido"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), index=True)
    nome: Mapped[str] = mapped_column(String(80))
    valor_centavos: Mapped[int]
    dia_vencimento: Mapped[int]
    categoria: Mapped[str] = mapped_column(String(20))
    inicio_mes: Mapped[str] = mapped_column(String(7))  # primeiro mes em que aparece
    fim_mes: Mapped[str | None] = mapped_column(String(7))  # ultimo mes; vazio = sem fim
    parcelado: Mapped[bool] = mapped_column(default=False)
    desconto_folha: Mapped[bool] = mapped_column(default=False)
    observacao: Mapped[str | None] = mapped_column(String(200))
    ativo: Mapped[bool] = mapped_column(default=True)
    criado_em: Mapped[datetime] = mapped_column(default=datetime.now)

    usuario: Mapped[Usuario] = relationship(back_populates="contas")
    pagamentos: Mapped[list["Pagamento"]] = relationship(back_populates="conta", cascade="all, delete-orphan")


class Pagamento(db.Model):
    """Registro de que uma conta foi paga em um mes."""

    __tablename__ = "pagamentos"
    __table_args__ = (UniqueConstraint("conta_id", "mes", name="uq_pagamentos_conta_mes"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    conta_id: Mapped[int] = mapped_column(ForeignKey("contas.id", ondelete="CASCADE"))
    mes: Mapped[str] = mapped_column(String(7))
    pago_em: Mapped[date]
    valor_pago_centavos: Mapped[int]
    criado_em: Mapped[datetime] = mapped_column(default=datetime.now)

    conta: Mapped[Conta] = relationship(back_populates="pagamentos")


class Projeto(db.Model):
    """Projeto de pagamento: reserva, quitar divida, compra a vista..."""

    __tablename__ = "projetos"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), index=True)
    nome: Mapped[str] = mapped_column(String(80))
    descricao: Mapped[str | None] = mapped_column(String(300))
    meta_centavos: Mapped[int]
    prazo_mes: Mapped[str] = mapped_column(String(7))
    cor: Mapped[str] = mapped_column(String(4), default="c1")
    status: Mapped[str] = mapped_column(String(12), default="ativo")
    criado_em: Mapped[datetime] = mapped_column(default=datetime.now)

    usuario: Mapped[Usuario] = relationship(back_populates="projetos")
    etapas: Mapped[list["Etapa"]] = relationship(
        back_populates="projeto", cascade="all, delete-orphan", order_by="Etapa.ordem"
    )
    aportes: Mapped[list["Aporte"]] = relationship(
        back_populates="projeto", cascade="all, delete-orphan", order_by="Aporte.data"
    )


class Etapa(db.Model):
    """Cartao do quadro de etapas de um projeto."""

    __tablename__ = "etapas"

    id: Mapped[int] = mapped_column(primary_key=True)
    projeto_id: Mapped[int] = mapped_column(ForeignKey("projetos.id", ondelete="CASCADE"))
    texto: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(14), default="a_fazer")
    ordem: Mapped[int] = mapped_column(default=0)

    projeto: Mapped[Projeto] = relationship(back_populates="etapas")


class Aporte(db.Model):
    """Valor guardado num projeto (ex.: 1a parcela do 13o na Reserva)."""

    __tablename__ = "aportes"

    id: Mapped[int] = mapped_column(primary_key=True)
    projeto_id: Mapped[int] = mapped_column(ForeignKey("projetos.id", ondelete="CASCADE"))
    valor_centavos: Mapped[int]
    data: Mapped[date]
    nota: Mapped[str | None] = mapped_column(String(200))

    projeto: Mapped[Projeto] = relationship(back_populates="aportes")

"""Tabelas do banco de dados.

Cada classe aqui vira uma tabela no SQLite. Regras gerais:

- Dinheiro e guardado em CENTAVOS, como numero inteiro (R$ 390,00 = 39000).
  Numero com virgula (float) acumula erro de arredondamento; centavos nao.
- Mes e guardado como texto "AAAA-MM" (ex.: "2026-11").
- Nao existe status "pendente" gravado: uma conta esta pendente no mes quando
  NAO ha linha em `pagamentos` para ela naquele mes. Vencida, vence em breve
  e pendente sao calculados pela data de hoje.

Mapa das ligacoes:

    casas 1--N usuarios
    casas 1--N contas      (cada conta tem um responsavel: usuarios.id)
    contas 1--N pagamentos (no maximo 1 pagamento por conta por mes)
    casas 1--N projetos
    projetos 1--N etapas
    projetos 1--N aportes  (valores guardados no projeto)
"""

from datetime import date, datetime

from sqlalchemy import CheckConstraint, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .extensoes import db

CATEGORIAS = ("moradia", "educacao", "cartao", "dividas", "servicos", "consumo")
STATUS_PROJETO = ("ativo", "pausado", "concluido")
STATUS_ETAPA = ("a_fazer", "em_andamento", "concluida")
CORES = ("c1", "c2", "c3", "c4", "c5", "c6")


class Casa(db.Model):
    """O lar do casal. Agrupa os usuarios e tudo o que eles controlam juntos."""

    __tablename__ = "casas"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(80))
    criado_em: Mapped[datetime] = mapped_column(default=datetime.now)

    usuarios: Mapped[list["Usuario"]] = relationship(back_populates="casa")
    contas: Mapped[list["Conta"]] = relationship(back_populates="casa")
    projetos: Mapped[list["Projeto"]] = relationship(back_populates="casa")


class Usuario(db.Model):
    """Uma pessoa com login. A renda fica aqui para calcular a sobra do mes."""

    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    casa_id: Mapped[int] = mapped_column(ForeignKey("casas.id"))
    nome: Mapped[str] = mapped_column(String(80))
    email: Mapped[str] = mapped_column(String(120), unique=True)
    senha_hash: Mapped[str | None] = mapped_column(String(255))  # preenchido na etapa do login
    renda_piso_centavos: Mapped[int] = mapped_column(default=0)  # renda garantida, sem hora extra
    renda_extra_centavos: Mapped[int] = mapped_column(default=0)  # media de hora extra (bonus)
    criado_em: Mapped[datetime] = mapped_column(default=datetime.now)

    casa: Mapped[Casa] = relationship(back_populates="usuarios")
    contas: Mapped[list["Conta"]] = relationship(back_populates="responsavel")


class Conta(db.Model):
    """Conta recorrente (todo mes), com ou sem data para acabar."""

    __tablename__ = "contas"
    __table_args__ = (
        CheckConstraint("valor_centavos > 0", name="valor_positivo"),
        CheckConstraint("dia_vencimento BETWEEN 1 AND 31", name="dia_valido"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    casa_id: Mapped[int] = mapped_column(ForeignKey("casas.id"))
    responsavel_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))  # quem paga
    nome: Mapped[str] = mapped_column(String(80))
    valor_centavos: Mapped[int]
    dia_vencimento: Mapped[int]
    categoria: Mapped[str] = mapped_column(String(20))
    inicio_mes: Mapped[str] = mapped_column(String(7))  # primeiro mes em que aparece
    fim_mes: Mapped[str | None] = mapped_column(String(7))  # ultimo mes; vazio = sem fim
    parcelado: Mapped[bool] = mapped_column(default=False)  # mostra "Parcela 3 de 10"
    desconto_folha: Mapped[bool] = mapped_column(default=False)  # sai direto do salario
    observacao: Mapped[str | None] = mapped_column(String(200))
    ativo: Mapped[bool] = mapped_column(default=True)
    criado_em: Mapped[datetime] = mapped_column(default=datetime.now)

    casa: Mapped[Casa] = relationship(back_populates="contas")
    responsavel: Mapped[Usuario] = relationship(back_populates="contas")
    pagamentos: Mapped[list["Pagamento"]] = relationship(
        back_populates="conta", cascade="all, delete-orphan"
    )


class Pagamento(db.Model):
    """Registro de que uma conta foi paga em um mes."""

    __tablename__ = "pagamentos"
    __table_args__ = (UniqueConstraint("conta_id", "mes", name="uq_pagamentos_conta_mes"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    conta_id: Mapped[int] = mapped_column(ForeignKey("contas.id", ondelete="CASCADE"))
    mes: Mapped[str] = mapped_column(String(7))  # "2026-11"
    pago_em: Mapped[date]
    valor_pago_centavos: Mapped[int]  # pode diferir do valor da conta (juros, desconto)
    criado_em: Mapped[datetime] = mapped_column(default=datetime.now)

    conta: Mapped[Conta] = relationship(back_populates="pagamentos")


class Projeto(db.Model):
    """Projeto de pagamento: reserva, quitar divida, compra a vista..."""

    __tablename__ = "projetos"

    id: Mapped[int] = mapped_column(primary_key=True)
    casa_id: Mapped[int] = mapped_column(ForeignKey("casas.id"))
    nome: Mapped[str] = mapped_column(String(80))
    descricao: Mapped[str | None] = mapped_column(String(300))
    meta_centavos: Mapped[int]
    prazo_mes: Mapped[str] = mapped_column(String(7))
    cor: Mapped[str] = mapped_column(String(4), default="c1")
    status: Mapped[str] = mapped_column(String(12), default="ativo")
    criado_em: Mapped[datetime] = mapped_column(default=datetime.now)

    casa: Mapped[Casa] = relationship(back_populates="projetos")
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

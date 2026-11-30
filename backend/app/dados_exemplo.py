"""Dados de exemplo, os mesmos do prototipo aprovado.

Servem para ver o app funcionando antes de cadastrar tudo de verdade.
Valores marcados com (exemplo) foram inventados e devem ser corrigidos.
"""

import secrets
from datetime import date

from .extensoes import db
from .modelos import Aporte, Conta, Etapa, Pagamento, Projeto, Usuario
from .seguranca.senhas import gerar_hash


def reais(valor: float) -> int:
    """Converte reais para centavos: reais(390.00) -> 39000."""
    return round(valor * 100)


def _proximo_mes(mes: str) -> str:
    ano, m = map(int, mes.split("-"))
    ano, m = (ano + 1, 1) if m == 12 else (ano, m + 1)
    return f"{ano}-{m:02d}"


def _vencimento(conta: Conta, mes: str) -> date:
    ano, m = map(int, mes.split("-"))
    ultimo_dia = (date(ano + (m == 12), m % 12 + 1, 1) - date(ano, m, 1)).days
    return date(ano, m, min(conta.dia_vencimento, ultimo_dia))


def _ativa(conta: Conta, mes: str) -> bool:
    return conta.inicio_mes <= mes and (conta.fim_mes is None or mes <= conta.fim_mes)


def _senha_aleatoria() -> str:
    # Forte por construcao: letras, numeros e simbolo, 16 caracteres.
    return f"Ex{secrets.token_urlsafe(10)}#7"


def popular_exemplo() -> dict[str, str]:
    """Cria 2 usuarios de exemplo, cada um com as proprias contas.

    Devolve {email: senha}. As senhas sao aleatorias e so aparecem aqui;
    o 2FA e configurado no primeiro login.
    """
    senhas = {"thiago@exemplo.com": _senha_aleatoria(), "esposa@exemplo.com": _senha_aleatoria()}
    voce = Usuario(
        nome="Thiago", email="thiago@exemplo.com", senha_hash=gerar_hash(senhas["thiago@exemplo.com"]),
        renda_piso_centavos=reais(2990), renda_extra_centavos=reais(1110),
    )
    esposa = Usuario(
        nome="Esposa", email="esposa@exemplo.com", senha_hash=gerar_hash(senhas["esposa@exemplo.com"]),
        renda_piso_centavos=reais(1640),
    )

    def conta(nome, valor, dia, categoria, quem, inicio, fim=None, **extra):
        return Conta(
            usuario=quem, nome=nome, valor_centavos=reais(valor),
            dia_vencimento=dia, categoria=categoria, inicio_mes=inicio, fim_mes=fim, **extra,
        )

    contas = [
        conta("Condomínio", 390, 10, "moradia", voce, "2026-01"),
        conta("Faculdade Uninove", 320, 10, "educacao", voce, "2026-01",
              observacao="Dia do vencimento (exemplo)"),
        conta("Financiamento Caixa", 977, 12, "moradia", voce, "2026-01"),
        conta("Cartão Nubank", 150, 14, "cartao", voce, "2026-01",
              observacao="Inclui academia R$ 89,90"),
        conta("Empréstimo Nubank", 631.43, 18, "dividas", voce, "2026-11", "2027-01", parcelado=True),
        conta("Celular (Amazon)", 293.50, 14, "cartao", voce, "2026-12", "2027-09", parcelado=True),
        conta("Consignado meutudo", 583.13, 5, "dividas", voce, "2026-12", "2027-11",
              parcelado=True, desconto_folha=True),
        conta("Internet Vivo", 170, 30, "servicos", voce, "2026-01"),
        conta("Tenda pós-chaves", 593, 26, "moradia", esposa, "2025-01", "2032-12"),
        conta("Condomínio (negociação)", 350, 15, "moradia", esposa, "2026-06", "2026-11", parcelado=True),
        conta("Luz", 130, 22, "consumo", esposa, "2026-01"),
    ]
    db.session.add_all([voce, esposa, *contas])

    # Pagamentos de julho a novembro de 2026, pagos no dia do vencimento.
    # Em novembro ficam em aberto a Internet e a Luz (para mostrar os status).
    mes = "2026-07"
    while mes <= "2026-11":
        for c in contas:
            if not _ativa(c, mes) or c.desconto_folha:
                continue
            if mes == "2026-11" and c.nome in ("Internet Vivo", "Luz"):
                continue
            db.session.add(Pagamento(
                conta=c, mes=mes, pago_em=_vencimento(c, mes), valor_pago_centavos=c.valor_centavos,
            ))
        mes = _proximo_mes(mes)

    def projeto(nome, descricao, meta, prazo, cor, status, etapas, aportes=()):
        p = Projeto(
            usuario=voce, nome=nome, descricao=descricao, meta_centavos=reais(meta),
            prazo_mes=prazo, cor=cor, status=status,
        )
        p.etapas = [Etapa(texto=t, status=s, ordem=i) for i, (t, s) in enumerate(etapas)]
        p.aportes = [Aporte(valor_centavos=reais(v), data=d, nota=n) for v, d, n in aportes]
        return p

    db.session.add_all([
        projeto(
            "Reserva de emergência", "Prioridade número 1. Nunca mais zerar a conta.",
            6000, "2027-06", "c1", "ativo",  # meta (exemplo)
            [
                ("Abrir uma caixinha separada da conta corrente", "concluida"),
                ("Guardar a 1ª parcela do 13º no dia que cair (30/11)", "em_andamento"),
                ("Guardar a 2ª parcela do 13º (20/12)", "a_fazer"),
                ("Definir quanto da hora extra vai todo mês", "a_fazer"),
            ],
            [(400, date(2026, 11, 6), "Sobra do pagamento do dia 5 (exemplo)")],
        ),
        projeto(
            "Quitar empréstimo Nubank",
            "Quitação antecipada por cerca de R$ 1.500. Economiza uns R$ 394 de juros.",
            1500, "2026-12", "c3", "ativo",
            [
                ("Consultar o valor de quitação no app", "concluida"),
                ("Separar o valor da hora extra de dezembro", "em_andamento"),
                ("Quitar e conferir se as parcelas sumiram", "a_fazer"),
            ],
        ),
        projeto(
            "Mesa de trabalho", "Adiada para não empilhar parcela. Compra à vista mais pra frente.",
            700, "2027-03", "c4", "pausado",  # meta (exemplo)
            [
                ("Medir o espaço e pesquisar modelos", "a_fazer"),
                ("Juntar o valor para pagar à vista", "a_fazer"),
            ],
        ),
        projeto(
            "Pintura do apartamento", "Paga à vista, sem parcelar.",
            1800, "2026-10", "c2", "concluido",  # valor (exemplo)
            [
                ("Orçar tinta e mão de obra", "concluida"),
                ("Juntar o valor", "concluida"),
                ("Pagar à vista", "concluida"),
            ],
            [
                (900, date(2026, 9, 5), "Hora extra de agosto"),
                (900, date(2026, 10, 5), "Hora extra de setembro"),
            ],
        ),
    ])
    db.session.commit()
    return senhas

"""Regras do dinheiro: status de cada conta no mes, resumo e projetos.

Fica separado das rotas para poder ser testado sozinho e reaproveitado
(relatorios, lembretes). As mesmas regras do prototipo aprovado:

    pago            ha pagamento registrado no mes
    folha           desconto em folha (sai do salario, nao precisa marcar)
    vencida         passou do dia de vencimento
    vence_em_breve  vence em ate 3 dias (inclui hoje)
    pendente        o resto
"""

import calendar
from datetime import date

from flask import current_app

from .modelos import Conta, Pagamento, Projeto, Usuario

DIAS_VENCE_EM_BREVE = 3


def hoje() -> date:
    """Data de hoje. Os testes podem fixar com app.config["HOJE_FIXO"]."""
    return current_app.config.get("HOJE_FIXO") or date.today()


def mes_de(data: date) -> str:
    return f"{data.year:04d}-{data.month:02d}"


def meses_entre(inicio: str, fim: str) -> int:
    """Quantos meses de `inicio` ate `fim` (2026-01 -> 2026-03 = 2)."""
    a, b = int(inicio[:4]) * 12 + int(inicio[5:]), int(fim[:4]) * 12 + int(fim[5:])
    return b - a


def aparece_no_mes(conta: Conta, mes: str) -> bool:
    return conta.ativo and conta.inicio_mes <= mes and (conta.fim_mes is None or mes <= conta.fim_mes)


def vencimento(conta: Conta, mes: str) -> date:
    """Dia do vencimento naquele mes. Dia 31 em novembro vira dia 30."""
    ano, m = int(mes[:4]), int(mes[5:])
    return date(ano, m, min(conta.dia_vencimento, calendar.monthrange(ano, m)[1]))


def status_no_mes(conta: Conta, mes: str, pagamento: Pagamento | None, dia_de_hoje: date) -> str:
    if pagamento:
        return "pago"
    if conta.desconto_folha:
        return "folha"
    dias = (vencimento(conta, mes) - dia_de_hoje).days
    if dias < 0:
        return "vencida"
    if dias <= DIAS_VENCE_EM_BREVE:
        return "vence_em_breve"
    return "pendente"


def parcela(conta: Conta, mes: str) -> dict | None:
    """Ex.: {"numero": 6, "total": 6} para contas parceladas."""
    if not conta.parcelado or not conta.fim_mes:
        return None
    return {"numero": meses_entre(conta.inicio_mes, mes) + 1, "total": meses_entre(conta.inicio_mes, conta.fim_mes) + 1}


def linhas_do_mes(usuario: Usuario, mes: str) -> list[dict]:
    """Cada conta que aparece no mes, com vencimento, status e pagamento."""
    dia_de_hoje = hoje()
    linhas = []
    for conta in usuario.contas:
        if not aparece_no_mes(conta, mes):
            continue
        pagamento = next((p for p in conta.pagamentos if p.mes == mes), None)
        linhas.append({
            "conta": conta,
            "vencimento": vencimento(conta, mes),
            "status": status_no_mes(conta, mes, pagamento, dia_de_hoje),
            "pagamento": pagamento,
            "parcela": parcela(conta, mes),
        })
    linhas.sort(key=lambda l: (l["vencimento"], l["conta"].nome.lower()))
    return linhas


def resumo_do_mes(usuario: Usuario, linhas: list[dict]) -> dict:
    total = sum(l["conta"].valor_centavos for l in linhas)
    pagas = [l for l in linhas if l["pagamento"]]
    # Desconto em folha sai do salario sozinho: nao entra no "falta pagar"
    folha = [l for l in linhas if l["status"] == "folha"]
    abertas = [l for l in linhas if l["status"] in ("vencida", "vence_em_breve", "pendente")]
    return {
        "total_centavos": total,
        "pago_centavos": sum(l["pagamento"].valor_pago_centavos for l in pagas),
        "folha_centavos": sum(l["conta"].valor_centavos for l in folha),
        "falta_centavos": sum(l["conta"].valor_centavos for l in abertas),
        "renda_piso_centavos": usuario.renda_piso_centavos,
        "renda_extra_centavos": usuario.renda_extra_centavos,
        "sobra_centavos": usuario.renda_piso_centavos - total,
        "qtd_pagas": len(pagas),
        "qtd_total": len(linhas),
        "qtd_atencao": sum(1 for l in linhas if l["status"] in ("vencida", "vence_em_breve")),
    }


def numeros_do_projeto(projeto: Projeto) -> dict:
    """Quanto ja foi guardado, quanto falta e quanto guardar por mes."""
    guardado = sum(a.valor_centavos for a in projeto.aportes)
    falta = max(0, projeto.meta_centavos - guardado)
    meses = meses_entre(mes_de(hoje()), projeto.prazo_mes) + 1
    return {
        "guardado_centavos": guardado,
        "falta_centavos": falta,
        "percentual": min(100, guardado * 100 // projeto.meta_centavos) if projeto.meta_centavos else 0,
        "meses_restantes": max(0, meses),
        "por_mes_centavos": -(-falta // meses) if meses > 0 and falta > 0 else 0,  # arredonda para cima
        "etapas_concluidas": sum(1 for e in projeto.etapas if e.status == "concluida"),
        "etapas_total": len(projeto.etapas),
    }

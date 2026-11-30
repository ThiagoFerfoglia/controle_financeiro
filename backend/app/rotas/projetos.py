"""Projetos de pagamento, com quadro de etapas e aportes.

    GET    /api/projetos                    lista
    POST   /api/projetos                    cria
    GET    /api/projetos/<id>               ve um (com etapas e aportes)
    PATCH  /api/projetos/<id>               edita
    DELETE /api/projetos/<id>               exclui (com etapas e aportes)

    POST   /api/projetos/<id>/etapas        nova etapa (vai para o fim da coluna)
    PATCH  /api/etapas/<id>                 edita texto, ou move de coluna/posicao
    DELETE /api/etapas/<id>                 exclui

    POST   /api/projetos/<id>/aportes       guarda um valor no projeto
    DELETE /api/aportes/<id>                exclui o aporte

Toda alteracao em etapa ou aporte devolve o projeto inteiro atualizado,
para a tela redesenhar o quadro e a barra de progresso de uma vez.
"""

from typing import Annotated, Literal

from flask import Blueprint, g
from pydantic import Field
from sqlalchemy import select

from ..extensoes import db
from ..modelos import CORES, STATUS_ETAPA, STATUS_PROJETO, Aporte, Etapa, Projeto
from ..regras import hoje, numeros_do_projeto
from ..seguranca.sessoes import exige_login
from ..seguranca.validacao import Data, Entrada, ErroApi, Mes, TextoLimpo, ler_json
from .comum import aplicar, do_usuario

bp = Blueprint("projetos", __name__)

LIMITE_CENTAVOS = 100_000_000_00
MAX_ETAPAS = 200
MAX_APORTES = 1000

Nome = Annotated[TextoLimpo, Field(min_length=1, max_length=80)]
Descricao = Annotated[TextoLimpo, Field(max_length=300)]
Valor = Annotated[int, Field(gt=0, le=LIMITE_CENTAVOS)]
Cor = Literal[CORES]  # type: ignore[valid-type]
StatusProjeto = Literal[STATUS_PROJETO]  # type: ignore[valid-type]
StatusEtapa = Literal[STATUS_ETAPA]  # type: ignore[valid-type]
TextoEtapa = Annotated[TextoLimpo, Field(min_length=1, max_length=200)]
Nota = Annotated[TextoLimpo, Field(max_length=200)]


class ProjetoNovo(Entrada):
    nome: Nome
    descricao: Descricao | None = None
    meta_centavos: Valor
    prazo_mes: Mes
    cor: Cor = "c1"
    status: StatusProjeto = "ativo"


class ProjetoEdicao(Entrada):
    nome: Nome = None
    descricao: Descricao | None = None
    meta_centavos: Valor = None
    prazo_mes: Mes = None
    cor: Cor = None
    status: StatusProjeto = None


class EtapaNova(Entrada):
    texto: TextoEtapa
    status: StatusEtapa = "a_fazer"


class EtapaEdicao(Entrada):
    texto: TextoEtapa = None
    status: StatusEtapa = None  # coluna de destino
    posicao: Annotated[int, Field(ge=0, le=MAX_ETAPAS)] = None  # 0 = topo da coluna


class AporteNovo(Entrada):
    valor_centavos: Valor
    data: Data = None  # vazio = hoje
    nota: Nota | None = None


def _ordem_do_quadro(e: Etapa) -> tuple:
    return (STATUS_ETAPA.index(e.status), e.ordem, e.id or 0)


def projeto_json(p: Projeto) -> dict:
    return {
        "id": p.id, "nome": p.nome, "descricao": p.descricao, "meta_centavos": p.meta_centavos,
        "prazo_mes": p.prazo_mes, "cor": p.cor, "status": p.status,
        **numeros_do_projeto(p),
        "etapas": [
            {"id": e.id, "texto": e.texto, "status": e.status, "ordem": e.ordem}
            for e in sorted(p.etapas, key=_ordem_do_quadro)
        ],
        "aportes": [
            {"id": a.id, "valor_centavos": a.valor_centavos, "data": a.data.isoformat(), "nota": a.nota}
            for a in sorted(p.aportes, key=lambda a: (a.data, a.id or 0), reverse=True)
        ],
    }


def _do_usuario_por_projeto(modelo, registro_id: int):
    """Etapa e aporte nao tem usuario_id: o dono e o dono do projeto."""
    registro = db.session.scalar(
        select(modelo).join(Projeto).where(modelo.id == registro_id, Projeto.usuario_id == g.usuario.id)
    )
    if registro is None:
        raise ErroApi(404, "Não encontrado.")
    return registro


def _coluna(projeto: Projeto, status: str, sem: Etapa | None = None) -> list[Etapa]:
    return sorted((e for e in projeto.etapas if e.status == status and e is not sem), key=lambda e: (e.ordem, e.id or 0))


def _renumerar(etapas: list[Etapa]) -> None:
    for i, e in enumerate(etapas):
        e.ordem = i


# ---------- Projetos ----------

@bp.get("/projetos")
@exige_login()
def listar_projetos():
    projetos = sorted(g.usuario.projetos, key=lambda p: (p.criado_em, p.id))
    return {"projetos": [projeto_json(p) for p in projetos]}


@bp.post("/projetos")
@exige_login()
def criar_projeto():
    projeto = Projeto(usuario=g.usuario, **ler_json(ProjetoNovo).model_dump())
    db.session.add(projeto)
    db.session.commit()
    return {"projeto": projeto_json(projeto)}, 201


@bp.get("/projetos/<int:projeto_id>")
@exige_login()
def ver_projeto(projeto_id: int):
    return {"projeto": projeto_json(do_usuario(Projeto, projeto_id))}


@bp.patch("/projetos/<int:projeto_id>")
@exige_login()
def editar_projeto(projeto_id: int):
    projeto = do_usuario(Projeto, projeto_id)
    aplicar(projeto, ler_json(ProjetoEdicao).model_dump(exclude_unset=True))
    db.session.commit()
    return {"projeto": projeto_json(projeto)}


@bp.delete("/projetos/<int:projeto_id>")
@exige_login()
def excluir_projeto(projeto_id: int):
    db.session.delete(do_usuario(Projeto, projeto_id))
    db.session.commit()
    return {"ok": True}


# ---------- Etapas (quadro) ----------

@bp.post("/projetos/<int:projeto_id>/etapas")
@exige_login()
def criar_etapa(projeto_id: int):
    projeto = do_usuario(Projeto, projeto_id)
    dados = ler_json(EtapaNova)
    if len(projeto.etapas) >= MAX_ETAPAS:
        raise ErroApi(422, f"Um projeto pode ter no máximo {MAX_ETAPAS} etapas.")
    projeto.etapas.append(Etapa(texto=dados.texto, status=dados.status, ordem=len(_coluna(projeto, dados.status))))
    db.session.commit()
    return {"projeto": projeto_json(projeto)}, 201


@bp.patch("/etapas/<int:etapa_id>")
@exige_login()
def editar_etapa(etapa_id: int):
    etapa = _do_usuario_por_projeto(Etapa, etapa_id)
    projeto = etapa.projeto
    dados = ler_json(EtapaEdicao).model_dump(exclude_unset=True)

    if "texto" in dados:
        etapa.texto = dados["texto"]

    if "status" in dados or "posicao" in dados:
        origem, destino = etapa.status, dados.get("status") or etapa.status
        coluna = _coluna(projeto, destino, sem=etapa)
        posicao = min(dados.get("posicao", len(coluna)), len(coluna))
        coluna.insert(posicao, etapa)
        etapa.status = destino
        _renumerar(coluna)
        if origem != destino:
            _renumerar(_coluna(projeto, origem))

    db.session.commit()
    return {"projeto": projeto_json(projeto)}


@bp.delete("/etapas/<int:etapa_id>")
@exige_login()
def excluir_etapa(etapa_id: int):
    etapa = _do_usuario_por_projeto(Etapa, etapa_id)
    projeto, status = etapa.projeto, etapa.status
    projeto.etapas.remove(etapa)
    _renumerar(_coluna(projeto, status))
    db.session.commit()
    return {"projeto": projeto_json(projeto)}


# ---------- Aportes ----------

@bp.post("/projetos/<int:projeto_id>/aportes")
@exige_login()
def criar_aporte(projeto_id: int):
    projeto = do_usuario(Projeto, projeto_id)
    dados = ler_json(AporteNovo)
    if len(projeto.aportes) >= MAX_APORTES:
        raise ErroApi(422, f"Um projeto pode ter no máximo {MAX_APORTES} aportes.")
    projeto.aportes.append(Aporte(valor_centavos=dados.valor_centavos, data=dados.data or hoje(), nota=dados.nota))
    db.session.commit()
    return {"projeto": projeto_json(projeto)}, 201


@bp.delete("/aportes/<int:aporte_id>")
@exige_login()
def excluir_aporte(aporte_id: int):
    aporte = _do_usuario_por_projeto(Aporte, aporte_id)
    projeto = aporte.projeto
    projeto.aportes.remove(aporte)
    db.session.commit()
    return {"projeto": projeto_json(projeto)}

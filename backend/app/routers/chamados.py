"""
Router da Central de Serviços (passo svc-1; COBIT DSS02/APO09; ITIL 4).

  POST /chamados        todos os perfis: incidente, requisição ou dúvida (o `lgpd` vem do priv-8)
  GET  /chamados        gestor vê todos; rh vê os próprios e os `lgpd`; operador vê os próprios
  GET  /chamados/{id}   mesma regra; sem permissão → 404 (não revela que o chamado existe)
  PUT  /chamados/{id}   trata: gestor (qualquer) e rh (só `lgpd`)

Chamado `lgpd` não é resolvido aqui: ele fecha quando o pedido do titular é encerrado em
PUT /privacidade/solicitacoes/{id} (única fonte da verdade do atendimento ao titular).
"""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Query as ConsultaSQL
from sqlalchemy.orm import Session

from ..auth import usuario_atual
from ..database import get_db
from ..models import Chamado, PerfilUsuario, StatusChamado, TipoChamado, Usuario
from ..models.chamados import STATUS_CHAMADO_ENCERRADOS
from ..schemas.chamados import ChamadoAtualizar, ChamadoCriar, ChamadoSaida
from ..services.chamados import calcular_prazo, dentro_do_sla, numero_chamado

router = APIRouter(prefix="/chamados", tags=["Central de Serviços"])


def _visiveis(db: Session, usuario: Usuario) -> ConsultaSQL:
    consulta = db.query(Chamado)
    if usuario.perfil == PerfilUsuario.gestor:
        return consulta
    if usuario.perfil == PerfilUsuario.rh:
        return consulta.filter(or_(Chamado.solicitante_id == usuario.id, Chamado.tipo == TipoChamado.lgpd))
    return consulta.filter(Chamado.solicitante_id == usuario.id)


def _pode_tratar(usuario: Usuario, chamado: Chamado) -> bool:
    if usuario.perfil == PerfilUsuario.gestor:
        return True
    return usuario.perfil == PerfilUsuario.rh and chamado.tipo == TipoChamado.lgpd


@router.post("", response_model=ChamadoSaida, status_code=201)
def abrir_chamado(dados: ChamadoCriar, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_atual)):
    agora = datetime.now(timezone.utc)
    chamado = Chamado(
        titulo=dados.titulo,
        descricao=dados.descricao,
        tipo=TipoChamado(dados.tipo),
        prioridade=dados.prioridade,
        prazo_sla=calcular_prazo(dados.prioridade, agora),
        solicitante_id=usuario.id,
        criado_em=agora,
    )
    db.add(chamado)
    db.flush()
    chamado.numero = numero_chamado(chamado)
    db.commit()
    db.refresh(chamado)
    return chamado


@router.get("", response_model=list[ChamadoSaida])
def listar_chamados(
    status_: StatusChamado | None = Query(None, alias="status"),
    tipo: TipoChamado | None = None,
    fora_do_sla: bool | None = None,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(usuario_atual),
):
    consulta = _visiveis(db, usuario)
    if status_ is not None:
        consulta = consulta.filter(Chamado.status == status_)
    if tipo is not None:
        consulta = consulta.filter(Chamado.tipo == tipo)
    chamados = consulta.order_by(Chamado.prazo_sla, Chamado.id).all()
    if fora_do_sla is not None:
        agora = datetime.now(timezone.utc)
        # cancelados (None) ficam fora dos dois filtros
        chamados = [c for c in chamados if dentro_do_sla(c, agora) is (not fora_do_sla)]
    return chamados


@router.get("/{chamado_id}", response_model=ChamadoSaida)
def obter_chamado(chamado_id: int, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_atual)):
    chamado = _visiveis(db, usuario).filter(Chamado.id == chamado_id).one_or_none()
    if not chamado:
        raise HTTPException(status_code=404, detail="Chamado não encontrado.")
    return chamado


@router.put("/{chamado_id}", response_model=ChamadoSaida)
def tratar_chamado(
    chamado_id: int,
    dados: ChamadoAtualizar,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(usuario_atual),
):
    chamado = _visiveis(db, usuario).filter(Chamado.id == chamado_id).one_or_none()
    if not chamado:
        raise HTTPException(status_code=404, detail="Chamado não encontrado.")
    if not _pode_tratar(usuario, chamado):
        raise HTTPException(status_code=403, detail="Usuário sem permissão para tratar este chamado.")
    if chamado.status in STATUS_CHAMADO_ENCERRADOS:
        raise HTTPException(status_code=409, detail="Chamado encerrado; abra um novo se o problema voltar.")
    if chamado.tipo == TipoChamado.lgpd and dados.status is not None:
        # o pedido do titular é a fonte da verdade: o status do chamado acompanha o pedido
        raise HTTPException(
            status_code=409,
            detail="O andamento do chamado LGPD segue o pedido do titular (PUT /privacidade/solicitacoes/{id}).",
        )
    if dados.status in STATUS_CHAMADO_ENCERRADOS and not (dados.solucao or chamado.solucao):
        raise HTTPException(status_code=422, detail="Informe a solução para encerrar o chamado.")
    if dados.responsavel_id is not None:
        responsavel = db.get(Usuario, dados.responsavel_id)
        if not responsavel or not responsavel.ativo or not _pode_tratar(responsavel, chamado):
            raise HTTPException(status_code=422, detail="Responsável inexistente, inativo ou sem perfil para tratar este chamado.")

    if dados.prioridade is not None and dados.prioridade != chamado.prioridade:
        chamado.prioridade = dados.prioridade
        if chamado.tipo != TipoChamado.lgpd:    # o prazo do lgpd é legal, não depende da prioridade
            chamado.prazo_sla = calcular_prazo(dados.prioridade, chamado.criado_em)
    if dados.responsavel_id is not None:
        chamado.responsavel_id = dados.responsavel_id
    if dados.solucao is not None:
        chamado.solucao = dados.solucao
    if dados.status is not None:
        chamado.status = dados.status
        if dados.status in STATUS_CHAMADO_ENCERRADOS:
            chamado.resolvido_em = datetime.now(timezone.utc)
    db.commit()
    db.refresh(chamado)
    return chamado

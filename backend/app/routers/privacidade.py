"""
Router do canal do titular (passo priv-8; achado A-19; LGPD arts. 18 e 19).

  POST /privacidade/solicitacoes        público: recebe o pedido, devolve protocolo e prazo
  GET  /privacidade/solicitacoes        gestor, rh: fila de pedidos (leitura registrada)
  PUT  /privacidade/solicitacoes/{id}   gestor, rh: andamento e resposta

O pedido é público por natureza (o titular não tem conta). Proteções: limite de 5 envios por IP
por hora, campo-armadilha anti-robô e tamanhos limitados. A resposta pública nunca devolve os
dados enviados. Atenção: atrás do proxy do Render o IP visto é o do proxy (Backlog do aud-2), e
o limite passa a valer para todos juntos até o uvicorn confiar no cabeçalho do proxy.
"""
from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy.orm import Session

from ..auth import exigir_perfis, ip_da_requisicao
from ..database import get_db
from ..limite_login import LimiteTentativas
from ..models import AcaoAuditoria, Chamado, PerfilUsuario, SolicitacaoTitular, StatusChamado, StatusSolicitacao, Usuario
from ..models.auditoria import CHAVE_IP
from ..models.privacidade import STATUS_ENCERRADOS
from ..schemas.privacidade import SolicitacaoAtualizar, SolicitacaoCriar, SolicitacaoRecebida, SolicitacaoSaida
from ..services.auditoria import registrar_acesso
from ..services.chamados import abrir_chamado_lgpd
from ..services.privacidade import hoje

router = APIRouter(prefix="/privacidade", tags=["Privacidade (titular)"])

PRAZO_RESPOSTA_DIAS = 15            # art. 19, II (meta interna da D-08: prazo simples)
MAX_ENVIOS_POR_HORA = 5

limite_envios = LimiteTentativas(
    max_falhas=MAX_ENVIOS_POR_HORA, janela_s=3600, bloqueio_s=3600, descricao="Envio de solicitação do titular"
)


def _protocolo(solicitacao: SolicitacaoTitular) -> str:
    # ano de Brasília (não o UTC de criado_em: na virada do ano daria o ano seguinte)
    return f"LGPD-{hoje().year}-{solicitacao.id:06d}"


@router.post("/solicitacoes", response_model=SolicitacaoRecebida, status_code=201)
def receber_solicitacao(dados: SolicitacaoCriar, request: Request, response: Response, db: Session = Depends(get_db)):
    ip = ip_da_requisicao(request) or "desconhecido"
    restante = limite_envios.tentativa(ip)
    if restante:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Muitos pedidos enviados. Tente novamente mais tarde ou escreva para o e-mail de privacidade.",
            headers={"Retry-After": str(restante)},
        )
    prazo = hoje() + timedelta(days=PRAZO_RESPOSTA_DIAS)
    if dados.apelido_extra:
        # Armadilha preenchida: provável robô. Resposta no mesmo formato da real, sem gravar nada
        # (o 202 é o único sinal, conhecido e aceito).
        response.status_code = status.HTTP_202_ACCEPTED
        return SolicitacaoRecebida(protocolo=f"LGPD-{hoje().year}-{secrets.randbelow(10**6):06d}", prazo_resposta=prazo)

    db.info[CHAVE_IP] = ip  # só para a trilha de auditoria (aud-2); o autor fica nulo
    solicitacao = SolicitacaoTitular(
        nome=dados.nome,
        email=dados.email,
        relacao=dados.relacao,
        tipo=dados.tipo,
        mensagem=dados.mensagem,
        prazo_resposta=prazo,
    )
    db.add(solicitacao)
    db.flush()
    solicitacao.protocolo = _protocolo(solicitacao)
    abrir_chamado_lgpd(db, solicitacao)   # vira chamado na Central de Serviços (svc-1; lgpd/01 §5)
    db.commit()
    return SolicitacaoRecebida(protocolo=solicitacao.protocolo, prazo_resposta=solicitacao.prazo_resposta)


@router.get("/solicitacoes", response_model=list[SolicitacaoSaida])
def listar_solicitacoes(
    status_: StatusSolicitacao | None = Query(None, alias="status"),
    db: Session = Depends(get_db),
    _: Usuario = Depends(exigir_perfis(PerfilUsuario.gestor, PerfilUsuario.rh)),
):
    """Fila de pedidos, do prazo mais próximo ao mais distante. Filtro opcional `?status=`."""
    registrar_acesso(db, AcaoAuditoria.listou_solicitacoes, "solicitacoes_titular")
    consulta = db.query(SolicitacaoTitular)
    if status_ is not None:
        consulta = consulta.filter(SolicitacaoTitular.status == status_)
    return consulta.order_by(SolicitacaoTitular.prazo_resposta, SolicitacaoTitular.id).all()


@router.put("/solicitacoes/{solicitacao_id}", response_model=SolicitacaoSaida)
def atualizar_solicitacao(
    solicitacao_id: int,
    dados: SolicitacaoAtualizar,
    db: Session = Depends(get_db),
    _: Usuario = Depends(exigir_perfis(PerfilUsuario.gestor, PerfilUsuario.rh)),
):
    """Andamento do pedido. Recusar exige resposta (art. 18, § 4º); encerrado não reabre."""
    solicitacao = db.get(SolicitacaoTitular, solicitacao_id)
    if not solicitacao:
        raise HTTPException(status_code=404, detail="Solicitação não encontrada.")
    if solicitacao.status in STATUS_ENCERRADOS:
        raise HTTPException(status_code=409, detail="Solicitação já encerrada; registre um novo pedido se necessário.")
    if dados.status == StatusSolicitacao.recusada and not (dados.resposta or solicitacao.resposta):
        raise HTTPException(status_code=422, detail="Informe ao titular o motivo da recusa (resposta).")
    solicitacao.status = dados.status
    if dados.resposta is not None:
        solicitacao.resposta = dados.resposta
    agora = datetime.now(timezone.utc)
    if dados.status in STATUS_ENCERRADOS:
        solicitacao.encerrada_em = agora
    _sincronizar_chamado(db, solicitacao, agora)
    db.commit()
    db.refresh(solicitacao)
    return solicitacao


def _sincronizar_chamado(db: Session, solicitacao: SolicitacaoTitular, agora: datetime) -> None:
    """O pedido é a fonte da verdade; o chamado `lgpd` (svc-1) acompanha. A resposta ao titular
    não é copiada para o chamado (pode ter dado pessoal)."""
    chamado = db.query(Chamado).filter(Chamado.solicitacao_titular_id == solicitacao.id).one_or_none()
    if chamado is None:
        return
    if solicitacao.status in STATUS_ENCERRADOS:
        chamado.status = StatusChamado.resolvido
        chamado.resolvido_em = agora
        chamado.solucao = f"Pedido encerrado como {getattr(solicitacao.status, 'value', solicitacao.status)}."
    elif solicitacao.status == StatusSolicitacao.em_atendimento:
        chamado.status = StatusChamado.em_atendimento


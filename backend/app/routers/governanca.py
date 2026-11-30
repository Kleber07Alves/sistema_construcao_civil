"""
Router de governança (passos svc-4 e aud-4; COBIT MEA01/MEA03/MEA04; docs/governanca/02-bsc.md §7).

  GET /governanca/indicadores?inicio=&fim=   só gestor; padrão: mês corrente (Brasília)
  GET /governanca/auditoria?inicio=&fim=&usuario_id=&acao=&entidade=&registro_id=&pagina=&por_pagina=
      só gestor; padrão: últimos 30 dias; somente leitura (não há rota de escrita na trilha).
      Cada consulta é registrada na própria trilha (`consultou_auditoria`; ISO 27001 8.15).
"""
from __future__ import annotations

from datetime import date, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..auth import exigir_perfis
from ..database import get_db
from ..models import PerfilUsuario, Usuario
from ..models.auditoria import AcaoAuditoria
from ..schemas.governanca import EventoAuditoria, PainelIndicadores, PaginaAuditoria, Periodo
from ..services.auditoria import consultar_trilha, registrar_acesso
from ..services.indicadores import calcular_indicadores, mes_corrente
from ..services.privacidade import hoje

router = APIRouter(prefix="/governanca", tags=["Governança"])

MAX_DIAS_PERIODO = 366
DIAS_PADRAO_AUDITORIA = 30
MAX_PAGINA = 100_000      # o OFFSET precisa caber num bigint (Postgres)


def _validar_periodo(inicio: date, fim: date) -> None:
    if fim >= date.max:      # o fim exclusivo (dia seguinte) não pode estourar o calendário
        raise HTTPException(status_code=422, detail="Data final fora do intervalo aceito.")
    if inicio > fim:
        raise HTTPException(status_code=422, detail="O início do período deve ser anterior ao fim.")
    if (fim - inicio).days + 1 > MAX_DIAS_PERIODO:
        raise HTTPException(status_code=422, detail=f"Período de no máximo {MAX_DIAS_PERIODO} dias.")


@router.get("/indicadores", response_model=PainelIndicadores)
def indicadores(
    inicio: date | None = None,
    fim: date | None = None,
    db: Session = Depends(get_db),
    _: Usuario = Depends(exigir_perfis(PerfilUsuario.gestor)),
):
    padrao_inicio, padrao_fim = mes_corrente()
    inicio = inicio or padrao_inicio
    fim = fim or padrao_fim
    _validar_periodo(inicio, fim)
    return calcular_indicadores(db, inicio, fim)


@router.get("/auditoria", response_model=PaginaAuditoria)
def auditoria(
    inicio: date | None = None,
    fim: date | None = None,
    usuario_id: int | None = None,
    acao: str | None = None,
    entidade: str | None = Query(default=None, max_length=40),
    registro_id: int | None = None,
    pagina: int = Query(default=1, ge=1, le=MAX_PAGINA),
    por_pagina: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    _: Usuario = Depends(exigir_perfis(PerfilUsuario.gestor)),
):
    fim = fim or hoje()
    if fim.toordinal() <= DIAS_PADRAO_AUDITORIA:     # o início padrão (fim − 29 dias) cairia antes do ano 1
        raise HTTPException(status_code=422, detail="Data final fora do intervalo aceito.")
    inicio = inicio or fim - timedelta(days=DIAS_PADRAO_AUDITORIA - 1)
    _validar_periodo(inicio, fim)
    if acao is not None and acao not in AcaoAuditoria.TODAS:
        raise HTTPException(status_code=422, detail="Ação de auditoria desconhecida.")

    # registrada antes da leitura: a própria consulta aparece na primeira página
    registrar_acesso(db, AcaoAuditoria.consultou_auditoria, "audit_log")
    total, linhas = consultar_trilha(
        db, inicio, fim, usuario_id=usuario_id, acao=acao, entidade=entidade, registro_id=registro_id,
        pagina=pagina, por_pagina=por_pagina,
    )
    itens = [
        EventoAuditoria(
            id=e.id,
            # o SQLite devolve sem fuso; as gravações são sempre em UTC
            ocorrido_em=e.ocorrido_em if e.ocorrido_em.tzinfo else e.ocorrido_em.replace(tzinfo=timezone.utc),
            usuario_id=e.usuario_id,
            usuario_nome=nome,
            acao=e.acao,
            entidade=e.entidade,
            registro_id=e.registro_id,
            campos=[c for c in (e.campos or "").split(",") if c],
            ip=e.ip,
        )
        for e, nome in linhas
    ]
    return PaginaAuditoria(total=total, pagina=pagina, por_pagina=por_pagina,
                           periodo=Periodo(inicio=inicio, fim=fim), itens=itens)

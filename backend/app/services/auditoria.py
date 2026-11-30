"""
auditoria.py — Eventos avulsos da trilha e expurgo (achado A-04, passo aud-2).

As operações de escrita são registradas automaticamente (models/auditoria.py). Aqui ficam:
  • `registrar_evento`: eventos que não são gravação de modelo (login, login_falhou);
  • `expurgar_auditoria`: retenção de 24 meses (lgpd/02 OT-11; lgpd/05 §7), job mensal;
  • `consultar_trilha`: leitura filtrada e paginada, só para o gestor (aud-4).
"""
from __future__ import annotations

import logging
from datetime import date, datetime, time, timezone

from sqlalchemy.orm import Session

from ..models.auditoria import CHAVE_IP, AcaoAuditoria, AuditLog
from ..models.core import Usuario
from ..models.rastreio import CHAVE_USUARIO
from .indicadores import limites_utc
from .privacidade import FUSO_NEGOCIO, hoje, somar_meses

logger = logging.getLogger(__name__)

PRAZO_AUDITORIA_MESES = 24


def registrar_evento(
    db: Session,
    acao: str,
    entidade: str,
    registro_id: int | None = None,
    usuario_id: int | None = None,
    ip: str | None = None,
) -> None:
    """Grava um evento avulso e faz commit. Nunca recebe valores (e-mail, senha, nome)."""
    if acao not in AcaoAuditoria.TODAS:
        raise ValueError(f"Ação de auditoria desconhecida: {acao!r}")
    db.add(AuditLog(
        ocorrido_em=datetime.now(timezone.utc),
        usuario_id=usuario_id,
        acao=acao,
        entidade=entidade,
        registro_id=registro_id,
        ip=ip,
    ))
    db.commit()


def registrar_acesso(db: Session, acao: str, entidade: str, registro_id: int | None = None) -> None:
    """
    Leitura de dado pessoal (aud-3): usuário e IP vêm da sessão da requisição (usuario_atual).

    "Leitura bem-sucedida" = autorizada (exigir_perfis) e encontrada (sem 404). O evento é
    gravado antes de a resposta ser montada; uma falha depois disso (erro de banco, validação)
    deixa o evento na trilha — numa trilha, errar para mais é melhor que errar para menos.

    Chamar antes de carregar listas: o commit expira os objetos já carregados, e cada um seria
    recarregado do banco. Um objeto único (detalhe) custa só uma recarga.
    """
    registrar_evento(db, acao, entidade, registro_id, db.info.get(CHAVE_USUARIO), db.info.get(CHAVE_IP))


def expurgar_auditoria(db: Session, hoje_: date | None = None) -> int:
    """Apaga eventos com mais de 24 meses (antes da meia-noite de Brasília de hoje − 24 meses)."""
    limite_dia = somar_meses(hoje_ or hoje(), -PRAZO_AUDITORIA_MESES)
    # em UTC: o SQLite guarda o horário sem fuso, e as gravações são em UTC
    limite = datetime.combine(limite_dia, time.min, tzinfo=FUSO_NEGOCIO).astimezone(timezone.utc)
    apagados = db.query(AuditLog).filter(AuditLog.ocorrido_em < limite).delete(synchronize_session=False)
    db.commit()
    if apagados:
        logger.info("Trilha de auditoria: %d evento(s) com mais de %d meses eliminado(s).", apagados, PRAZO_AUDITORIA_MESES)
    return apagados


def consultar_trilha(
    db: Session,
    inicio: date,
    fim: date,
    *,
    usuario_id: int | None = None,
    acao: str | None = None,
    entidade: str | None = None,
    registro_id: int | None = None,
    pagina: int = 1,
    por_pagina: int = 50,
) -> tuple[int, list[tuple[AuditLog, str | None]]]:
    """
    Eventos do período (datas de Brasília), do mais recente ao mais antigo, com o nome do autor.
    Devolve (total, página). Só leitura: a trilha não tem rota de alteração nem de exclusão.
    """
    de, ate = limites_utc(inicio, fim)
    q = db.query(AuditLog).filter(AuditLog.ocorrido_em >= de, AuditLog.ocorrido_em < ate)
    if usuario_id is not None:
        q = q.filter(AuditLog.usuario_id == usuario_id)
    if acao is not None:
        q = q.filter(AuditLog.acao == acao)
    if entidade is not None:
        q = q.filter(AuditLog.entidade == entidade)
    if registro_id is not None:
        q = q.filter(AuditLog.registro_id == registro_id)
    total = q.count()
    linhas = (q.outerjoin(Usuario, Usuario.id == AuditLog.usuario_id)
              .add_columns(Usuario.nome)
              .order_by(AuditLog.ocorrido_em.desc(), AuditLog.id.desc())
              .offset((pagina - 1) * por_pagina).limit(por_pagina).all())
    return total, [(evento, nome) for evento, nome in linhas]

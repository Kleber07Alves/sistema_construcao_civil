"""
auditoria.py — Trilha de auditoria (achado A-04, passo aud-2).

`AuditLog` guarda quem criou, alterou ou excluiu um registro e quem fez login: usuário, ação,
entidade (tabela), id do registro, **nomes** dos campos alterados, IP e horário. Nunca guarda
valores (lgpd/05 §4): a anonimização de um candidato não pode deixar o dado original na trilha.

Gravação automática para os modelos com o mixin `Rastreavel`:
  • before_flush: anota as operações (o id dos novos ainda não existe);
  • after_flush: insere os eventos na mesma transação — se o negócio for desfeito, a trilha também.
Autor e IP vêm de `session.info` (gravados por `usuario_atual` em auth.py); sem eles, é o sistema.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text, event, insert, inspect
from sqlalchemy.orm import Mapped, Session, mapped_column

from ..database import Base
from .rastreio import CHAVE_USUARIO, Rastreavel, _alteracao_de_pessoa

CHAVE_IP = "ip"
_CHAVE_PENDENTES = "_auditoria_pendente"
_COLUNAS_DE_RASTREIO = frozenset({"criado_em", "atualizado_em", "criado_por_id", "atualizado_por_id"})


class AcaoAuditoria:
    criar = "criar"
    alterar = "alterar"
    excluir = "excluir"
    login = "login"
    login_falhou = "login_falhou"
    logout = "logout"  # A-20: fim da sessão por cookie
    # leitura de dados de candidato (aud-3; A-14) — o nome casa com o indicador L-04 do BSC
    visualizou_curriculo = "visualizou_curriculo"
    listou_candidatos = "listou_candidatos"
    viu_ranking = "viu_ranking"
    # direitos do titular (priv-6; art. 18 II e V)
    exportou_dados = "exportou_dados"
    eliminacao_titular = "eliminacao_titular"   # art. 18 VI (anonimização a pedido)
    revogacao_titular = "revogacao_titular"     # art. 18 IX
    listou_decisoes = "listou_decisoes"         # decisões humanas com justificativa (priv-7)
    listou_solicitacoes = "listou_solicitacoes" # fila de pedidos do titular (priv-8)
    sla_violado = "sla_violado"                 # chamado passou do prazo (svc-2); 1 evento por chamado
    consultou_auditoria = "consultou_auditoria" # leitura da própria trilha (aud-4; ISO 27001 8.15)


AcaoAuditoria.TODAS = frozenset(
    valor for nome, valor in vars(AcaoAuditoria).items() if not nome.startswith("_") and isinstance(valor, str)
)


class AuditLog(Base):
    __tablename__ = "audit_log"
    __table_args__ = (Index("ix_audit_log_entidade_registro", "entidade", "registro_id"),)

    id:          Mapped[int]             = mapped_column(Integer, primary_key=True)
    ocorrido_em: Mapped[datetime]        = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    usuario_id:  Mapped[int | None]      = mapped_column(
        Integer, ForeignKey("usuarios.id", name="fk_audit_log_usuario_id"), nullable=True, index=True
    )
    acao:        Mapped[str]             = mapped_column(String(20), nullable=False)
    entidade:    Mapped[str]             = mapped_column(String(40), nullable=False)
    registro_id: Mapped[int | None]      = mapped_column(Integer, nullable=True)
    campos:      Mapped[str | None]      = mapped_column(Text, nullable=True)  # só nomes, nunca valores
    ip:          Mapped[str | None]      = mapped_column(String(45), nullable=True)


def _campos_alterados(obj: Rastreavel) -> str:
    estado = inspect(obj)
    nomes = {a.key for a in estado.attrs if a.history.has_changes()}
    return ",".join(sorted(nomes - _COLUNAS_DE_RASTREIO - obj.__colunas_derivadas__))


@event.listens_for(Session, "before_flush")
def _anotar_operacoes(session: Session, _flush_context, _instances) -> None:
    # Lista nova a cada flush: um flush que falhou não deixa pendência para o próximo.
    pendentes: list[tuple[str, Rastreavel, str | None]] = []
    for obj in session.new:
        if isinstance(obj, Rastreavel):
            pendentes.append((AcaoAuditoria.criar, obj, None))
    for obj in session.dirty:
        if isinstance(obj, Rastreavel) and _alteracao_de_pessoa(obj):
            pendentes.append((AcaoAuditoria.alterar, obj, _campos_alterados(obj)))
    for obj in session.deleted:
        if isinstance(obj, Rastreavel):
            pendentes.append((AcaoAuditoria.excluir, obj, None))
    session.info[_CHAVE_PENDENTES] = pendentes


@event.listens_for(Session, "after_flush")
def _gravar_operacoes(session: Session, _flush_context) -> None:
    pendentes = session.info.pop(_CHAVE_PENDENTES, None)
    if not pendentes:
        return
    agora = datetime.now(timezone.utc)
    usuario_id = session.info.get(CHAVE_USUARIO)
    ip = session.info.get(CHAVE_IP)
    linhas = [
        {
            "ocorrido_em": agora,
            "usuario_id": usuario_id,
            "acao": acao,
            "entidade": obj.__tablename__,
            # obj.id: no after_flush o id já foi gerado, mas a identidade da sessão ainda não
            "registro_id": obj.id,
            "campos": campos,
            "ip": ip,
        }
        for acao, obj, campos in pendentes
    ]
    session.connection().execute(insert(AuditLog), linhas)

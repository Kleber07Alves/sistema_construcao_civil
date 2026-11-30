"""
indicadores.py — Indicadores automáticos do BSC (passo svc-4; docs/governanca/02-bsc.md §7).

Uma função por indicador. Período em datas de Brasília; colunas DateTime comparadas em UTC.
Regra do §7: denominador zero ou fonte inexistente → `sem_dados` (valor None), nunca zero.
Indicadores manuais (F-02, T-01, T-02, T-07, T-08, L-06, L-07) e os que dependem de outros passos
(T-05, T-06, T-09) ficam fora, como manda o §7.
"""
from __future__ import annotations

from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from typing import Any, Callable

from sqlalchemy import func
from sqlalchemy.orm import Session

from ..models import (
    AuditLog, Candidato, Chamado, DecisaoCandidato, Fornecedor, HistoricoEntrega, NivelAlerta, Obra, Pedido,
    StatusChamado, StatusObra, StatusPedido, TipoChamado, Usuario,
)
from ..schemas.governanca import Indicador, PainelIndicadores, Periodo
from .chamados import dentro_do_sla
from .privacidade import FUSO_NEGOCIO, hoje


def mes_corrente() -> tuple[date, date]:
    d = hoje()
    inicio = d.replace(day=1)
    proximo = (inicio + timedelta(days=32)).replace(day=1)
    return inicio, proximo - timedelta(days=1)


def limites_utc(inicio: date, fim: date) -> tuple[datetime, datetime]:
    """[início do 1º dia, início do dia seguinte ao último) em Brasília, convertidos para UTC."""
    a = datetime.combine(inicio, time.min, tzinfo=FUSO_NEGOCIO).astimezone(timezone.utc)
    b = datetime.combine(fim + timedelta(days=1), time.min, tzinfo=FUSO_NEGOCIO).astimezone(timezone.utc)
    return a, b


def _pct(numerador: int, denominador: int) -> float | None:
    return None if denominador == 0 else round(100 * numerador / denominador, 1)


class _Ctx:
    def __init__(self, db: Session, inicio: date, fim: date):
        self.db, self.inicio, self.fim = db, inicio, fim
        self.de, self.ate = limites_utc(inicio, fim)
        self.periodo = Periodo(inicio=inicio, fim=fim)

    def item(self, id_: str, nome: str, perspectiva: str, valor: float | None, meta: str, unidade: str,
             ok: Callable[[float], bool] | None, detalhe: dict[str, Any] | None = None,
             acompanhamento: bool = False) -> Indicador:
        if valor is None:
            situacao = "sem_dados"
        elif acompanhamento or ok is None:
            situacao = "acompanhamento"
        else:
            situacao = "na_meta" if ok(valor) else "fora_da_meta"
        return Indicador(id=id_, nome=nome, perspectiva=perspectiva, valor=valor, meta=meta, unidade=unidade,
                         situacao=situacao, periodo=self.periodo, detalhe=detalhe)


# ── Financeira / Clientes / Processos (logística) ────────────────────────────

def _f01(c: _Ctx) -> Indicador:
    base = c.db.query(Pedido).filter(Pedido.data_real_entrega.between(c.inicio, c.fim),
                                      Pedido.status.in_([StatusPedido.entregue, StatusPedido.atrasado]))
    total = base.count()
    atrasados = base.filter(Pedido.status == StatusPedido.atrasado).count()
    return c.item("F-01", "Pedidos entregues com atraso", "Financeira", _pct(atrasados, total), "≤ 15%", "%",
                  lambda v: v <= 15)


def _c01(c: _Ctx) -> Indicador:
    obras = c.db.query(Obra.id).filter(Obra.status == StatusObra.em_andamento)
    total = obras.count()
    em_risco = (c.db.query(func.count(func.distinct(Pedido.obra_id)))
                .filter(Pedido.obra_id.in_(obras.scalar_subquery()), Pedido.status == StatusPedido.pendente,
                        Pedido.nivel_alerta == NivelAlerta.vermelho)
                .scalar() or 0)
    return c.item("C-01", "Obras ativas sem pedido em risco crítico", "Clientes", _pct(total - em_risco, total),
                  "≥ 85%", "%", lambda v: v >= 85)


def _p01(c: _Ctx) -> Indicador:
    atrasados = c.db.query(Pedido).filter(Pedido.status == StatusPedido.atrasado,
                                          Pedido.data_real_entrega.between(c.inicio, c.fim))
    total = atrasados.count()
    avisados = atrasados.filter(Pedido.nivel_alerta.in_([NivelAlerta.amarelo, NivelAlerta.vermelho])).count()
    return c.item("P-01", "Taxa de acerto do alerta", "Processos", _pct(avisados, total), "≥ 80%", "%",
                  lambda v: v >= 80)


def _p02(c: _Ctx) -> Indicador:
    media = (c.db.query(func.avg(HistoricoEntrega.dias_atraso))
             # mes_referencia é sempre o dia 1: o mês do início entra inteiro (P-02 trabalha com meses fechados)
             .filter(HistoricoEntrega.mes_referencia.between(c.inicio.replace(day=1), c.fim)).scalar())
    return c.item("P-02", "Atraso médio das entregas", "Processos",
                  None if media is None else round(float(media), 1),
                  "−30% sobre 2026 (P-09; base ainda não registrada no sistema)", "dias", None, acompanhamento=True)


def _p03(c: _Ctx) -> Indicador:
    # fonte inexistente: falta a coluna `encerrada_em` em vagas (Backlog)
    return c.item("P-03", "Tempo médio de preenchimento de vaga", "Processos", None, "≤ 20 dias", "dias", None)


def _p04(c: _Ctx) -> Indicador:
    n = (c.db.query(Pedido).filter(Pedido.status == StatusPedido.pendente,
                                   Pedido.nivel_alerta == NivelAlerta.vermelho).count())
    return c.item("P-04", "Pedidos pendentes em vermelho (agora)", "Processos", float(n), "tendência de queda",
                  "pedidos", None, acompanhamento=True)


# ── Aprendizado ──────────────────────────────────────────────────────────────

def _ap01(c: _Ctx) -> Indicador:
    total = c.db.query(Fornecedor).count()
    com_historico = c.db.query(Fornecedor).filter(Fornecedor.total_pedidos >= 5).count()
    return c.item("AP-01", "Fornecedores com histórico suficiente", "Aprendizado", _pct(com_historico, total),
                  "≥ 70%", "%", lambda v: v >= 70)


def _ap02(c: _Ctx) -> Indicador:
    ativos = c.db.query(Usuario).filter(Usuario.ativo.is_(True)).count()
    com_login = (c.db.query(func.count(func.distinct(AuditLog.usuario_id)))
                 .filter(AuditLog.acao == "login", AuditLog.ocorrido_em >= c.de, AuditLog.ocorrido_em < c.ate,
                         AuditLog.usuario_id.in_(c.db.query(Usuario.id).filter(Usuario.ativo.is_(True))
                                                 .scalar_subquery()))
                 .scalar() or 0)
    return c.item("AP-02", "Usuários ativos que usaram o sistema", "Aprendizado", _pct(com_login, ativos),
                  "≥ 90%", "%", lambda v: v >= 90)


# ── TI: central de serviços ──────────────────────────────────────────────────

def _resolvidos(c: _Ctx, tipo: TipoChamado | None = None) -> list[Chamado]:
    q = c.db.query(Chamado).filter(Chamado.status == StatusChamado.resolvido,
                                   Chamado.resolvido_em >= c.de, Chamado.resolvido_em < c.ate)
    if tipo is not None:
        q = q.filter(Chamado.tipo == tipo)
    return q.all()


def _t03(c: _Ctx) -> Indicador:
    resolvidos = _resolvidos(c)        # cancelados ficam fora (status != resolvido)
    no_prazo = sum(1 for ch in resolvidos if dentro_do_sla(ch))
    return c.item("T-03", "Chamados resolvidos no SLA", "Orientação ao usuário", _pct(no_prazo, len(resolvidos)),
                  "≥ 90%", "%", lambda v: v >= 90)


def _horas(ch: Chamado) -> float:
    a = ch.criado_em if ch.criado_em.tzinfo else ch.criado_em.replace(tzinfo=timezone.utc)
    b = ch.resolvido_em if ch.resolvido_em.tzinfo else ch.resolvido_em.replace(tzinfo=timezone.utc)
    return (b - a).total_seconds() / 3600


META_T04 = "dentro do SLA do catálogo (crítica 8 h, alta 24 h, média 72 h, baixa 168 h)"   # 05 §5.2 (gov-8)


def _t04(c: _Ctx) -> Indicador:
    resolvidos = [ch for ch in _resolvidos(c) if ch.tipo != TipoChamado.lgpd]   # o lgpd tem prazo legal à parte
    if not resolvidos:
        return c.item("T-04", "Tempo médio de resolução", "Orientação ao usuário", None,
                      META_T04, "horas", None, acompanhamento=True)
    por_prioridade: dict[str, list[float]] = {}
    for ch in resolvidos:
        por_prioridade.setdefault(getattr(ch.prioridade, "value", ch.prioridade), []).append(_horas(ch))
    detalhe = {p: round(sum(v) / len(v), 1) for p, v in sorted(por_prioridade.items())}
    media = round(sum(_horas(ch) for ch in resolvidos) / len(resolvidos), 1)
    return c.item("T-04", "Tempo médio de resolução", "Orientação ao usuário", media,
                  META_T04, "horas", None,
                  detalhe={"por_prioridade_horas": detalhe}, acompanhamento=True)


# ── Conformidade (LGPD) ──────────────────────────────────────────────────────

def _l01(c: _Ctx) -> Indicador:
    resolvidos = _resolvidos(c, TipoChamado.lgpd)
    no_prazo = sum(1 for ch in resolvidos if dentro_do_sla(ch))
    return c.item("L-01", "Pedidos de titulares respondidos no prazo", "Conformidade",
                  _pct(no_prazo, len(resolvidos)), "100%", "%", lambda v: v >= 100)


def _l02(c: _Ctx) -> Indicador:
    n = (c.db.query(Candidato).filter(Candidato.retencao_ate < hoje(), Candidato.anonimizado_em.is_(None)).count())
    # contagem: zero é um valor real (nenhum vencido), nunca sem_dados
    return c.item("L-02", "Candidatos com retenção vencida (agora)", "Conformidade", float(n), "0", "candidatos",
                  lambda v: v == 0)


def _l03(c: _Ctx) -> Indicador:
    ativos = c.db.query(Candidato).filter(Candidato.anonimizado_em.is_(None))
    total = ativos.count()
    com_base = ativos.filter(Candidato.base_legal.is_not(None)).count()
    return c.item("L-03", "Candidatos com base legal registrada", "Conformidade", _pct(com_base, total),
                  "100%", "%", lambda v: v >= 100)


def _l04(c: _Ctx) -> Indicador:
    linhas = (c.db.query(AuditLog.usuario_id, func.count())
              .filter(AuditLog.acao == "visualizou_curriculo", AuditLog.usuario_id.is_not(None),
                      AuditLog.ocorrido_em >= c.de, AuditLog.ocorrido_em < c.ate)
              .group_by(AuditLog.usuario_id).all())
    por_usuario = Counter({str(u): n for u, n in linhas})
    total = sum(por_usuario.values())
    if total == 0:
        return c.item("L-04", "Acessos a currículo por usuário", "Conformidade", None,
                      "investigar acima de 3× a média", "acessos", None)
    media = total / len(por_usuario)
    desvio = len(por_usuario) >= 2 and max(por_usuario.values()) > 3 * media
    return c.item("L-04", "Acessos a currículo por usuário", "Conformidade", float(total),
                  "investigar acima de 3× a média", "acessos", lambda v: not desvio,
                  detalhe={"por_usuario_id": dict(por_usuario), "media": round(media, 1)})


def _l05(c: _Ctx) -> Indicador:
    decisoes = c.db.query(DecisaoCandidato).filter(DecisaoCandidato.criado_em >= c.de,
                                                   DecisaoCandidato.criado_em < c.ate)
    total = decisoes.count()
    com_responsavel = decisoes.filter(DecisaoCandidato.criado_por_id.is_not(None)).count()
    return c.item("L-05", "Decisões sobre candidato com revisão humana", "Conformidade",
                  _pct(com_responsavel, total), "100%", "%", lambda v: v >= 100)


CALCULOS = (_f01, _c01, _p01, _p02, _p03, _p04, _ap01, _ap02, _t03, _t04, _l01, _l02, _l03, _l04, _l05)


def calcular_indicadores(db: Session, inicio: date, fim: date) -> PainelIndicadores:
    c = _Ctx(db, inicio, fim)
    return PainelIndicadores(periodo=c.periodo, gerado_em=datetime.now(timezone.utc),
                             indicadores=[calculo(c) for calculo in CALCULOS])

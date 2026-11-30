"""
privacidade.py — Base legal e prazos de retenção de candidatos (achado A-18).

Regras em docs/governanca/lgpd/05-retencao-descarte.md (§3 e §8):
  • base legal padrão: procedimento preliminar a contrato (LGPD art. 7º V);
  • retenção: coleta + 6 meses (P-12); com consentimento para banco de talentos,
    o maior entre isso e consentimento + 12 meses (P-13).

Anonimização (§4) e job de retenção (§8.2, passo priv-5): `anonimizar_candidato` e
`aplicar_retencao`, chamados pelo job diário de jobs.py e na inicialização do app.

Este módulo não importa os modelos no topo: models/rh.py usa `somar_meses`
para o valor padrão de `retencao_ate`.
"""
from __future__ import annotations

import calendar
import logging
from datetime import date, datetime, timedelta, timezone
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

    from ..models import Candidato

logger = logging.getLogger(__name__)

PRAZO_CANDIDATO_MESES = 6
PRAZO_BANCO_TALENTOS_MESES = 12

# Data do negócio: horário de Brasília (UTC−3, sem horário de verão desde 2019). Uma referência
# só para API, default do modelo e migração — o servidor (Render) roda em UTC e, das 21h à
# meia-noite, a data UTC já seria o dia seguinte.
FUSO_NEGOCIO = timezone(timedelta(hours=-3), "BRT")


def hoje() -> date:
    return datetime.now(FUSO_NEGOCIO).date()


def somar_meses(data: date, meses: int) -> date:
    """Soma meses mantendo o dia; se o mês de destino for mais curto, usa o último dia (31/08 + 6 → 28/02)."""
    indice = data.month - 1 + meses
    ano, mes = data.year + indice // 12, indice % 12 + 1
    return date(ano, mes, min(data.day, calendar.monthrange(ano, mes)[1]))


def calcular_retencao(coletado_em: date, consentimento_em: date | None = None) -> date:
    prazo = somar_meses(coletado_em, PRAZO_CANDIDATO_MESES)
    if consentimento_em is not None:
        prazo = max(prazo, somar_meses(consentimento_em, PRAZO_BANCO_TALENTOS_MESES))
    return prazo


def registrar_tratamento(candidato: Candidato, consentimento_banco_talentos: bool, agora: datetime | None = None) -> None:
    """Preenche data de coleta, base legal, consentimento e prazo de retenção de um candidato novo."""
    from ..models import BaseLegalCandidato

    agora = agora or datetime.now(timezone.utc)
    candidato.coletado_em = agora.astimezone(FUSO_NEGOCIO).date()
    # Durante o processo seletivo a base é o procedimento preliminar (art. 7º V), mesmo com
    # consentimento; o consentimento sustenta o banco de talentos depois do processo.
    candidato.base_legal = BaseLegalCandidato.procedimento_preliminar
    candidato.consentimento_banco_talentos_em = agora if consentimento_banco_talentos else None
    candidato.retencao_ate = calcular_retencao(
        candidato.coletado_em,
        candidato.coletado_em if consentimento_banco_talentos else None,
    )


# =============================================================================
# Anonimização e job de retenção (priv-5) — lgpd/05 §4 e §8.2
# =============================================================================

NOME_ANONIMIZADO = "Candidato anonimizado"
DOMINIO_ANONIMIZADO = "invalid"  # domínio reservado (RFC 2606): nenhum e-mail chega a ser enviado


def faixa_experiencia(anos: float) -> float:
    """Generaliza a experiência (§4): < 3 → 1; < 6 → 4; ≤ 10 → 8; acima de 10 → 12."""
    if anos < 3:
        return 1.0
    if anos < 6:
        return 4.0
    if anos <= 10:
        return 8.0
    return 12.0


def anonimizar_candidato(candidato: Candidato, agora: datetime | None = None) -> None:
    """
    Anonimiza um candidato no lugar (§4). Não faz commit: quem chama decide a transação.
    Reaproveitada pela eliminação a pedido do titular (priv-6). Chamar de novo não muda nada.
    """
    if candidato.anonimizado_em is not None:
        return
    if candidato.id is None:
        # O e-mail anonimizado depende do id para ser único: persista (flush) antes.
        raise ValueError("Candidato sem id: faça flush antes de anonimizar.")
    from .rh_nlp import CARGOS_BASE, HABILIDADES_BASE, _normalizar, _normalizar_lista

    agora = agora or datetime.now(timezone.utc)
    cargos = {_normalizar(c) for c in CARGOS_BASE}
    habilidades = {_normalizar(h) for h in HABILIDADES_BASE}

    candidato.nome = NOME_ANONIMIZADO
    # O id é único, então o e-mail anonimizado também é; não carrega nada do original.
    candidato.email = f"anonimizado-{candidato.id}@{DOMINIO_ANONIMIZADO}"
    candidato.curriculo_texto = None
    candidato.resumo = None
    cargo = _normalizar(candidato.cargo.strip()) if candidato.cargo else None
    candidato.cargo = cargo if cargo in cargos else None
    mantidas: list[str] = []
    for termo in _normalizar_lista(candidato.habilidades or ""):
        termo = _normalizar(termo)
        if termo in habilidades and termo not in mantidas:
            mantidas.append(termo)
    candidato.habilidades = ", ".join(sorted(mantidas))
    candidato.experiencia_anos = faixa_experiencia(candidato.experiencia_anos or 0.0)
    # Datas generalizadas para o mês: o dia exato da coleta permitiria reidentificar (R-23), e
    # retencao_ate (coleta + 6/12 meses) e a data do consentimento (= instante da coleta) o revelariam.
    # Ficam base_legal, a existência do consentimento e o mês do prazo: provam que houve base e prazo.
    candidato.coletado_em = candidato.coletado_em.replace(day=1)
    candidato.retencao_ate = candidato.retencao_ate.replace(day=1)
    if candidato.consentimento_banco_talentos_em is not None:
        candidato.consentimento_banco_talentos_em = candidato.consentimento_banco_talentos_em.replace(
            day=1, hour=0, minute=0, second=0, microsecond=0
        )
    # Decisões (OT-13): ficam decisão, vaga, score, responsável e data; a justificativa em texto
    # livre sai, porque pode citar a pessoa (§4).
    for decisao in candidato.decisoes:
        decisao.justificativa = None
    candidato.anonimizado_em = agora


def aplicar_retencao(db: Session, hoje_: date | None = None) -> dict[str, int]:
    """
    Job de retenção (§8.2). Idempotente.
      1. Quem consentiu com o banco de talentos e já passou da janela do processo seletivo
         (coleta + 6 meses) passa à base `consentimento` (art. 7º I).
      2. Quem tem `retencao_ate < hoje` e ainda não foi anonimizado é anonimizado
         (no próprio dia do prazo o dado ainda fica).
    Devolve as contagens; o log nunca leva nome nem e-mail.
    """
    from ..models import BaseLegalCandidato, Candidato

    dia = hoje_ or hoje()
    ativos = db.query(Candidato).filter(Candidato.anonimizado_em.is_(None))

    trocas = 0
    for c in ativos.filter(
        Candidato.consentimento_banco_talentos_em.is_not(None),
        Candidato.base_legal == BaseLegalCandidato.procedimento_preliminar,
    ).all():
        if somar_meses(c.coletado_em, PRAZO_CANDIDATO_MESES) < dia:
            c.base_legal = BaseLegalCandidato.consentimento
            trocas += 1

    vencidos = ativos.filter(Candidato.retencao_ate < dia).all()
    agora = datetime.now(timezone.utc)
    for c in vencidos:
        anonimizar_candidato(c, agora)

    db.commit()
    resultado = {"anonimizados": len(vencidos), "base_consentimento": trocas}
    if vencidos or trocas:
        logger.info("Retenção aplicada: %(anonimizados)d anonimizado(s), %(base_consentimento)d com base trocada para consentimento.", resultado)
    return resultado


def revogar_consentimento(candidato: Candidato, agora: datetime | None = None) -> bool:
    """
    Revogação do consentimento do banco de talentos (art. 18 IX; art. 8º §5º; lgpd/05 OT-03).
      • base já é `consentimento` (o processo terminou) → anonimiza na hora;
      • processo em andamento (`procedimento_preliminar`) → tira o consentimento e volta o prazo
        para coleta + 6 meses; se esse prazo já passou, anonimiza na hora.
    Devolve True se anonimizou. Não faz commit. Quem chama confere se havia consentimento.
    """
    from ..models import BaseLegalCandidato

    agora = agora or datetime.now(timezone.utc)
    if candidato.base_legal == BaseLegalCandidato.consentimento:
        anonimizar_candidato(candidato, agora)
        return True
    candidato.consentimento_banco_talentos_em = None
    candidato.retencao_ate = calcular_retencao(candidato.coletado_em)
    if candidato.retencao_ate < agora.astimezone(FUSO_NEGOCIO).date():
        anonimizar_candidato(candidato, agora)
        return True
    return False


# =============================================================================
# Solicitações do titular (priv-8) — lgpd/05 OT-12: eliminar 5 anos depois de encerrada
# =============================================================================

PRAZO_SOLICITACOES_MESES = 60


def expurgar_solicitacoes(db: Session, hoje_: date | None = None) -> int:
    """Apaga solicitações encerradas há mais de 5 anos. Idempotente; log só com a contagem."""
    from ..models import Chamado, SolicitacaoTitular

    limite_dia = somar_meses(hoje_ or hoje(), -PRAZO_SOLICITACOES_MESES)
    limite = datetime.combine(limite_dia, datetime.min.time(), tzinfo=FUSO_NEGOCIO).astimezone(timezone.utc)
    vencidas = (db.query(SolicitacaoTitular.id)
                .filter(SolicitacaoTitular.encerrada_em.is_not(None), SolicitacaoTitular.encerrada_em < limite))
    # o chamado `lgpd` (svc-1) vai junto: no Postgres há ON DELETE CASCADE, mas o SQLite não o aplica
    db.query(Chamado).filter(Chamado.solicitacao_titular_id.in_(vencidas.subquery().select())).delete(synchronize_session=False)
    apagadas = (db.query(SolicitacaoTitular)
                .filter(SolicitacaoTitular.encerrada_em.is_not(None), SolicitacaoTitular.encerrada_em < limite)
                .delete(synchronize_session=False))
    db.commit()
    if apagadas:
        logger.info("Solicitações do titular: %d encerrada(s) há mais de 5 anos eliminada(s).", apagadas)
    return apagadas


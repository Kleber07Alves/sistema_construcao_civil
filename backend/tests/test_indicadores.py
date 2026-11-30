"""
Indicadores do BSC na API (passo svc-4; docs/governanca/02-bsc.md §7; COBIT MEA01).

Os números por período usam um período FUTURO e dedicado (mar/2031), com dados criados só para ele —
o banco de testes é compartilhado. Os indicadores "foto do momento" são conferidos contra a mesma
conta feita aqui. Regra do §7: sem denominador → `sem_dados` (valor None), nunca zero.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.auth import criar_hash_senha
from app.database import SessionLocal
from app.models import (
    AuditLog, Candidato, Chamado, DecisaoCandidato, Fornecedor, HistoricoEntrega, NivelAlerta, Obra, Pedido,
    StatusObra, StatusPedido, Usuario, Vaga,
)
from app.services.privacidade import hoje

ROTA = "/governanca/indicadores"
INICIO, FIM = date(2031, 3, 1), date(2031, 3, 31)
NO_PERIODO = datetime(2031, 3, 10, 15, 0, tzinfo=timezone.utc)


def _painel(client, headers, inicio=INICIO, fim=FIM) -> dict[str, dict]:
    r = client.get(ROTA, params={"inicio": inicio.isoformat(), "fim": fim.isoformat()}, headers=headers)
    assert r.status_code == 200, r.text
    corpo = r.json()
    assert corpo["periodo"] == {"inicio": inicio.isoformat(), "fim": fim.isoformat()}
    return {i["id"]: i for i in corpo["indicadores"]}


@pytest.fixture(scope="module")
def dados_do_periodo(client: TestClient):
    """Dados datados em mar/2031, criados uma vez para o módulo."""
    db = SessionLocal()
    try:
        fornecedor_id = db.query(Fornecedor.id).first()[0]
        obra_id = db.query(Obra.id).first()[0]
        gestor = db.query(Usuario).filter(Usuario.perfil == "gestor").first()

        # F-01 / P-01: 1 entregue no prazo + 1 atrasado com alerta amarelo
        for status, nivel in ((StatusPedido.entregue, NivelAlerta.verde), (StatusPedido.atrasado, NivelAlerta.amarelo)):
            db.add(Pedido(data_pedido=date(2031, 2, 20), data_prevista=date(2031, 3, 5), data_real_entrega=date(2031, 3, 8),
                          tipo_insumo="cimento", fornecedor_id=fornecedor_id, obra_id=obra_id, status=status,
                          nivel_alerta=nivel))
        # P-02: média 5,0
        for dias in (4, 6):
            db.add(HistoricoEntrega(fornecedor_id=fornecedor_id, dias_atraso=dias, tipo_insumo="areia",
                                    mes_referencia=date(2031, 3, 1)))

        # T-03 / T-04 / L-01: comum no prazo (2 h), comum atrasado (30 h para prazo de 24 h), cancelado (fora),
        # lgpd no prazo
        def chamado(tipo, prioridade, horas, prazo_h, status="resolvido"):
            aberto = NO_PERIODO
            db.add(Chamado(titulo="t", descricao="descricao do teste", tipo=tipo, prioridade=prioridade,
                           status=status, criado_em=aberto, prazo_sla=aberto + timedelta(hours=prazo_h),
                           resolvido_em=aberto + timedelta(hours=horas), solucao="ok"))
        chamado("incidente", "alta", 2, 24)
        chamado("incidente", "alta", 30, 24)
        chamado("duvida", "baixa", 1, 168, status="cancelado")
        chamado("lgpd", "alta", 48, 15 * 24)

        # AP-02: login do gestor no período
        db.add(AuditLog(ocorrido_em=NO_PERIODO, usuario_id=gestor.id, acao="login", entidade="usuarios",
                        registro_id=gestor.id))

        # L-04: 3 usuários com 1 acesso e 1 com 20 → 20 > 3 × média (23/4 = 5,75)
        extras = []
        for n in range(3):
            u = Usuario(nome=f"RH Indicador {n}", email=f"rh.indicador{n}@example.com",
                        senha_hash=criar_hash_senha("senha-de-teste-123"), perfil="rh", ativo=True)
            db.add(u)
            extras.append(u)
        db.flush()
        for u, n in zip([*extras, gestor], (1, 1, 1, 20)):
            for _ in range(n):
                db.add(AuditLog(ocorrido_em=NO_PERIODO, usuario_id=u.id, acao="visualizou_curriculo",
                                entidade="candidatos", registro_id=1))

        # L-05: 1 decisão com responsável e 1 sem → 50%
        vaga_id = db.query(Vaga.id).first()[0]
        candidato_id = db.query(Candidato.id).first()[0]
        for responsavel in (gestor.id, None):
            db.add(DecisaoCandidato(candidato_id=candidato_id, vaga_id=vaga_id, decisao="aprovado",
                                    score_no_momento=0.5, justificativa="justificativa de teste",
                                    criado_em=NO_PERIODO, criado_por_id=responsavel))
        db.commit()     # sessão sem usuário em db.info: o listener de rastreio mantém o criado_por_id nulo
        yield
    finally:
        db.close()


# -----------------------------------------------------------------------------
# Indicadores do período
# -----------------------------------------------------------------------------

def test_formato_de_cada_item(client: TestClient, headers, dados_do_periodo):
    painel = _painel(client, headers)
    assert set(painel) == {"F-01", "C-01", "P-01", "P-02", "P-03", "P-04", "AP-01", "AP-02",
                           "T-03", "T-04", "L-01", "L-02", "L-03", "L-04", "L-05"}
    for item in painel.values():
        assert {"id", "nome", "perspectiva", "valor", "meta", "unidade", "situacao", "periodo"} <= item.keys()
        assert item["situacao"] in {"na_meta", "fora_da_meta", "sem_dados", "acompanhamento"}
        if item["situacao"] == "sem_dados":
            assert item["valor"] is None


def test_logistica_no_periodo(client: TestClient, headers, dados_do_periodo):
    p = _painel(client, headers)
    assert (p["F-01"]["valor"], p["F-01"]["situacao"]) == (50.0, "fora_da_meta")   # 1 de 2 atrasado; meta ≤ 15%
    assert (p["P-01"]["valor"], p["P-01"]["situacao"]) == (100.0, "na_meta")       # o atrasado tinha alerta
    assert (p["P-02"]["valor"], p["P-02"]["situacao"]) == (5.0, "acompanhamento")
    assert (p["P-03"]["valor"], p["P-03"]["situacao"]) == (None, "sem_dados")      # falta encerrada_em


def test_central_de_servicos_no_periodo(client: TestClient, headers, dados_do_periodo):
    p = _painel(client, headers)
    # 3 resolvidos (2 comuns + 1 lgpd), 2 no prazo; o cancelado fica fora
    assert (p["T-03"]["valor"], p["T-03"]["situacao"]) == (66.7, "fora_da_meta")
    # T-04 só com os comuns: (2 + 30) / 2 = 16 h
    assert p["T-04"]["valor"] == 16.0 and p["T-04"]["situacao"] == "acompanhamento"
    assert p["T-04"]["detalhe"] == {"por_prioridade_horas": {"alta": 16.0}}
    assert (p["L-01"]["valor"], p["L-01"]["situacao"]) == (100.0, "na_meta")


def test_conformidade_no_periodo(client: TestClient, headers, dados_do_periodo):
    p = _painel(client, headers)
    assert p["L-04"]["valor"] == 23.0 and p["L-04"]["situacao"] == "fora_da_meta"   # desvio > 3× a média
    assert max(p["L-04"]["detalhe"]["por_usuario_id"].values()) == 20
    assert p["L-05"]["valor"] == 50.0 and p["L-05"]["situacao"] == "fora_da_meta"
    db = SessionLocal()
    try:
        ativos = db.query(Usuario).filter(Usuario.ativo.is_(True)).count()
    finally:
        db.close()
    assert p["AP-02"]["valor"] == round(100 / ativos, 1)


def test_fotos_do_momento_conferem_com_o_banco(client: TestClient, headers, dados_do_periodo):
    p = _painel(client, headers)
    db = SessionLocal()
    try:
        vencidos = db.query(Candidato).filter(Candidato.retencao_ate < hoje(), Candidato.anonimizado_em.is_(None)).count()
        vermelhos = db.query(Pedido).filter(Pedido.status == StatusPedido.pendente,
                                            Pedido.nivel_alerta == NivelAlerta.vermelho).count()
        fornecedores = db.query(Fornecedor).count()
        com_historico = db.query(Fornecedor).filter(Fornecedor.total_pedidos >= 5).count()
        obras = db.query(Obra).filter(Obra.status == StatusObra.em_andamento).count()
    finally:
        db.close()
    assert p["L-02"]["valor"] == float(vencidos) and p["L-02"]["situacao"] in {"na_meta", "fora_da_meta"}
    assert p["P-04"]["valor"] == float(vermelhos) and p["P-04"]["situacao"] == "acompanhamento"
    assert p["AP-01"]["valor"] == (round(100 * com_historico / fornecedores, 1) if fornecedores else None)
    assert (p["C-01"]["valor"] is None) == (obras == 0)
    assert p["L-03"]["valor"] == 100.0       # base_legal é obrigatória desde o priv-4


def test_periodo_vazio_da_sem_dados_e_nunca_zero(client: TestClient, headers):
    p = _painel(client, headers, date(2032, 1, 1), date(2032, 1, 31))
    for id_ in ("F-01", "P-01", "P-02", "T-03", "T-04", "L-01", "L-04", "L-05"):
        assert (p[id_]["valor"], p[id_]["situacao"]) == (None, "sem_dados"), id_
    assert p["L-02"]["situacao"] != "sem_dados"          # contagem: zero é valor real


# -----------------------------------------------------------------------------
# Parâmetros e acesso
# -----------------------------------------------------------------------------

def test_periodo_padrao_e_o_mes_corrente(client: TestClient, headers):
    corpo = client.get(ROTA, headers=headers).json()
    assert corpo["periodo"]["inicio"] == hoje().replace(day=1).isoformat()
    fim = date.fromisoformat(corpo["periodo"]["fim"])
    assert fim.month == hoje().month and (fim + timedelta(days=1)).day == 1


@pytest.mark.parametrize(("inicio", "fim", "status"), [
    ("2031-03-31", "2031-03-01", 422),       # início depois do fim
    ("2030-01-01", "2030-12-31", 200),       # 365 dias
    ("2028-01-01", "2028-12-31", 200),       # 366 dias (ano bissexto): o limite
    ("2028-01-01", "2029-01-01", 422),       # 367 dias
    ("9999-12-31", "9999-12-31", 422),       # o dia seguinte ao fim estouraria o calendário
])
def test_limites_do_periodo(client: TestClient, headers, inicio, fim, status):
    assert client.get(ROTA, params={"inicio": inicio, "fim": fim}, headers=headers).status_code == status


def test_periodo_segue_o_fuso_de_brasilia(client: TestClient, headers):
    """01/05/2033 02:00 UTC ainda é 30/04 em Brasília: o acesso conta em abril, não em maio."""
    db = SessionLocal()
    try:
        gestor = db.query(Usuario).filter(Usuario.perfil == "gestor").first()
        db.add(AuditLog(ocorrido_em=datetime(2033, 5, 1, 2, 0, tzinfo=timezone.utc), usuario_id=gestor.id,
                        acao="visualizou_curriculo", entidade="candidatos", registro_id=1))
        db.commit()
    finally:
        db.close()
    assert _painel(client, headers, date(2033, 4, 1), date(2033, 4, 30))["L-04"]["valor"] == 1.0
    assert _painel(client, headers, date(2033, 5, 1), date(2033, 5, 31))["L-04"]["valor"] is None


def test_p02_usa_o_mes_inteiro_mesmo_com_periodo_parcial(client: TestClient, headers):
    db = SessionLocal()
    try:
        fornecedor_id = db.query(Fornecedor.id).first()[0]
        db.add(HistoricoEntrega(fornecedor_id=fornecedor_id, dias_atraso=3, tipo_insumo="areia",
                                mes_referencia=date(2034, 6, 1)))
        db.commit()
    finally:
        db.close()
    assert _painel(client, headers, date(2034, 6, 10), date(2034, 6, 20))["P-02"]["valor"] == 3.0


def test_l04_sem_desvio_fica_na_meta(client: TestClient, headers):
    db = SessionLocal()
    try:
        gestor = db.query(Usuario).filter(Usuario.perfil == "gestor").first()
        quando = datetime(2035, 2, 10, 15, 0, tzinfo=timezone.utc)
        for _ in range(4):
            db.add(AuditLog(ocorrido_em=quando, usuario_id=gestor.id, acao="visualizou_curriculo",
                            entidade="candidatos", registro_id=1))
        db.add(AuditLog(ocorrido_em=quando, usuario_id=None, acao="visualizou_curriculo",   # sem autor: fora
                        entidade="candidatos", registro_id=1))
        db.commit()
    finally:
        db.close()
    l04 = _painel(client, headers, date(2035, 2, 1), date(2035, 2, 28))["L-04"]
    assert (l04["valor"], l04["situacao"]) == (4.0, "na_meta")
    assert "None" not in l04["detalhe"]["por_usuario_id"]


def test_so_o_gestor_ve(client: TestClient, headers_operador, headers_rh):
    assert client.get(ROTA, headers=headers_operador).status_code == 403
    assert client.get(ROTA, headers=headers_rh).status_code == 403
    assert client.get(ROTA).status_code in (401, 403)


def test_meta_do_t04_bate_com_o_sla_do_catalogo():
    """A meta exibida no painel cita os mesmos prazos que o sistema calcula (05 §5.2, gov-8)."""
    from app.services.chamados import PRAZO_POR_PRIORIDADE
    from app.services.indicadores import META_T04

    rotulos = {"critica": "crítica", "alta": "alta", "media": "média", "baixa": "baixa"}
    for prioridade, prazo in PRAZO_POR_PRIORIDADE.items():
        horas = int(prazo.total_seconds() // 3600)
        assert f"{rotulos[prioridade]} {horas} h" in META_T04, prioridade

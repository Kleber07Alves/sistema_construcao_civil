"""
Data e autor nos registros (achado A-04, passo aud-1).

O autor vem da sessão da requisição (usuario_atual grava o id em db.info) e o listener
before_flush de app/models/rastreio.py preenche criado_por_id / atualizado_por_id.
"""
from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
import time
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.models import Candidato, Fornecedor, Obra, Pedido, Usuario, Vaga
from app.seed import EMAIL_GESTOR_DEMO, EMAIL_OPERADOR_DEMO, EMAIL_RH_DEMO
from app.services.privacidade import aplicar_retencao, anonimizar_candidato, hoje, somar_meses

BACKEND = Path(__file__).resolve().parents[1]
REVISAO_ANTERIOR = "b7e4c2a91d05"
REVISAO_NOVA = "c3d8f1e27a64"
COLUNAS = {"criado_em", "atualizado_em", "criado_por_id", "atualizado_por_id"}
TABELAS = ("usuarios", "obras", "fornecedores", "historico_entregas", "pedidos", "vagas", "candidatos")


def _id_usuario(email: str) -> int:
    db = SessionLocal()
    try:
        return db.query(Usuario.id).filter(Usuario.email == email).scalar()
    finally:
        db.close()


def _carregar(modelo, ident: int):
    db = SessionLocal()
    try:
        return db.get(modelo, ident)
    finally:
        db.close()


VAGA = {"titulo": "Vaga Rastreio", "tipo_obra": "residencial", "requisitos": "alvenaria", "habilidades": "alvenaria"}


# -----------------------------------------------------------------------------
# Autor e datas via API
# -----------------------------------------------------------------------------

def test_criacao_registra_autor_e_datas_por_perfil(client: TestClient, headers, headers_rh, headers_operador):
    gestor, rh, operador = (_id_usuario(e) for e in (EMAIL_GESTOR_DEMO, EMAIL_RH_DEMO, EMAIL_OPERADOR_DEMO))

    vaga = client.post("/rh/vagas", json=VAGA, headers=headers)
    assert vaga.status_code == 201
    candidato = client.post("/rh/candidatos", json={"nome": "Autor Rh", "email": "autor.rh@example.com"}, headers=headers_rh)
    assert candidato.status_code == 201
    obra = client.post("/core/obras", json={"nome": "Obra Rastreio", "endereco": "Rua Teste, 1"}, headers=headers_operador)
    assert obra.status_code == 201

    for modelo, ident, autor in ((Vaga, vaga.json()["id"], gestor),
                                 (Candidato, candidato.json()["id"], rh),
                                 (Obra, obra.json()["id"], operador)):
        registro = _carregar(modelo, ident)
        assert registro.criado_por_id == autor
        assert registro.atualizado_por_id == autor
        assert registro.criado_em is not None and registro.atualizado_em is not None


def test_pedido_do_operador_registra_autor(client: TestClient, headers_operador):
    operador = _id_usuario(EMAIL_OPERADOR_DEMO)
    db = SessionLocal()
    try:
        fornecedor_id = db.query(Fornecedor.id).first()[0]
        obra_id = db.query(Obra.id).first()[0]
    finally:
        db.close()
    r = client.post("/logistico/pedidos", json={
        "data_pedido": date.today().isoformat(), "data_prevista": date.today().isoformat(),
        "tipo_insumo": "cimento", "fornecedor_id": fornecedor_id, "obra_id": obra_id,
    }, headers=headers_operador)
    assert r.status_code == 201
    assert _carregar(Pedido, r.json()["id"]).criado_por_id == operador


def test_alteracao_troca_so_o_autor_da_alteracao(client: TestClient, headers, headers_rh):
    gestor, rh = _id_usuario(EMAIL_GESTOR_DEMO), _id_usuario(EMAIL_RH_DEMO)
    vaga_id = client.post("/rh/vagas", json=VAGA, headers=headers).json()["id"]
    antes = _carregar(Vaga, vaga_id)

    time.sleep(0.01)
    r = client.put(f"/rh/vagas/{vaga_id}", json={"status": "pausada"}, headers=headers_rh)
    assert r.status_code == 200

    depois = _carregar(Vaga, vaga_id)
    assert depois.criado_por_id == gestor
    assert depois.atualizado_por_id == rh
    assert depois.criado_em == antes.criado_em
    assert depois.atualizado_em > antes.atualizado_em


def test_put_sem_mudanca_nao_conta_como_alteracao(client: TestClient, headers, headers_rh):
    gestor = _id_usuario(EMAIL_GESTOR_DEMO)
    vaga_id = client.post("/rh/vagas", json=VAGA, headers=headers).json()["id"]
    antes = _carregar(Vaga, vaga_id)
    assert client.put(f"/rh/vagas/{vaga_id}", json={"titulo": VAGA["titulo"]}, headers=headers_rh).status_code == 200
    depois = _carregar(Vaga, vaga_id)
    assert depois.atualizado_por_id == gestor and depois.atualizado_em == antes.atualizado_em


def test_api_nao_expoe_colunas_de_rastreio(client: TestClient, headers):
    for rota in ("/rh/vagas", "/rh/candidatos", "/core/obras", "/logistico/fornecedores", "/logistico/pedidos", "/core/usuarios"):
        r = client.get(rota, headers=headers)
        assert r.status_code == 200, rota
        for item in r.json():
            assert not (COLUNAS & item.keys()), rota


# -----------------------------------------------------------------------------
# Gravações do sistema (sem usuário)
# -----------------------------------------------------------------------------

def test_seed_tem_datas_e_autor_nulo(client: TestClient):
    # Só registros conhecidos do seed: o banco de testes é compartilhado.
    db = SessionLocal()
    try:
        seed = [
            *db.query(Usuario).filter(Usuario.email.in_([EMAIL_GESTOR_DEMO, EMAIL_OPERADOR_DEMO, EMAIL_RH_DEMO])),
            *db.query(Candidato).filter(Candidato.email.in_(["maria@email.com", "carlos@email.com"])),
        ]
        assert len(seed) == 5
        for registro in seed:
            assert registro.criado_por_id is None, registro
            assert registro.criado_em is not None and registro.atualizado_em is not None
    finally:
        db.close()


def test_criacao_usa_o_mesmo_instante_nas_duas_datas(client: TestClient, headers):
    vaga = _carregar(Vaga, client.post("/rh/vagas", json=VAGA, headers=headers).json()["id"])
    assert vaga.criado_em == vaga.atualizado_em


def test_job_de_retencao_grava_sistema_como_autor_e_mantem_o_criador(client: TestClient, headers_rh):
    rh = _id_usuario(EMAIL_RH_DEMO)
    ident = client.post("/rh/candidatos", json={"nome": "Vai Vencer", "email": "vai.vencer@example.com"},
                        headers=headers_rh).json()["id"]
    db = SessionLocal()
    try:
        c = db.get(Candidato, ident)
        c.retencao_ate = somar_meses(hoje(), -1)
        db.commit()
        antes = c.atualizado_em
        time.sleep(0.01)
        aplicar_retencao(db, hoje())
        db.refresh(c)
        assert c.anonimizado_em is not None
        assert c.criado_por_id == rh          # quem cadastrou continua registrado
        assert c.atualizado_por_id is None    # a última alteração foi do sistema
        assert c.atualizado_em > antes
    finally:
        db.close()


def test_anonimizacao_em_sessao_com_usuario_registra_o_usuario(client: TestClient):
    # Caminho do priv-6 (exclusão a pedido): a sessão terá o usuário da requisição.
    gestor = _id_usuario(EMAIL_GESTOR_DEMO)
    db = SessionLocal()
    try:
        c = Candidato(nome="Pedido Titular", email="pedido.titular@example.com")
        db.add(c)
        db.commit()
        db.info["usuario_id"] = gestor
        anonimizar_candidato(c)
        db.commit()
        db.refresh(c)
        assert c.criado_por_id is None and c.atualizado_por_id == gestor
    finally:
        db.close()


# -----------------------------------------------------------------------------
# Migração Alembic real (subprocesso) em SQLite temporário
# -----------------------------------------------------------------------------

def _alembic(db: Path, *args: str) -> None:
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{db.as_posix()}", "ENVIRONMENT": "test"}
    r = subprocess.run([sys.executable, "-m", "alembic", *args], cwd=BACKEND, env=env,
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr


def _colunas(con: sqlite3.Connection, tabela: str) -> dict[str, int]:
    return {linha[1]: linha[3] for linha in con.execute(f"PRAGMA table_info({tabela})")}


def _indices(con: sqlite3.Connection, tabela: str) -> set[str]:
    return {linha[1] for linha in con.execute(f"PRAGMA index_list({tabela})") if not linha[1].startswith("sqlite_autoindex")}


def test_migracao_preenche_existentes_e_volta(tmp_path: Path):
    db = tmp_path / "rastreio.db"
    # adc70d0a3759 usa ALTER COLUMN (não roda em SQLite): parte do 001 e marca como aplicada.
    _alembic(db, "upgrade", "001")
    _alembic(db, "stamp", "adc70d0a3759")
    _alembic(db, "upgrade", REVISAO_ANTERIOR)
    with sqlite3.connect(db) as con:
        con.execute("INSERT INTO obras (nome, endereco, status, prioridade) VALUES ('Obra Antiga', 'Rua A', 'em_andamento', 'media')")
        indices_antes = {t: _indices(con, t) for t in TABELAS}
        fks_pedidos_antes = sorted(r[2] for r in con.execute("PRAGMA foreign_key_list(pedidos)"))

    _alembic(db, "upgrade", REVISAO_NOVA)
    with sqlite3.connect(db) as con:
        for tabela in TABELAS:
            colunas = _colunas(con, tabela)
            assert COLUNAS <= colunas.keys(), tabela
            assert colunas["criado_em"] == colunas["atualizado_em"] == 1, tabela
            assert colunas["criado_por_id"] == colunas["atualizado_por_id"] == 0, tabela
            assert _indices(con, tabela) == indices_antes[tabela], tabela   # recriar não perde índices
        nome, criado, atualizado, autor = con.execute(
            "SELECT nome, criado_em, atualizado_em, criado_por_id FROM obras").fetchone()
        assert nome == "Obra Antiga" and criado and atualizado and autor is None
        fks = sorted(r[2] for r in con.execute("PRAGMA foreign_key_list(pedidos)"))
        assert fks == sorted(fks_pedidos_antes + ["usuarios", "usuarios"])

    _alembic(db, "downgrade", REVISAO_ANTERIOR)
    with sqlite3.connect(db) as con:
        for tabela in TABELAS:
            assert not (COLUNAS & _colunas(con, tabela).keys()), tabela
            assert _indices(con, tabela) == indices_antes[tabela], tabela
        assert con.execute("SELECT nome FROM obras").fetchall() == [("Obra Antiga",)]
        assert sorted(r[2] for r in con.execute("PRAGMA foreign_key_list(pedidos)")) == fks_pedidos_antes


# -----------------------------------------------------------------------------
# Demais tabelas e recálculo automático
# -----------------------------------------------------------------------------

def _fornecedor_e_obra() -> tuple[int, int]:
    db = SessionLocal()
    try:
        return db.query(Fornecedor.id).first()[0], db.query(Obra.id).first()[0]
    finally:
        db.close()


def test_fornecedor_e_historico_registram_autor(client: TestClient, headers, headers_operador):
    gestor, operador = _id_usuario(EMAIL_GESTOR_DEMO), _id_usuario(EMAIL_OPERADOR_DEMO)
    f = client.post("/logistico/fornecedores", json={"nome": "Fornecedor Rastreio", "contato": "contato@example.com"},
                    headers=headers)
    assert f.status_code == 201
    assert _carregar(Fornecedor, f.json()["id"]).criado_por_id == gestor

    h = client.post("/logistico/historico", json={
        "fornecedor_id": f.json()["id"], "dias_atraso": 2, "tipo_insumo": "cimento",
        "mes_referencia": date.today().replace(day=1).isoformat(),
    }, headers=headers_operador)
    assert h.status_code == 201, h.text
    from app.models import HistoricoEntrega
    assert _carregar(HistoricoEntrega, h.json()["id"]).criado_por_id == operador


def test_usuario_criado_e_editado_pelo_gestor(client: TestClient, headers):
    gestor = _id_usuario(EMAIL_GESTOR_DEMO)
    r = client.post("/core/usuarios", json={"nome": "Novo Usuario", "email": "novo.usuario@example.com",
                                            "perfil": "operador", "senha": "senha-de-teste-123"}, headers=headers)
    assert r.status_code == 201, r.text
    novo = _carregar(Usuario, r.json()["id"])
    assert novo.criado_por_id == gestor

    # FK para a própria tabela: o gestor edita o próprio registro
    assert client.put(f"/core/usuarios/{gestor}", json={"nome": "Gestor Editado"}, headers=headers).status_code == 200
    proprio = _carregar(Usuario, gestor)
    assert proprio.atualizado_por_id == gestor
    client.put(f"/core/usuarios/{gestor}", json={"nome": "Gestor"}, headers=headers)


def test_recalculo_automatico_nao_troca_o_autor_humano(client: TestClient, headers, headers_operador):
    operador = _id_usuario(EMAIL_OPERADOR_DEMO)
    fornecedor_id, obra_id = _fornecedor_e_obra()
    hoje_ = date.today()
    r = client.post("/logistico/pedidos", json={
        "data_pedido": hoje_.isoformat(), "data_prevista": hoje_.isoformat(),
        "tipo_insumo": "areia", "fornecedor_id": fornecedor_id, "obra_id": obra_id,
    }, headers=headers_operador)
    assert r.status_code == 201
    pedido_id = r.json()["id"]
    antes_pedido = _carregar(Pedido, pedido_id)
    antes_fornecedor = _carregar(Fornecedor, fornecedor_id)

    # O gestor registra um histórico: o recálculo regrava risco do pedido e taxas do fornecedor.
    time.sleep(0.01)
    h = client.post("/logistico/historico", json={
        "fornecedor_id": fornecedor_id, "dias_atraso": 30, "tipo_insumo": "areia",
        "mes_referencia": hoje_.replace(day=1).isoformat(),
    }, headers=headers)
    assert h.status_code == 201
    assert client.post("/logistico/recalcular-alertas", headers=headers).status_code == 200

    depois_pedido = _carregar(Pedido, pedido_id)
    depois_fornecedor = _carregar(Fornecedor, fornecedor_id)
    assert depois_pedido.atualizado_por_id == operador
    assert depois_pedido.atualizado_em == antes_pedido.atualizado_em
    assert depois_fornecedor.atualizado_por_id == antes_fornecedor.atualizado_por_id
    assert depois_fornecedor.atualizado_em == antes_fornecedor.atualizado_em


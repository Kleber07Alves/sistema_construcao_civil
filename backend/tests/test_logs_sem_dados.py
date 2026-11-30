"""
Logs da aplicação sem dado pessoal (correção do achado A-25; LGPD arts. 6º III e 46; ISO 27002 8.15).

Regra: log de erro traz só o tipo e o ponto do código (`descrever_erro`), nunca a mensagem nem o
traceback — a mensagem pode trazer e-mail (SMTP), valores de SQL (DETAIL do Postgres) ou texto do PDF.

1. Guarda estática (AST) sobre todo `backend/app/`: quebra se alguém voltar a usar `logger.exception`,
   `exc_info=` ou passar a exceção crua como argumento de log.
2. Testes de comportamento: cada ponto corrigido, com uma exceção que carrega um marcador.
"""
from __future__ import annotations

import ast
import logging
from pathlib import Path

import pytest

import app.jobs as jobs
import app.main as principal
from app.config import settings
from app.observabilidade import descrever_erro
from app.schemas import EmailAlerta
from app.services import notifications, rh_nlp

MARCADOR = "pii@exemplo.com"
PASTA_APP = Path(__file__).resolve().parents[1] / "app"
METODOS_LOG = {"debug", "info", "warning", "error", "critical", "log", "exception"}
NOMES_PADRAO_DE_EXCECAO = {"exc", "e", "erro", "err", "ex"}
FUNCOES_DE_TRACEBACK = {"print_exc", "format_exc", "print_exception", "format_exception"}
CHAMADAS_SEGURAS = {"descrever_erro", "onde", "type"}   # tipo e local: nunca a mensagem


# -----------------------------------------------------------------------------
# 1. Guarda estática
# -----------------------------------------------------------------------------

def _receptor_de_log(func: ast.expr) -> bool:
    """logger.x, log.x, self._logger.x, logging.x, logging.getLogger(...).x"""
    if not (isinstance(func, ast.Attribute) and func.attr in METODOS_LOG):
        return False
    alvo = func.value
    if isinstance(alvo, ast.Call):                                 # logging.getLogger(...).error(...)
        return isinstance(alvo.func, ast.Attribute) and alvo.func.attr == "getLogger"
    nome = alvo.attr if isinstance(alvo, ast.Attribute) else getattr(alvo, "id", "")
    return nome.lower().lstrip("_").endswith(("log", "logger", "logging"))


def _chamadas_de_log(arvore: ast.AST):
    for no in ast.walk(arvore):
        if isinstance(no, ast.Call) and _receptor_de_log(no.func):
            yield no


def _usa_excecao_crua(no: ast.AST, nomes: set[str]) -> str | None:
    """Procura o nome da exceção em qualquer parte do argumento (f-string, str(exc), exc.args...),
    exceto dentro de descrever_erro(...) ou type(...)."""
    if isinstance(no, ast.Call) and isinstance(no.func, ast.Name) and no.func.id in CHAMADAS_SEGURAS:
        return None
    if isinstance(no, ast.Name) and no.id in nomes:
        return no.id
    for filho in ast.iter_child_nodes(no):
        achado = _usa_excecao_crua(filho, nomes)
        if achado:
            return achado
    return None


def _violacoes_no_codigo(fonte: str, nome_arquivo: str) -> list[str]:
    arvore = ast.parse(fonte, filename=nome_arquivo)
    nomes = NOMES_PADRAO_DE_EXCECAO | {h.name for h in ast.walk(arvore) if isinstance(h, ast.ExceptHandler) and h.name}
    achadas = []
    for chamada in _chamadas_de_log(arvore):
        local = f"{nome_arquivo}:{chamada.lineno}"
        if chamada.func.attr == "exception":
            achadas.append(f"{local} usa logger.exception (traceback com a mensagem)")
        if any(k.arg in {"exc_info", "stack_info"} or k.arg is None for k in chamada.keywords):
            achadas.append(f"{local} usa exc_info/stack_info (ou **kwargs que podem trazê-los)")
        for arg in [*chamada.args, *(k.value for k in chamada.keywords)]:
            nome = _usa_excecao_crua(arg, nomes)
            if nome:
                achadas.append(f"{local} usa a exceção '{nome}' (use descrever_erro)")
    for no in ast.walk(arvore):
        if isinstance(no, ast.Call):
            f = no.func
            if isinstance(f, ast.Attribute) and f.attr in FUNCOES_DE_TRACEBACK:
                achadas.append(f"{nome_arquivo}:{no.lineno} usa traceback.{f.attr}")
            if isinstance(f, ast.Name) and f.id == "print":
                nome = next((n for a in no.args if (n := _usa_excecao_crua(a, nomes))), None)
                if nome:
                    achadas.append(f"{nome_arquivo}:{no.lineno} imprime a exceção '{nome}'")
    return achadas


def _violacoes() -> list[str]:
    achadas = []
    for arquivo in sorted(PASTA_APP.rglob("*.py")):
        achadas += _violacoes_no_codigo(arquivo.read_text(encoding="utf-8"), str(arquivo.relative_to(PASTA_APP.parent)))
    return [a for a in achadas if not _excecao_permitida(a)]


# criar_gestor.py é comando de terminal: imprime para o próprio gestor a mensagem de ValueError escrita
# pelo código (não é log de aplicação) — decisão registrada na Rodada 45
PERMITIDAS = ("app/criar_gestor.py", "app\\criar_gestor.py")


def _excecao_permitida(violacao: str) -> bool:
    return violacao.startswith(PERMITIDAS) and "imprime" in violacao


def test_nenhum_log_registra_a_mensagem_de_uma_excecao():
    violacoes = _violacoes()
    assert not violacoes, "Logs que podem levar dado pessoal:\n" + "\n".join(violacoes)


@pytest.mark.parametrize("trecho", [
    "try:\n    pass\nexcept Exception as falha:\n    logger.error(f'x {falha}')",
    "try:\n    pass\nexcept Exception as exc:\n    logger.error('%s', str(exc))",
    "try:\n    pass\nexcept Exception as exc:\n    logger.error('%s', exc.args)",
    "try:\n    pass\nexcept Exception as exc:\n    log.warning('%s', exc)",
    "try:\n    pass\nexcept Exception as exc:\n    logging.getLogger(__name__).error(exc)",
    "logger.exception('x')",
    "logger.error('x', exc_info=True)",
    "logger.error('x', **extra)",
    "import traceback\ntraceback.print_exc()",
    "try:\n    pass\nexcept Exception as exc:\n    print(exc)",
])
def test_a_guarda_detecta_cada_forma_de_vazar(trecho):
    assert _violacoes_no_codigo(trecho, "trecho.py"), trecho


@pytest.mark.parametrize("trecho", [
    "try:\n    pass\nexcept Exception as exc:\n    logger.error('falhou: %s', descrever_erro(exc))",
    "try:\n    pass\nexcept Exception as exc:\n    logger.warning('tipo %s', type(exc).__name__)",
    "logger.info('Seed: %d candidato(s) criado(s).', total)",
])
def test_a_guarda_aceita_o_padrao_seguro(trecho):
    assert not _violacoes_no_codigo(trecho, "trecho.py"), trecho


def test_a_guarda_estatica_enxerga_alguma_coisa():
    """Se a pasta mudar de lugar, a guarda não pode passar por não achar nada."""
    total = sum(1 for f in PASTA_APP.rglob("*.py")
                for _ in _chamadas_de_log(ast.parse(f.read_text(encoding="utf-8"))))
    assert total >= 20


def test_descrever_erro_tem_tipo_e_local_mas_nao_a_mensagem():
    try:
        raise ValueError(f"falhou para {MARCADOR}")
    except ValueError as exc:
        texto = descrever_erro(exc)
    assert texto.startswith("ValueError em test_logs_sem_dados.py:")
    assert texto.endswith(":test_descrever_erro_tem_tipo_e_local_mas_nao_a_mensagem")
    assert MARCADOR not in texto


# -----------------------------------------------------------------------------
# 2. Comportamento em cada ponto corrigido
# -----------------------------------------------------------------------------

def _explode(*_args, **_kwargs):
    raise RuntimeError(f"DETAIL: Key (email)=({MARCADOR}) already exists.")


def _texto_dos_logs(caplog) -> str:
    return "\n".join(r.getMessage() for r in caplog.records) + "\n".join(
        str(r.exc_info) for r in caplog.records if r.exc_info)


@pytest.mark.parametrize(("job", "alvo"), [
    ("job_diario_retencao", "aplicar_retencao"),
    ("job_mensal_expurgo_auditoria", "expurgar_solicitacoes"),
    ("job_mensal_expurgo_auditoria", "expurgar_chamados"),
    ("job_mensal_expurgo_auditoria", "expurgar_auditoria"),
    ("job_horario_sla", "verificar_sla"),
])
def test_jobs_registram_so_tipo_e_local(monkeypatch, caplog, job, alvo):
    monkeypatch.setattr(jobs, alvo, _explode)
    caplog.set_level(logging.INFO)
    getattr(jobs, job)()
    texto = _texto_dos_logs(caplog)
    assert "RuntimeError em test_logs_sem_dados.py:" in texto   # ponto do projeto mais interno (o _explode)
    assert MARCADOR not in texto
    assert not any(r.exc_info for r in caplog.records)


def test_falha_de_smtp_nao_registra_destinatario_nem_mensagem(monkeypatch, caplog):
    import smtplib

    class SMTPRecusa:
        def __init__(self, *a, **k):
            raise smtplib.SMTPRecipientsRefused({MARCADOR: (550, b"user unknown")})

    for campo, valor in (("smtp_host", "smtp.exemplo.com"), ("smtp_user", "u"), ("smtp_password", "p")):
        monkeypatch.setattr(settings, campo, valor)
    monkeypatch.setattr(notifications.smtplib, "SMTP", SMTPRecusa)
    caplog.set_level(logging.INFO)
    ok = notifications.enviar_email_real(EmailAlerta(assunto="Alerta de pedido #7", destinatario=MARCADOR, corpo="x"))
    texto = _texto_dos_logs(caplog)
    assert ok is False
    assert "SMTPRecipientsRefused" in texto and "Alerta de pedido #7" in texto
    assert MARCADOR not in texto


def test_falha_ao_ler_pdf_nao_registra_o_texto(monkeypatch, caplog):
    def abrir(*_a, **_k):
        raise RuntimeError(f"página 1: {MARCADOR}")

    monkeypatch.setattr(rh_nlp.fitz, "open", abrir)
    caplog.set_level(logging.INFO)
    assert rh_nlp.extrair_texto_pdf(b"%PDF-1.4") == ""
    texto = _texto_dos_logs(caplog)
    assert "RuntimeError em " in texto and MARCADOR not in texto


def test_falha_do_seed_nao_registra_mensagem_nem_traceback(monkeypatch, caplog):
    monkeypatch.setattr(principal.settings, "environment", "development")
    monkeypatch.setattr(principal, "criar_dados_iniciais", _explode)
    caplog.set_level(logging.INFO)
    principal._executar_seed()
    texto = _texto_dos_logs(caplog)
    assert "Seed falhou" in texto and "RuntimeError em " in texto
    assert MARCADOR not in texto and not any(r.exc_info for r in caplog.records)


def test_job_de_alertas_tambem_trata_o_erro(monkeypatch, caplog):
    monkeypatch.setattr(jobs, "recalcular_alertas", _explode)
    caplog.set_level(logging.INFO)
    jobs.job_diario_alertas()                     # não pode deixar o erro subir para o APScheduler
    texto = _texto_dos_logs(caplog)
    assert "RuntimeError em test_logs_sem_dados.py:" in texto and MARCADOR not in texto


def test_descrever_erro_mostra_o_tipo_da_causa():
    try:
        try:
            raise KeyError(MARCADOR)
        except KeyError as interno:
            raise RuntimeError("embrulho") from interno
    except RuntimeError as exc:
        texto = descrever_erro(exc)
    assert texto.startswith("RuntimeError (causa: KeyError) em ") and MARCADOR not in texto


def test_onde_prefere_o_ponto_do_app_ao_da_biblioteca():
    from app.observabilidade import onde

    codigo = compile("import json\ndef ler():\n    return json.loads('{')\n", "/srv/app/modulo_fake.py", "exec")
    escopo: dict = {}
    exec(codigo, escopo)
    try:
        escopo["ler"]()
    except ValueError as exc:
        assert onde(exc) == "modulo_fake.py:3:ler"

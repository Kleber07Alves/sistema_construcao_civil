"""
_util.py — ajudantes dos scripts de backup e restauração (passo ops-2; achado A-10).

URLs e senha chegam só por VARIÁVEL DE AMBIENTE (URL_ALVO, URL_A, URL_B, BACKUP_SENHA), nunca por
argumento: assim não aparecem na lista de processos nem no histórico do shell. As ferramentas do
PostgreSQL recebem a conexão pelas variáveis PG*. Mensagens de erro nunca repetem a URL (pode ter senha).

Comandos:
  pgenv             imprime `export PG...=...` para a URL em URL_ALVO (para `eval` no bash); sai 1 se inválida
  sqlalchemy        imprime a URL em URL_ALVO no formato postgresql+psycopg2://
  mesmo_banco       sai 0 se URL_A e URL_B são o mesmo banco, 1 se diferentes, 2 se alguma é inválida
  vazio             sai 0 se o banco em URL_ALVO não tem tabelas, 1 se tem, 2 em erro
  assinar ARQ [NOME] grava NOME.hmac (padrão ARQ): sal + HMAC-SHA256 com chave PBKDF2 de BACKUP_SENHA
  conferir ARQ      sai 0 só se ARQ.hmac confere (arquivo íntegro e gerado por quem tem a senha)
  rotacionar DIR    mantém o backup mais recente de cada um dos 7 últimos dias e de cada um dos 4 últimos
                    domingos (lgpd/05 OT-09)
  contagens         imprime "tabela=linhas" do banco em URL_ALVO (sem conteúdo)
  pos_restauracao   reaplica retenção e expurgos no banco do DATABASE_URL (lgpd/05 §6.3); rodar de backend/
"""
from __future__ import annotations

import hashlib
import hmac
import os
import shlex
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

# O libpq (usado também pelo psycopg2) lê PG* do ambiente para tudo o que a URL não define: apaga todas,
# para que a conexão use só a URL (mesma regra do comum.sh)
for _var in [v for v in os.environ if v.startswith("PG")]:
    del os.environ[_var]

PADRAO_NOME = "construcao-%Y%m%dT%H%M%SZ.dump.enc"
MANTER_DIAS = 7
MANTER_DOMINGOS = 4
DOMINGO = 6
LOCAIS = {"localhost", "127.0.0.1", "::1"}


def _sair(msg: str, codigo: int = 1) -> None:
    print(f"[backup] ERRO: {msg}", file=sys.stderr)
    sys.exit(codigo)


def _env(variavel: str) -> str:
    valor = os.environ.get(variavel, "")
    if not valor:
        _sair(f"variável {variavel} não definida")
    return valor


def _partes(url: str) -> dict[str, str]:
    """Separa a URL nas variáveis PG*. Erro com mensagem genérica: nunca ecoa trechos da URL."""
    try:
        u = urlsplit(url)
        porta = u.port
        consulta = parse_qs(u.query)
    except ValueError:
        _sair("URL do banco inválida (se a senha tiver / # ? @ ou %, codifique-a: %2F %23 %3F %40 %25)")
    if u.scheme.split("+")[0] not in ("postgresql", "postgres"):
        _sair("a URL precisa ser de um banco PostgreSQL")
    partes = {
        "PGHOST": u.hostname or "",
        "PGPORT": str(porta or 5432),
        "PGUSER": unquote(u.username or ""),
        "PGPASSWORD": unquote(u.password or ""),
        "PGDATABASE": unquote(u.path.lstrip("/")),
        "PGSSLMODE": consulta.get("sslmode", [""])[0],
        "PGCHANNELBINDING": consulta.get("channel_binding", [""])[0],
    }
    if not partes["PGHOST"] or not partes["PGDATABASE"] or "host" in consulta:
        _sair("a URL precisa ter host e nome do banco explícitos (sem host na query string)")
    return partes


def pgenv() -> None:
    for chave, valor in _partes(_env("URL_ALVO")).items():
        if valor:
            print(f"export {chave}={shlex.quote(valor)}")


def _sqla(url: str) -> str:
    _partes(url)                                         # valida antes de converter
    return "postgresql+psycopg2://" + url.split("://", 1)[1]


def sqlalchemy() -> None:
    print(_sqla(_env("URL_ALVO")))


def _identidade(url: str) -> tuple[str, str, str]:
    p = _partes(url)
    host = p["PGHOST"].lower().replace("-pooler.", ".")   # Neon: o pooler é o mesmo banco
    return ("localhost" if host in LOCAIS else host), p["PGPORT"], p["PGDATABASE"]


def mesmo_banco() -> None:
    try:
        a, b = _identidade(_env("URL_A")), _identidade(_env("URL_B"))
    except SystemExit:
        sys.exit(2)
    sys.exit(0 if a == b else 1)


def _engine(url_sqla: str):
    from sqlalchemy import create_engine
    return create_engine(url_sqla, hide_parameters=True)


def vazio() -> None:
    from sqlalchemy import inspect
    try:
        engine = _engine(_sqla(_env("URL_ALVO")))
        with engine.connect() as conexao:
            tabelas = inspect(conexao).get_table_names()
        engine.dispose()
    except SystemExit:
        sys.exit(2)
    except Exception as exc:  # noqa: BLE001 — só o tipo, nunca a mensagem (pode citar host/usuário)
        _sair(f"não foi possível consultar o destino ({type(exc).__name__})", 2)
    sys.exit(0 if not tabelas else 1)


ITERACOES_HMAC = 200_000          # mesmo custo do PBKDF2 da cifra: o .hmac não barateia adivinhar a senha


def _chave_hmac(sal: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", _env("BACKUP_SENHA").encode(), b"ops-2/hmac/" + sal, ITERACOES_HMAC)


def _hmac_de(arquivo: Path, sal: bytes) -> str:
    mac = hmac.new(_chave_hmac(sal), digestmod=hashlib.sha256)
    with arquivo.open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            mac.update(bloco)
    return mac.hexdigest()


def assinar(arquivo: str, destino: str | None = None) -> None:
    """Grava <destino ou arquivo>.hmac no formato "sal hmac nome" (sal aleatório de 16 bytes)."""
    p = Path(arquivo)
    nome = Path(destino or arquivo).name
    sal = os.urandom(16)
    Path(f"{destino or arquivo}.hmac").write_text(f"{sal.hex()} {_hmac_de(p, sal)} {nome}\n", encoding="ascii")


def conferir(arquivo: str) -> None:
    assinatura = Path(f"{arquivo}.hmac")
    if not assinatura.exists():
        _sair("assinatura .hmac não encontrada")
    try:
        sal_hex, esperado, _ = assinatura.read_text(encoding="ascii").split()
        sal = bytes.fromhex(sal_hex)
    except ValueError:
        _sair("assinatura .hmac em formato inválido")
    if not hmac.compare_digest(esperado, _hmac_de(Path(arquivo), sal)):
        _sair("assinatura não confere: arquivo corrompido, alterado ou senha errada")


def _data(arquivo: Path) -> datetime | None:
    try:
        return datetime.strptime(arquivo.name, PADRAO_NOME)
    except ValueError:
        return None


def rotacionar(pasta: str) -> None:
    # só backups assinados contam: um .enc sem .hmac não pode ser restaurado e não pode ocupar a vaga do dia
    backups = sorted((d, a) for a in Path(pasta).glob("construcao-*.dump.enc")
                     if (d := _data(a)) and Path(f"{a}.hmac").exists())
    mais_recente_do_dia: dict = {}
    for d, a in backups:                                  # em ordem: o último de cada dia vence
        mais_recente_do_dia[d.date()] = a
    dias = sorted(mais_recente_do_dia)
    domingos = [d for d in dias if d.weekday() == DOMINGO]
    manter = {mais_recente_do_dia[d] for d in dias[-MANTER_DIAS:] + domingos[-MANTER_DOMINGOS:]}
    removidos = 0
    for _, arquivo in backups:
        if arquivo not in manter:
            arquivo.unlink()
            Path(f"{arquivo}.hmac").unlink(missing_ok=True)
            removidos += 1
    print(f"rotação: {len(manter)} mantido(s), {removidos} removido(s)")


def _contar(url_sqla: str) -> dict[str, int]:
    from sqlalchemy import inspect, text
    engine = _engine(url_sqla)
    try:
        with engine.connect() as conexao:
            tabelas = sorted(inspect(conexao).get_table_names())
            return {t: conexao.execute(text(f'SELECT count(*) FROM "{t}"')).scalar_one() for t in tabelas}
    finally:
        engine.dispose()


def contagens() -> None:
    for tabela, n in _contar(_sqla(_env("URL_ALVO"))).items():
        print(f"{tabela}={n}")


def pos_restauracao() -> None:
    """Retenção de candidatos + expurgos (pedidos do titular, chamados, trilha) — os mesmos jobs do app."""
    sys.path.insert(0, os.getcwd())                       # chamado de dentro de backend/
    from app.database import SessionLocal
    from app.services.auditoria import expurgar_auditoria
    from app.services.chamados import expurgar_chamados
    from app.services.privacidade import aplicar_retencao, expurgar_solicitacoes

    db = SessionLocal()
    try:
        resultado = aplicar_retencao(db)
        solicitacoes = expurgar_solicitacoes(db)
        chamados = expurgar_chamados(db)
        auditoria = expurgar_auditoria(db)
    finally:
        db.close()
    print(f"retenção reaplicada: {resultado['anonimizados']} anonimizado(s), "
          f"{resultado['base_consentimento']} com base trocada; expurgados: {solicitacoes} pedido(s) de titular, "
          f"{chamados} chamado(s), {auditoria} evento(s) da trilha")
    for tabela, n in _contar(_env("DATABASE_URL")).items():
        print(f"  {tabela}={n}")


if __name__ == "__main__":
    simples = {"pgenv": pgenv, "sqlalchemy": sqlalchemy, "mesmo_banco": mesmo_banco, "vazio": vazio,
               "contagens": contagens, "pos_restauracao": pos_restauracao}
    com_arquivo = {"rotacionar": rotacionar, "assinar": assinar, "conferir": conferir}
    if len(sys.argv) == 2 and sys.argv[1] in simples:
        simples[sys.argv[1]]()
    elif len(sys.argv) == 4 and sys.argv[1] == "assinar":
        assinar(sys.argv[2], sys.argv[3])
    elif len(sys.argv) == 3 and sys.argv[1] in com_arquivo:
        com_arquivo[sys.argv[1]](sys.argv[2])
    else:
        _sair(f"uso: _util.py {{{'|'.join(simples)}}} | {{{'|'.join(com_arquivo)}}} ARQUIVO")

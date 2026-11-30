#!/usr/bin/env bash
# comum.sh — funções compartilhadas pelos scripts de backup (passo ops-2; achado A-10).
# Configuração só por variável de ambiente (nunca por argumento): a URL do banco traz senha.
set -euo pipefail
umask 077                                   # backups e assinaturas legíveis só pelo dono

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RAIZ="$(cd "$AQUI/../.." && pwd)"
PYTHON="${PYTHON:-$(command -v python3 || command -v python || true)}"
PG_BIN="${PG_BIN:-}"
export PYTHONIOENCODING=utf-8                # saída do Python em UTF-8 também no Windows

# Variáveis do libpq que poderiam desviar a conexão para outro banco se a URL não as definir
PG_VARIAVEIS=(PGHOST PGHOSTADDR PGPORT PGUSER PGPASSWORD PGDATABASE PGSERVICE PGSERVICEFILE PGPASSFILE
              PGOPTIONS PGSSLMODE PGCHANNELBINDING PGTARGETSESSIONATTRS)

unset "${PG_VARIAVEIS[@]}"                  # nenhum passo (pg_* nem Python) herda conexão do shell

info() { echo "[backup] $*"; }
erro() { echo "[backup] ERRO: $*" >&2; exit 1; }

exigir_var() {
  local v
  for v in "$@"; do
    [ -n "${!v:-}" ] || erro "defina a variável $v (veja docs/operacao/backup-restauracao.md)"
  done
}

# caminho de uma ferramenta do PostgreSQL (PG_BIN, se definido; senão o PATH)
pg() {
  if [ -n "$PG_BIN" ]; then echo "$PG_BIN/$1"; else command -v "$1" || echo "$1"; fi
}

exigir_ferramentas() {
  [ -n "$PYTHON" ] || erro "Python não encontrado (defina PYTHON)"
  command -v openssl >/dev/null || erro "openssl não encontrado"
  # -pbkdf2/-iter exigem OpenSSL 1.1.1+; falhar aqui é melhor que no meio de uma restauração de desastre
  openssl enc -aes-256-cbc -pbkdf2 -iter 1 -pass pass:teste -in /dev/null -out /dev/null 2>/dev/null \
    || erro "o openssl instalado não suporta -pbkdf2 (precisa de OpenSSL 1.1.1 ou mais novo)"
  local f
  for f in "$@"; do "$(pg "$f")" --version >/dev/null 2>&1 || erro "$f não encontrado (instale o cliente do PostgreSQL ou defina PG_BIN)"; done
}

# com_conexao URL comando...  — roda o comando só com as PG* da URL (as herdadas do shell são apagadas)
com_conexao() {
  local url="$1"; shift
  local exports
  exports="$(URL_ALVO="$url" "$PYTHON" "$AQUI/_util.py" pgenv)" || erro "URL do banco inválida; nada foi executado"
  (
    unset "${PG_VARIAVEIS[@]}"
    eval "$exports"
    [ -n "${PGHOST:-}" ] && [ -n "${PGDATABASE:-}" ] || erro "URL sem host ou banco; nada foi executado"
    "$@"
  )
}

CIFRA=(-aes-256-cbc -pbkdf2 -iter 200000 -md sha256)

#!/usr/bin/env bash
# restaurar.sh <arquivo.dump.enc> — restaura um backup (passo ops-2; A-10; lgpd/05 §6).
#
#   RESTAURAR_DATABASE_URL  banco de DESTINO
#   BACKUP_SENHA            senha da criptografia
#   CONFIRMAR_RESTAURACAO   precisa ser "sim"
#   RESTAURAR_SOBRE_ORIGEM  "sim" só na restauração de desastre sobre um banco que JÁ TEM tabelas
#   BACKUP_DATABASE_URL     (opcional) origem; se for o mesmo banco do destino, também exige RESTAURAR_SOBRE_ORIGEM
#
# Proteções: destino com tabelas é recusado (salvo desastre declarado); a assinatura .hmac é conferida antes de
# qualquer escrita; o pg_restore roda numa transação só. Depois, reaplica a retenção e os expurgos ANTES de
# liberar o sistema: dado anonimizado ou eliminado depois da data do backup não volta (lgpd/05 §6.3).
. "$(dirname "${BASH_SOURCE[0]}")/comum.sh"

ARQUIVO="${1:-}"
[ -n "$ARQUIVO" ] && [ -f "$ARQUIVO" ] || erro "uso: restaurar.sh <arquivo.dump.enc>"
exigir_var RESTAURAR_DATABASE_URL BACKUP_SENHA
export BACKUP_SENHA                        # o openssl e o _util.py leem a senha do ambiente
[ "${CONFIRMAR_RESTAURACAO:-}" = "sim" ] \
  || erro "defina CONFIRMAR_RESTAURACAO=sim: a restauração substitui os dados do destino"
exigir_ferramentas pg_restore

SOBRE_ORIGEM="${RESTAURAR_SOBRE_ORIGEM:-}"
if [ -n "${BACKUP_DATABASE_URL:-}" ]; then
  set +e; URL_A="$BACKUP_DATABASE_URL" URL_B="$RESTAURAR_DATABASE_URL" "$PYTHON" "$AQUI/_util.py" mesmo_banco; R=$?; set -e
  [ "$R" -ne 2 ] || erro "URL de origem ou de destino inválida; nada foi executado"
  [ "$R" -ne 0 ] || [ "$SOBRE_ORIGEM" = "sim" ] \
    || erro "o destino é o próprio banco de origem; para restauração de desastre defina também RESTAURAR_SOBRE_ORIGEM=sim"
fi

# destino com tabelas só no desastre declarado (protege de apontar para produção por engano e de sobras
# de um schema mais novo que o --clean não removeria)
set +e; URL_ALVO="$RESTAURAR_DATABASE_URL" "$PYTHON" "$AQUI/_util.py" vazio; R=$?; set -e
[ "$R" -ne 2 ] || erro "não foi possível verificar o destino; nada foi executado"
[ "$R" -eq 0 ] || [ "$SOBRE_ORIGEM" = "sim" ] \
  || erro "o destino já tem tabelas; use um banco vazio ou, na restauração de desastre, RESTAURAR_SOBRE_ORIGEM=sim"

# integridade e autenticidade antes de qualquer escrita no destino
"$PYTHON" "$AQUI/_util.py" conferir "$ARQUIVO" || erro "restauração cancelada; o destino não foi alterado"

info "restaurando $(basename "$ARQUIVO")"
openssl enc -d "${CIFRA[@]}" -pass env:BACKUP_SENHA -in "$ARQUIVO" \
  | com_conexao "$RESTAURAR_DATABASE_URL" bash -c \
      'exec "$0" --clean --if-exists --no-owner --no-privileges --single-transaction --exit-on-error -d "$PGDATABASE"' \
      "$(pg pg_restore)" \
  || erro "falha na restauração; a transação foi desfeita e o destino não foi alterado"
info "dados restaurados"

info "reaplicando retenção e expurgos (lgpd/05 §6.3)"
SQLA_URL="$(URL_ALVO="$RESTAURAR_DATABASE_URL" "$PYTHON" "$AQUI/_util.py" sqlalchemy)"
( cd "$RAIZ/backend" && DATABASE_URL="$SQLA_URL" "$PYTHON" "$AQUI/_util.py" pos_restauracao ) \
  || erro "dados restaurados, MAS a retenção NÃO foi reaplicada: NÃO libere o sistema. Corrija o ambiente (ENVIRONMENT, dependências do backend) e repita só esta etapa como no runbook (docs/operacao/backup-restauracao.md §5.2, passo 4)"
info "ok: restauração concluída. Confira as contagens antes de liberar o sistema aos usuários."

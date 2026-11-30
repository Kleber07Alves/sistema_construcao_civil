#!/usr/bin/env bash
# backup.sh — cópia criptografada do banco, com assinatura e rotação (passo ops-2; A-10; lgpd/05 OT-09).
#
#   BACKUP_DATABASE_URL  banco de origem (aceita postgresql:// ou postgresql+psycopg2://)
#   BACKUP_SENHA         senha da criptografia (16+ caracteres; guardar no cofre de senhas da TI)
#   BACKUP_DIR           pasta dos backups (padrão: <repo>/backups, fora do git)
#
# O dump nunca é gravado em claro: pg_dump → openssl → arquivo. A assinatura .hmac (HMAC-SHA256 com chave
# derivada da senha) prova que o arquivo não foi trocado nem alterado. Rotação: 7 dias + 4 domingos.
. "$(dirname "${BASH_SOURCE[0]}")/comum.sh"

exigir_var BACKUP_DATABASE_URL BACKUP_SENHA
export BACKUP_SENHA                        # o openssl e o _util.py leem a senha do ambiente
[ "${#BACKUP_SENHA}" -ge 16 ] || erro "BACKUP_SENHA precisa ter ao menos 16 caracteres"
exigir_ferramentas pg_dump

DIR="${BACKUP_DIR:-$RAIZ/backups}"
mkdir -p "$DIR"
NOME="construcao-$(date -u +%Y%m%dT%H%M%SZ).dump.enc"
PARCIAL="$DIR/.$NOME.parcial"
trap 'rm -f "$PARCIAL"' EXIT

info "gerando $NOME"
com_conexao "$BACKUP_DATABASE_URL" "$(pg pg_dump)" --format=custom --no-owner --no-privileges \
  | openssl enc "${CIFRA[@]}" -salt -pass env:BACKUP_SENHA -out "$PARCIAL" \
  || erro "falha ao gerar o backup; nenhum arquivo foi mantido"

[ -s "$PARCIAL" ] || erro "backup vazio"
"$PYTHON" "$AQUI/_util.py" assinar "$PARCIAL" "$DIR/$NOME" || erro "falha ao assinar o backup"
mv "$PARCIAL" "$DIR/$NOME"                 # só vira backup "de verdade" depois de assinado
info "ok: $DIR/$NOME ($(wc -c < "$DIR/$NOME") bytes)"

"$PYTHON" "$AQUI/_util.py" rotacionar "$DIR"

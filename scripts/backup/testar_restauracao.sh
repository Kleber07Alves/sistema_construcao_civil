#!/usr/bin/env bash
# testar_restauracao.sh — teste de ponta a ponta do backup e da restauração (passo ops-2; A-10; T-10).
#
# Sobe um PostgreSQL DESCARTÁVEL (initdb/pg_ctl numa porta alta), cria uma origem com as migrações e os
# dados de demonstração, faz o backup, restaura num segundo banco e confere tudo. Nunca toca produção.
#   PG_BIN       pasta com initdb, pg_ctl, createdb, pg_dump e pg_restore (se não estiverem no PATH)
#   PYTHON       Python com as dependências do backend
#   PORTA_TESTE  porta do cluster descartável (padrão 55433)
# Saída final "TESTE DE RESTAURAÇÃO OK <data>" = evidência do indicador T-10.
. "$(dirname "${BASH_SOURCE[0]}")/comum.sh"

exigir_ferramentas initdb pg_ctl createdb pg_dump pg_restore
PORTA="${PORTA_TESTE:-55433}"
TMP="$(mktemp -d)"
DADOS="$TMP/cluster"
FALHAS=0

limpar() {
  "$(pg pg_ctl)" -D "$DADOS" -m fast -w stop >/dev/null 2>&1 || true
  rm -rf "$TMP"
}
trap limpar EXIT

ok()     { info "  ✔ $*"; }
falhou() { echo "[backup]   ✘ $*" >&2; FALHAS=$((FALHAS + 1)); }

# espera_falha "descrição" "trecho esperado no erro" função  — a função TEM de falhar PELO MOTIVO esperado
espera_falha() {
  local desc="$1" motivo="$2" caso="$3" saida
  if saida="$("$caso" 2>&1)"; then
    falhou "deveria ter falhado: $desc"
  elif grep -qF -- "$motivo" <<< "$saida"; then
    ok "recusado: $desc"
  else
    falhou "falhou pelo motivo errado ($desc): $(tail -1 <<< "$saida")"
  fi
}

info "subindo PostgreSQL descartável na porta $PORTA"
"$(pg initdb)" -D "$DADOS" -U postgres -A trust -E UTF8 >/dev/null
OPCOES="-p $PORTA -c listen_addresses=127.0.0.1"
case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*) ;;                       # Windows: sem socket Unix
  # Linux/macOS: o socket padrão do PostgreSQL empacotado fica em /var/run/postgresql, sem permissão
  # para um usuário comum (ex.: runner do GitHub). O teste conecta por TCP; o socket vai para a pasta temporária.
  *) OPCOES="$OPCOES -c unix_socket_directories=$TMP" ;;
esac
"$(pg pg_ctl)" -D "$DADOS" -o "$OPCOES" -l "$TMP/pg.log" -w start >/dev/null \
  || { tail -20 "$TMP/pg.log" >&2 || true; erro "o PostgreSQL descartável não subiu"; }
for banco in origem destino; do "$(pg createdb)" -h 127.0.0.1 -p "$PORTA" -U postgres "$banco"; done

ORIGEM="postgresql://postgres@127.0.0.1:$PORTA/origem"
DESTINO="postgresql://postgres@localhost:$PORTA/destino"
SQLA_ORIGEM="postgresql+psycopg2://postgres@127.0.0.1:$PORTA/origem"
SQLA_DESTINO="postgresql+psycopg2://postgres@127.0.0.1:$PORTA/destino"
export ENVIRONMENT=test JWT_SECRET="segredo-local-so-para-o-teste-de-restauracao"

info "origem: migrações + dados de demonstração + 1 candidato com retenção vencida"
(
  cd "$RAIZ/backend"
  DATABASE_URL="$SQLA_ORIGEM" "$PYTHON" -m alembic upgrade head >/dev/null 2>&1
  DATABASE_URL="$SQLA_ORIGEM" "$PYTHON" - <<'PY'
from datetime import date
from sqlalchemy import text
from app.database import SessionLocal
from app.seed import criar_dados_iniciais
db = SessionLocal()
criar_dados_iniciais(db)
db.execute(text("UPDATE candidatos SET retencao_ate = :d WHERE id = (SELECT min(id) FROM candidatos)"),
           {"d": date(2020, 1, 1)})
db.commit()
db.close()
PY
)

export BACKUP_SENHA="senha-de-teste-com-mais-de-16"
export BACKUP_DIR="$TMP/backups"
# variáveis PG* "sujas" no shell do operador: não podem desviar nenhuma conexão
export PGHOST=host-que-nao-existe.invalid PGHOSTADDR=192.0.2.1 PGDATABASE=banco_errado PGPORT=1 PGSSLMODE=require

BACKUP_DATABASE_URL="$ORIGEM" bash "$AQUI/backup.sh" >/dev/null
ARQ="$(ls "$BACKUP_DIR"/construcao-*.dump.enc | head -1)"
[ -s "$ARQ" ] && [ -f "$ARQ.hmac" ] && ok "backup gerado com assinatura (mesmo com PG* sujas no ambiente)" || falhou "backup não gerado"
if grep -qa "PGDMP" "$ARQ"; then falhou "backup NÃO está criptografado"; else ok "backup criptografado (sem cabeçalho PGDMP em claro)"; fi

info "casos que devem ser recusados"
caso_origem_inexistente() { BACKUP_DATABASE_URL="postgresql://postgres@127.0.0.1:1/origem" BACKUP_DIR="$TMP/falho" bash "$AQUI/backup.sh"; }
espera_falha "origem inacessível no backup" "falha ao gerar o backup" caso_origem_inexistente
if [ -z "$(ls -A "$TMP/falho" 2>/dev/null)" ]; then ok "backup que falhou não deixou arquivo (nem .parcial)"; else falhou "sobrou arquivo: $(ls -A "$TMP/falho")"; fi

caso_url_malformada() { BACKUP_DATABASE_URL="postgresql://u:Ab/cD@127.0.0.1:$PORTA/origem" BACKUP_DIR="$TMP/falho" bash "$AQUI/backup.sh"; }
espera_falha "URL com senha não codificada" "URL do banco inválida" caso_url_malformada
if caso_url_malformada 2>&1 | grep -q "Ab"; then falhou "a mensagem de erro vazou um trecho da senha"; else ok "a mensagem de erro não repete a senha"; fi

caso_url_sem_banco() { RESTAURAR_DATABASE_URL="postgresql://postgres@127.0.0.1:$PORTA" CONFIRMAR_RESTAURACAO=sim bash "$AQUI/restaurar.sh" "$ARQ"; }
espera_falha "URL sem nome do banco" "host e nome do banco" caso_url_sem_banco

caso_sem_confirmacao() { RESTAURAR_DATABASE_URL="$DESTINO" bash "$AQUI/restaurar.sh" "$ARQ"; }
espera_falha "sem CONFIRMAR_RESTAURACAO" "CONFIRMAR_RESTAURACAO=sim" caso_sem_confirmacao

caso_destino_igual() { BACKUP_DATABASE_URL="$ORIGEM" RESTAURAR_DATABASE_URL="postgresql://postgres@localhost:$PORTA/origem" CONFIRMAR_RESTAURACAO=sim bash "$AQUI/restaurar.sh" "$ARQ"; }
espera_falha "destino igual à origem (localhost × 127.0.0.1)" "próprio banco de origem" caso_destino_igual

caso_destino_com_tabelas() { RESTAURAR_DATABASE_URL="$ORIGEM" CONFIRMAR_RESTAURACAO=sim bash "$AQUI/restaurar.sh" "$ARQ"; }
espera_falha "destino com tabelas, sem informar a origem" "já tem tabelas" caso_destino_com_tabelas

caso_senha_errada() { BACKUP_SENHA="outra-senha-qualquer-errada" RESTAURAR_DATABASE_URL="$DESTINO" CONFIRMAR_RESTAURACAO=sim bash "$AQUI/restaurar.sh" "$ARQ"; }
espera_falha "senha errada" "assinatura não confere" caso_senha_errada

cp "$ARQ" "$TMP/adulterado.dump.enc"; printf 'x' >> "$TMP/adulterado.dump.enc"; cp "$ARQ.hmac" "$TMP/adulterado.dump.enc.hmac"
caso_adulterado() { RESTAURAR_DATABASE_URL="$DESTINO" CONFIRMAR_RESTAURACAO=sim bash "$AQUI/restaurar.sh" "$TMP/adulterado.dump.enc"; }
espera_falha "arquivo adulterado" "assinatura não confere" caso_adulterado

caso_senha_curta() { BACKUP_SENHA="curta" BACKUP_DATABASE_URL="$ORIGEM" bash "$AQUI/backup.sh"; }
espera_falha "senha curta no backup" "16 caracteres" caso_senha_curta

N_DESTINO="$(URL_ALVO="$DESTINO" "$PYTHON" "$AQUI/_util.py" contagens | wc -l)"
[ "$N_DESTINO" -eq 0 ] && ok "destino intocado pelas tentativas recusadas" || falhou "destino foi alterado por uma tentativa recusada"

info "restauração válida"
if RESTAURAR_DATABASE_URL="$DESTINO" CONFIRMAR_RESTAURACAO=sim bash "$AQUI/restaurar.sh" "$ARQ" > "$TMP/restauracao.log" 2>&1; then
  ok "restauração concluída"
else
  falhou "restauração falhou: $(tail -2 "$TMP/restauracao.log")"
fi
grep -q "retenção reaplicada: 1 anonimizado" "$TMP/restauracao.log" && ok "retenção e expurgos reaplicados após restaurar" \
  || falhou "retenção não foi reaplicada: $(grep -i retenção "$TMP/restauracao.log" || echo '-')"

info "restauração de desastre sobre banco já populado"
caso_pos_falha() { ENVIRONMENT=production RESTAURAR_SOBRE_ORIGEM=sim RESTAURAR_DATABASE_URL="$DESTINO" CONFIRMAR_RESTAURACAO=sim bash "$AQUI/restaurar.sh" "$ARQ"; }
espera_falha "pós-restauração falhando (ambiente inválido) avisa para não liberar" "NÃO libere o sistema" caso_pos_falha
if RESTAURAR_SOBRE_ORIGEM=sim RESTAURAR_DATABASE_URL="$DESTINO" CONFIRMAR_RESTAURACAO=sim bash "$AQUI/restaurar.sh" "$ARQ" > "$TMP/desastre.log" 2>&1    && grep -q "retenção reaplicada: 1 anonimizado" "$TMP/desastre.log"; then
  ok "restauração de desastre (--clean sobre banco populado) concluída, com retenção reaplicada"
else
  falhou "restauração de desastre falhou: $(tail -2 "$TMP/desastre.log")"
fi
unset PGHOST PGHOSTADDR PGDATABASE PGPORT PGSSLMODE

info "comparando origem e destino"
URL_ALVO="$ORIGEM" "$PYTHON" "$AQUI/_util.py" contagens | grep -v '^audit_log=' > "$TMP/origem.txt"
URL_ALVO="$DESTINO" "$PYTHON" "$AQUI/_util.py" contagens | grep -v '^audit_log=' > "$TMP/destino.txt"
if diff -q "$TMP/origem.txt" "$TMP/destino.txt" >/dev/null && [ -s "$TMP/origem.txt" ]; then
  ok "contagens iguais em $(wc -l < "$TMP/origem.txt") tabelas (inclui alembic_version)"
else
  falhou "contagens diferentes:"; diff "$TMP/origem.txt" "$TMP/destino.txt" >&2 || true
fi
VERSOES="$( (cd "$RAIZ/backend" && "$PYTHON" - "$SQLA_ORIGEM" "$SQLA_DESTINO" <<'PY'
import sys
from sqlalchemy import create_engine, text
r = []
for url in sys.argv[1:]:
    e = create_engine(url)
    with e.connect() as c:
        v = c.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        a = c.execute(text("SELECT anonimizado_em IS NOT NULL FROM candidatos WHERE id = (SELECT min(id) FROM candidatos)")).scalar_one()
    e.dispose()
    r.append(f"{v}:{a}")
print(" ".join(r))
PY
) )"
read -r V_ORIGEM V_DESTINO <<< "$VERSOES"
[ "${V_ORIGEM%%:*}" = "${V_DESTINO%%:*}" ] && ok "mesma versão de migração (${V_ORIGEM%%:*})" || falhou "versões diferentes: $VERSOES"
[ "${V_ORIGEM##*:}" = "False" ] && [ "${V_DESTINO##*:}" = "True" ] \
  && ok "candidato vencido: intacto na origem, anonimizado no destino" || falhou "anonimização inesperada: $VERSOES"

info "rotação (45 dias + 1 backup extra no último dia → 7 dias + 4 domingos, o mais recente de cada dia)"
ROT="$TMP/rotacao"; mkdir -p "$ROT"
"$PYTHON" - "$ROT" <<'PY'
import sys
from datetime import datetime, timedelta
from pathlib import Path
d0 = datetime(2031, 1, 1, 4, 0, 0)
datas = [d0 + timedelta(days=i) for i in range(45)] + [d0 + timedelta(days=44, hours=-2)]   # extra: mesmo dia, mais cedo
for d in datas:
    nome = d.strftime("construcao-%Y%m%dT%H%M%SZ.dump.enc")
    Path(sys.argv[1], nome).write_bytes(b"x"); Path(sys.argv[1], nome + ".hmac").write_text("x")
Path(sys.argv[1], "construcao-20310215T050000Z.dump.enc").write_bytes(b"x")   # sem .hmac: não conta nem é apagado
PY
"$PYTHON" "$AQUI/_util.py" rotacionar "$ROT" >/dev/null
read -r QTD MAIS_ANTIGO <<< "$("$PYTHON" - <<'PY'
from datetime import datetime, timedelta
dias = [datetime(2031, 1, 1) + timedelta(days=i) for i in range(45)]
manter = set(dias[-7:]) | set([d for d in dias if d.weekday() == 6][-4:])
print(len(manter), min(manter).strftime("%Y%m%d"))
PY
)"
RESTARAM="$(ls "$ROT"/*.dump.enc | grep -vc 20310215T)"
ASSINATURAS="$(ls "$ROT"/*.hmac | wc -l)"
if [ "$RESTARAM" -eq "$QTD" ] && [ "$ASSINATURAS" -eq "$QTD" ] && ls "$ROT" | grep -q "construcao-${MAIS_ANTIGO}T" \
   && ! ls "$ROT" | grep -q "T020000Z"; then
  ok "rotação manteve $RESTARAM backups (um por dia; o mais antigo é o 4º domingo, $MAIS_ANTIGO) e apagou as assinaturas junto"
else
  falhou "rotação: restaram $RESTARAM backups e $ASSINATURAS assinaturas (esperado $QTD; mais antigo $MAIS_ANTIGO)"
fi

if [ "$FALHAS" -eq 0 ]; then
  info "TESTE DE RESTAURAÇÃO OK $(date -u +%Y-%m-%dT%H:%M:%SZ)"
else
  erro "$FALHAS verificação(ões) falharam"
fi

# Runbook — Backup e restauração do banco

**Sistema de Gestão para Construção Civil** · Operação · passo `ops-2` · achado A-10 · risco R-08 ·
COBIT DSS04 · ISO/IEC 27002:2022 8.13 · indicador **T-10** · regras de retenção em `docs/governanca/lgpd/05-retencao-descarte.md` (OT-09, §6)

> **Nunca rode estes scripts contra o banco de produção sem ser o responsável técnico.** O teste automático
> (`testar_restauracao.sh`) usa um PostgreSQL descartável e não precisa de acesso a nada externo.

## 1. Objetivos de recuperação (confirmados em `docs/governanca/11-infra-continuidade.md` §3)

| Objetivo | Valor | O que significa |
|---|---|---|
| **RPO**: perda máxima aceitável | **24 horas** | Backup próprio diário. Dentro da janela curta do Neon, a restauração nativa do provedor pode recuperar um ponto mais recente |
| **RTO**: tempo máximo para voltar | **4 horas** em horário comercial | Inclui restaurar, reaplicar a retenção, conferir e liberar |

## 2. Os scripts (`scripts/backup/`)

| Script | Faz |
|---|---|
| `backup.sh` | `pg_dump` (formato custom) → criptografia AES-256 (`openssl`, chave derivada por PBKDF2 com 200 mil iterações) → arquivo `construcao-AAAAMMDDTHHMMSSZ.dump.enc` + assinatura `.hmac` (HMAC-SHA256 com chave derivada da senha por PBKDF2 e sal); depois faz a rotação. O dump **nunca** fica em claro no disco |
| `restaurar.sh <arquivo>` | Recusa destino com tabelas (salvo desastre declarado) → confere a assinatura → descriptografa → `pg_restore` em **uma transação** no destino → **reaplica a retenção e os expurgos** (candidatos, pedidos de titular, chamados, trilha) → mostra as contagens por tabela |
| `testar_restauracao.sh` | Teste de ponta a ponta num PostgreSQL descartável (evidência do T-10) |
| `_util.py`, `comum.sh` | Ajudantes: conexão pelas variáveis `PG*`, rotação, contagens |

**Rotação** (`lgpd/05` OT-09): fica o backup mais recente de cada um dos **7 últimos dias** e de cada um dos **4 últimos
domingos**, cerca de 35 dias. Os demais são apagados junto com a assinatura. Um backup manual extra no mesmo dia
não encurta a cobertura.

## 3. Configuração (sempre por variável de ambiente)

| Variável | Uso |
|---|---|
| `BACKUP_DATABASE_URL` | Banco de origem (a URL do Neon de produção, guardada no cofre de senhas) |
| `BACKUP_SENHA` | Senha da criptografia, **16+ caracteres**, gerada aleatoriamente (ex.: `openssl rand -base64 32`) |
| `BACKUP_DIR` | Pasta dos backups (padrão `backups/` na raiz do repositório, ignorada pelo git) |
| `RESTAURAR_DATABASE_URL` | Banco de destino da restauração |
| `CONFIRMAR_RESTAURACAO=sim` | Obrigatória para restaurar |
| `RESTAURAR_SOBRE_ORIGEM=sim` | Só na restauração de desastre: libera restaurar num destino que **já tem tabelas** (ou que é a própria origem) |
| `PG_BIN`, `PYTHON` | Se `pg_dump`/`pg_restore` ou o Python com as dependências do backend não estiverem no PATH |

Regras:
- As URLs **não** são passadas como argumento: o script as converte em `PGHOST`/`PGPASSWORD` etc. Assim a senha não
  aparece na lista de processos nem no histórico.
- As variáveis `PG*` que já existirem no seu shell são **ignoradas**: a conexão usa só o que está na URL. Uma URL sem
  host ou sem banco é recusada antes de qualquer ação.
- Se a senha do banco tiver `/ # ? @ %`, codifique-a na URL (`%2F %23 %3F %40 %25`). Senão o script recusa a URL, sem
  mostrar a senha no erro.
- **A senha da criptografia é tão importante quanto o backup.** Sem ela, nenhum backup pode ser restaurado. Ela fica
  no cofre de senhas da TI e com o encarregado. Nunca no repositório, no vault ou em chamados.
- O `pg_dump` precisa ter versão **igual ou maior** que a do PostgreSQL do Neon. Confira no painel do Neon.

## 4. Backup diário

```bash
export BACKUP_DATABASE_URL='...'   # do cofre de senhas
export BACKUP_SENHA='...'          # do cofre de senhas
bash scripts/backup/backup.sh
```

**Agendamento** (responsável técnico): uma vez por dia, fora do horário comercial, numa máquina da TI com disco
criptografado. Use o Agendador de Tarefas do Windows chamando o Git Bash, ou o `cron` no Linux. As variáveis vêm de
um arquivo legível só pelo usuário do agendamento, nunca dentro do repositório.

**Onde guardar.** Os backups ficam no armazenamento controlado pela TI. Uma cópia fora dessa máquina (outro disco ou
nuvem) protege contra a perda da própria máquina. Mas guardar em nuvem de terceiros é **transferência
internacional** de dados pessoais (`lgpd/08`, D-11). A proposta está no plano de continuidade
(`docs/governanca/11-infra-continuidade.md` §7: disco externo criptografado agora, armazenamento em região brasileira
antes de dados reais), e o custo fica no
TCO (`gov-9`).

## 5. Restauração

### 5.1 Restaurar para conferir ou recuperar um dado (sem tocar produção)
1. Criar um banco **vazio**: local, ou um `CREATE DATABASE` novo dentro de um branch do Neon. Atenção: o branch nasce
   com os dados do banco pai, então o banco padrão dele não serve. O script recusa destino com tabelas, o que evita
   restaurar em produção por engano.
2. Rodar:
   ```bash
   export RESTAURAR_DATABASE_URL='postgresql://...banco-vazio...'
   export BACKUP_SENHA='...' CONFIRMAR_RESTAURACAO=sim
   bash scripts/backup/restaurar.sh backups/construcao-AAAAMMDDTHHMMSSZ.dump.enc
   ```
3. Consultar o dado e corrigir em produção pelo sistema, com o registro na trilha. Nunca copiar o banco inteiro de
   volta por cima.
4. Apagar o banco temporário.

### 5.2 Restauração de desastre (produção perdida)
1. **Suspender a API no Render** antes de restaurar: o `--clean` precisa de bloqueio exclusivo, e o sistema não pode
   servir dados entre a restauração e a reaplicação da retenção. Abrir chamado `incidente` **crítico**. Se houver dado pessoal envolvido, seguir `lgpd/07-resposta-incidentes-dados.md`.
2. Tentar primeiro a **restauração nativa do Neon** para um momento anterior, se estiver dentro da janela do plano.
3. Senão, usar o backup próprio mais recente:
   ```bash
   export RESTAURAR_DATABASE_URL="$BACKUP_DATABASE_URL" RESTAURAR_SOBRE_ORIGEM=sim CONFIRMAR_RESTAURACAO=sim
   bash scripts/backup/restaurar.sh backups/<mais-recente>.dump.enc
   ```
4. O script **reaplica a retenção e os expurgos** antes de terminar. Se esse passo falhar, ele avisa "NÃO libere o
   sistema". Para repetir só essa etapa, carregue as variáveis do arquivo protegido (§4) com
   `export DATABASE_URL=...` (formato `postgresql+psycopg2://`) e rode, de dentro de `backend/`,
   `python ../scripts/backup/_util.py pos_restauracao`. Nunca escreva a URL na própria linha de comando. Assim, candidatos que já tinham sido anonimizados depois
   da data do backup não voltam (`lgpd/05` §6.3). Pedidos de eliminação atendidos depois do backup precisam ser
   **refeitos**: a lista está nos pedidos de titulares encerrados nesse período e nos eventos `eliminacao_titular` da
   trilha.
5. Conferir as contagens impressas, reativar a API, conferir o `/health/pronto`, avisar os usuários e registrar no chamado o RPO e o RTO
   efetivos.

## 6. Teste de restauração trimestral (T-10)

```bash
PG_BIN=/caminho/do/postgresql/bin bash scripts/backup/testar_restauracao.sh
```

O teste:
1. sobe um PostgreSQL descartável;
2. cria a origem com as migrações e os dados de demonstração, mais um candidato com retenção vencida;
3. faz o backup, mesmo com variáveis `PG*` "sujas" no ambiente, e confere que o arquivo está criptografado;
4. testa as recusas, conferindo o **motivo** de cada uma:
   - origem inacessível, sem deixar arquivo para trás;
   - URL com senha não codificada, sem vazar a senha;
   - URL sem banco;
   - sem confirmação;
   - destino igual à origem (`localhost` × `127.0.0.1`);
   - destino com tabelas;
   - senha errada;
   - arquivo adulterado;
   - senha curta;
5. confere que o destino ficou intocado;
6. restaura e confere que a retenção foi reaplicada, que as contagens são iguais tabela a tabela e que a versão da
   migração é a mesma;
7. testa a rotação, inclusive com dois backups no mesmo dia.

A última linha, `TESTE DE RESTAURAÇÃO OK <data>`, é a evidência do T-10: registrar a data no relatório mensal (`05`
§8). Uma vez por trimestre, além do teste automático, restaurar o **último backup real** num banco temporário
(§5.1) e conferir as contagens.

## 7. Limitações conhecidas
- **Criptografia**: AES-256-CBC com a autenticação feita à parte, por um HMAC-SHA256 (`.hmac`) com chave derivada da
  senha, conferido **antes** de descriptografar. Quem não tem a senha não consegue trocar o arquivo e a assinatura
  juntos. Um formato autenticado de uma vez só (`age`) é melhoria do Backlog.
- Exige OpenSSL 1.1.1 ou mais novo (`-pbkdf2`); o script confere antes de começar. No macOS, instale o OpenSSL do
  Homebrew se o padrão (LibreSSL) não aceitar a opção.
- O agendamento e a cópia fora da máquina da TI dependem do responsável técnico (§4).
- Pedidos de eliminação atendidos entre o backup e o desastre precisam ser refeitos à mão (§5.2, passo 4).

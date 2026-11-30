# Integração contínua (CI) e deploy

**Sistema de Gestão para Construção Civil** · Operação · passo `ops-3` · achado A-12 · COBIT BAI06, BAI07 ·
ISO/IEC 27002:2022 8.32 (gestão de mudanças) e 8.8 (vulnerabilidades) · indicadores T-06 e T-09

## 1. O que roda e quando

| Workflow | Quando | Jobs | Trava o deploy? |
|---|---|---|---|
| `.github/workflows/ci.yml` | Todo pull request, todo push na `main`, manual | **Backend**: `pytest`, Python 3.11 e o modelo spaCy `pt_core_news_sm` 3.8.0, como o `backend/Dockerfile` (A-27). A ausência do modelo é testada por simulação em `test_nlp_fallback.py`. **Frontend**: `npm ci`, lint, `tsc`, testes e `next build`, Node 24 como o `frontend/Dockerfile`. **Teste de restauração**: backup e restauração num PostgreSQL descartável (T-10, `backup-restauracao.md` §6) | **Sim** |
| `ci.yml`, job **Imagens Docker** | Igual ao `ci.yml` | Constrói as imagens do backend e do frontend; exige usuário diferente de root; sobe a API com `ENVIRONMENT=production` e exige `/health` 200, `/docs`, `/redoc` e `/openapi.json` com 404 e código só leitura para o processo (`ops-5`) | **Sim** |
| `.github/workflows/dependencias.yml` | Segunda-feira às 06:00 (Brasília) e PRs que mexem em `requirements.txt` ou `package*.json` | `pip-audit` no backend; `npm audit --omit=dev --audit-level=high` no frontend | Não: fica fora do push na `main` de propósito |

O CI **não usa segredo real**:
- o backend roda os testes em SQLite, com um `JWT_SECRET` de teste escrito no próprio workflow;
- o teste de restauração cria e destrói o próprio banco;
- as permissões do workflow são só de leitura do código (`contents: read`).

## 2. Deploy só com CI verde

`render.yaml`:
- **antes**: `autoDeploy: true`, que publicava a cada push, mesmo com teste quebrado;
- **agora**: `autoDeployTrigger: checksPass`, que só publica quando os checks do commit na `main` passam
  ([referência do Render](https://render.com/docs/yaml-spec)).

A mudança vale quando o Blueprint for sincronizado no Render, depois do próximo push. Confira em **Render → serviço →
Settings → Auto-Deploy**, que deve mostrar "After CI Checks Pass".

O frontend é publicado pela Vercel, que hoje publica a cada push. Para a mesma regra valer lá, ative a exigência de
checks na proteção da branch (§3). A Vercel também pode esperar os checks do GitHub nas configurações de deploy do
projeto.

## 3. Ações do responsável pelo repositório (no GitHub)

1. **Proteção da branch `main`** (Settings → Branches → Add rule):
   - exigir pull request antes do merge, com 1 aprovação;
   - exigir os status checks **Backend (pytest)**, **Frontend (lint, tipos, testes, build)**, **Teste de restauração
     (T-10)** e **Imagens Docker (sem root, /docs fechado)**;
   - exigir branch atualizada antes do merge;
   - bloquear push direto e force push.
2. Deixar `Dependências` **fora** dos checks obrigatórios: o resultado dele vai para o comitê, e não trava a correção
   urgente de outro problema.
   - A `main` só recebe commits por merge, squash ou rebase **feitos pelo GitHub**, nunca por push direto ou
     fast-forward da branch do PR. Esses merges geram um commit novo, e assim o check "Dependências" de um PR não
     acompanha o commit até a `main`, onde o Render olha todos os checks (`checksPass`).
3. Conferir no Render que o Auto-Deploy mudou para "After CI Checks Pass" (§2).

## 4. Quando o CI falha

| Job | O que olhar |
|---|---|
| Backend | O nome do teste que falhou. Os testes de RBAC, privacidade e logs sem dado pessoal (`test_logs_sem_dados.py`) protegem regras de governança: **não** desligue o teste, corrija o código |
| Frontend | Lint, tipos, testes de `lib/*.test.mjs` ou build |
| Teste de restauração | A linha com ✘ diz qual verificação falhou (`backup-restauracao.md` §6) |
| Dependências | Atualizar a biblioteca no PR seguinte; se não houver correção, registrar o risco aceito no comitê |

## 5. Indicadores

- **T-06** (mudanças com CI verde e revisão independente): conte os PRs mesclados com os três checks verdes e a
  revisão registrada na nota da rodada.
- **T-09** (testes automatizados): os números saem do log do CI (`N passed` do pytest e do `node --test`).

## 6. Limitações
- As ações do GitHub estão fixadas por **tag** (`@v4`, `@v5`), não por hash de commit. Fixar por hash é melhoria do
  Backlog.
- A `main` só fica realmente protegida depois da regra de branch do §3, que é configuração do GitHub e não do
  repositório.
- Template de PR (`.github/pull_request_template.md`, com o checklist de privacidade P1–P9) e `CHANGELOG.md` existem
  desde o `ops-4`. O processo formal de mudança (tipos, aprovação, janela, emergência, volta atrás) está em
  `docs/governanca/12-gestao-mudancas.md` (`gov-11`).
- O `npm test` usa `lib/*.test.mjs` sem aspas. No Linux quem expande é o shell, e no Windows é o próprio Node, o que
  funciona também em Node sem suporte a `**`. Teste em subpasta de `lib/` exige ajustar o padrão.
- O teste de restauração põe o socket Unix do PostgreSQL na pasta temporária, porque o runner não pode escrever em
  `/var/run/postgresql`. No Windows o socket não é usado.

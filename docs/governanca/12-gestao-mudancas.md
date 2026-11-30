# Gestão de Mudanças

**Sistema de Gestão para Construção Civil**
Disciplina: Gestão e Governança de TI (ITI-020) — FATEC Carapicuíba, ADS
Equipe: Kleber Kauã, Gustavo Borges, Kevin Torquato e Amanda Ribeiro
Versão 1.0 · 25/11/2026 · ITIL 4 (habilitação de mudanças, gestão de liberação, gestão de implantação) · COBIT BAI06
(mudanças), BAI07 (aceite e transição), BAI10 (configuração) · ISO/IEC 27002:2022 8.32 · Achado: A-12 · Riscos:
R-10, R-13 · Indicador: T-06

> **O que este documento faz.** Junta num só processo as peças que já existem no repositório:
> - template de PR (`.github/pull_request_template.md`);
> - CI e deploy só com os checks verdes (`docs/operacao/integracao-continua.md`);
> - `CHANGELOG.md` e versionamento;
> - revisão independente de código;
> - registro das rodadas no vault.
>
> Define **quem autoriza o quê** e **o que fazer quando dá errado**.

---

## 1. O que é uma mudança

É qualquer alteração que chega à produção ou muda como ela funciona:
- código (backend, frontend);
- banco (migrações);
- dependências;
- configuração de deploy (`render.yaml`, variáveis de ambiente, painéis dos provedores);
- workflows de CI;
- permissões de acesso.

Não são mudanças, e seguem só o processo da Central de Serviços:
- cadastros feitos pelas telas, como obras, pedidos e vagas;
- criar ou desativar um usuário, que é a requisição padrão S-07 do catálogo (`05` §3.2).

## 2. Tipos de mudança e quem autoriza

| Tipo | Definição | Exemplos | Quem autoriza | Prazo |
|---|---|---|---|---|
| **Padrão** | Baixo risco, repetida e já descrita aqui. Pré-aprovada | Atualização de dependência em versão de correção, com CI e varredura verdes; correção de texto da interface; documentação | **Gestor de TI**, ao aprovar o PR | No mesmo dia |
| **Normal** | Qualquer outra, avaliada caso a caso | Funcionalidade nova, mudança de regra de negócio, mudança de permissão (RBAC), mudança de configuração | **Gestor de TI**. Se o risco for alto (§3), também o **comitê** (`03` §5.1). Se tocar dados pessoais (P1 do template diferente de "nenhum"), também o **encarregado** | Até a próxima reunião do comitê, quando passar por ele |
| **Emergencial** | Corrige incidente crítico ou vulnerabilidade explorável e não pode esperar | Falha de segurança em produção (A-26), API fora do ar por defeito, vazamento em andamento (`lgpd/07`) | **Gestor de TI** sozinho, com o **encarregado** se houver dado pessoal. O comitê revisa depois (§6) | Imediato |

Pela RACI (`03` §7.1, linha BAI06):
- o **gestor de TI** é o responsável final (A);
- a **equipe de TI** executa (R);
- o **revisor independente** é consultado (C);
- o comitê, os donos de processo e os usuários são informados (I).

## 3. Avaliação de risco

O autor do PR classifica o risco no template ("Risco e volta atrás"). O critério:

| Risco | Quando |
|---|---|
| **Alto** | Migração de banco que altera ou remove colunas ou tabelas com dados; mudança de autenticação ou de permissões; algo que quebre contrato da API (entra em **Mudou** no CHANGELOG); troca de provedor ou de região; mudança que toque dados de candidato ou titular com efeito na privacidade (P2, P3, P6 ou P7 do template) |
| **Médio** | Funcionalidade nova sem quebra de contrato; migração só aditiva (coluna ou tabela nova); dependência em versão MENOR ou MAIOR |
| **Baixo** | O resto: correção pontual, texto, documentação, teste |

Mudança de risco alto precisa de **plano de volta testado** antes do merge:
- `downgrade` da migração rodado num PostgreSQL descartável; ou
- backup feito na hora (`docs/operacao/backup-restauracao.md`).

**Regras que já valem para a equipe** (`CLAUDE.md` do projeto):
- mudança que toca **mais de 5 arquivos** ou cria **migração Alembic** é planejada e aprovada **antes** de começar;
- nada de commit, push, PR ou deploy sem pedido explícito;
- trabalho em branch `feature/*`, nunca direto na `main`.

## 4. Fluxo de uma mudança normal

```mermaid
flowchart TD
    A[Pedido<br/>chamado, achado A-xx ou item do Backlog] --> B[Planejamento<br/>nota da rodada; plan mode se > 5 arquivos ou migração]
    B --> C[Branch feature/*<br/>código + testes + docs]
    C --> D[Pull request<br/>template preenchido: risco, volta atrás, P1–P9]
    D --> E{CI verde?<br/>Backend · Frontend · Restauração · Imagens}
    E -->|não| C
    E -->|sim| F[Revisão independente<br/>críticos e altos corrigidos]
    F --> G{Aprovação<br/>§2}
    G -->|precisa do comitê<br/>ou do encarregado| H[Comitê / encarregado]
    H --> I
    G -->|gestor de TI| I[Merge pelo GitHub<br/>na main protegida]
    I --> J[Deploy automático<br/>Render só com checks verdes]
    J --> K[Verificação pós-deploy<br/>§5]
    K -->|ok| L[Encerramento<br/>CHANGELOG, nota da rodada, chamado]
    K -->|falhou| M[Volta atrás<br/>§7]
```

1. **Pedido**: todo pedido tem origem registrada: chamado, achado de auditoria (`A-xx`) ou item do Backlog priorizado
   pela regra do `03` §9.
2. **Planejamento**: nota da rodada com objetivo, arquivos, dados pessoais previstos e testes. Plan mode quando a
   regra do §3 exige.
3. **Construção**: em branch própria, com teste novo ou justificativa escrita de por que não há.
4. **Pull request**: o template preenchido. O CHANGELOG ganha a entrada em **Não lançado**.
5. **CI**: os quatro checks obrigatórios precisam estar verdes. Se o PR mexe em dependências, o "Dependências"
   também.
6. **Revisão independente**: um revisor que não escreveu a mudança aplica o checklist de corretude e privacidade.
   Achado crítico ou alto bloqueia o merge.
7. **Aprovação**: de quem o §2 indica.
8. **Merge**: só pelo GitHub (merge, squash ou rebase), nunca por push direto. A `main` é protegida (§8).
9. **Deploy**: automático no Render, que só publica com os checks verdes (`autoDeployTrigger: checksPass`). Na
   Vercel, só depois do merge.
10. **Verificação e encerramento** (§5).

## 5. Verificação pós-deploy

Logo depois do deploy, quem fez o merge confere:
- `/health` e `/health/pronto` respondem 200 (`monitoramento.md`);
- o caminho principal da mudança funciona no navegador, com o perfil afetado;
- o log de requisições não tem um salto de `status=5xx` (`erro id=`).

Se passar, a mudança é encerrada:
- o chamado de origem é fechado;
- a nota da rodada vai para `concluida`;
- Achados, Backlog e Rastreabilidade são atualizados.

Se falhar, segue o §7.

## 6. Mudança emergencial

1. O gestor de TI declara a emergência no chamado de origem, que é sempre um incidente crítico.
2. A correção segue o fluxo do §4, **com estas exceções permitidas**:
   - a aprovação é só do gestor de TI, mais o encarregado se houver dado pessoal;
   - a revisão independente pode ser feita **depois** do deploy, em até 2 dias úteis.
3. O que **não** pode ser pulado:
   - CI verde. Sem ele o Render não publica, então pular exigiria desligar a proteção, o que é proibido;
   - teste que reproduz o problema;
   - entrada no CHANGELOG.
4. Na reunião seguinte, o comitê revisa a mudança:
   - por que foi emergencial;
   - se a revisão posterior achou algo;
   - o que impede o problema de voltar.

   Mais de uma emergência pelo mesmo motivo vira item do Backlog com prioridade alta.

## 7. Volta atrás (rollback)

| Situação | Como voltar |
|---|---|
| Defeito de código, sem migração | **Reverter o PR** pelo GitHub (novo PR de reversão, com CI); o Render publica a versão anterior |
| Defeito no frontend | Reverter o PR, ou voltar o deploy anterior no painel da Vercel enquanto o PR de reversão passa no CI |
| Migração aditiva com defeito | Corrigir para a frente com uma migração nova, de preferência a `downgrade` em produção |
| Migração destrutiva ou dados corrompidos | Restaurar o backup feito antes da mudança (`backup-restauracao.md` §5.2), com a retenção reaplicada. **Anonimização e expurgos não se desfazem com rollback** (CHANGELOG, "Banco e implantação") |
| Configuração de provedor | Voltar a variável ou o plano no painel e registrar no chamado |

Toda volta atrás é registrada no chamado. Se houve impacto ao usuário, vira lição aprendida no comitê.

## 8. Liberação, versionamento e configuração

- **Versionamento semântico** (`CHANGELOG.md`): MAIOR quando quebra contrato da API, das telas ou do banco; MENOR para
  funcionalidade nova; CORREÇÃO para correção.
- **Liberação**: quando o comitê decide publicar uma versão, a seção **Não lançado** recebe número e data. A versão é
  atualizada em `backend/app/main.py` e `frontend/package.json`, e o commit da `main` recebe a tag `vX.Y.Z`. A
  próxima versão proposta é a **2.0.0**.
- **Janela de mudança**: deploys de risco médio ou alto em dia útil, **até as 15h**, para dar tempo de verificar e
  voltar atrás no horário de atendimento (`05` §4). Sexta à tarde e véspera de feriado, só risco baixo ou emergência.
- **Congelamento**: na semana do fechamento do mês das obras e em datas que a diretoria indicar, só mudanças
  emergenciais.
- **Itens de configuração (BAI10)**: tudo o que define a produção fica versionado no repositório e muda pelo mesmo
  fluxo:
  - código e migrações;
  - `render.yaml`, Dockerfiles e workflows;
  - `requirements*.txt` e `package-lock.json`.

  Fora do repositório ficam os segredos (cofre de senhas) e os painéis dos provedores. Mudança neles é registrada no
  chamado e no inventário (`11` §2).
- **Proteção da `main`** (ação do responsável pelo repositório, `integracao-continua.md` §3):
  - PR obrigatório, com 1 aprovação;
  - os quatro checks obrigatórios;
  - branch atualizada antes do merge;
  - sem push direto nem force push.

## 9. Indicadores

| Indicador | Fórmula | Meta | Fonte |
|---|---|---|---|
| **T-06** Mudanças com CI verde e revisão independente | PRs mesclados com os checks verdes e a revisão registrada ÷ PRs mesclados | 100% | GitHub + notas de rodada |
| Taxa de falha de mudança | Mudanças que precisaram de volta atrás ou de correção urgente ÷ mudanças publicadas | ≤ 15% | Chamados + CHANGELOG |
| Mudanças emergenciais | Quantidade no mês | Tendência de queda | Chamados |
| Tempo de espera do PR | Abertura até o merge, mediana | Acompanhamento | GitHub |

Os indicadores entram no item 3 da pauta fixa do comitê ("mudanças previstas e realizadas", `03` §5.1).

## 10. Limitações e aprovação

- A **proteção da `main`** e a confirmação do primeiro CI verde dependem do responsável pelo repositório. Até lá, o
  processo depende de disciplina, porque o GitHub não o impõe.
- A **equipe é pequena**, então o "revisor independente" pode ser um agente de revisão automatizado configurado no
  projeto. Mesmo assim, a aprovação final é sempre de uma pessoa (§2).
- Ainda não houve uma liberação numerada sob este processo: a 2.0.0 será a primeira.

| Aprovação | Nome | Data |
|---|---|---|
| Diretoria / comitê | [nome] | [pendente] |
| Gestor de TI | [nome] | [pendente] |

## Anexo — Rastreabilidade

| Exigência | Onde |
|---|---|
| Habilitação de mudanças (ITIL 4; COBIT BAI06) | §2, §3, §4, §6 |
| Aceite e transição (BAI07) | §4 passos 5–10, §5 |
| Configuração (BAI10) | §8 |
| Gestão de mudanças (ISO 27002 8.32) | §4, §6, §8 |
| Liberação e implantação (ITIL 4) | §8; `CHANGELOG.md`; `integracao-continua.md` |
| Proteção de dados nas mudanças (LGPD art. 46; privacidade desde a concepção) | §2 (encarregado), §3 (P2/P3/P6/P7), template de PR |
| A-12 (sem CI nem processo de mudança) | §4 (CI, template), §8 (versionamento, proteção) |

# Infraestrutura e Plano de Continuidade de TI

**Sistema de Gestão para Construção Civil**
Disciplina: Gestão e Governança de TI (ITI-020) — FATEC Carapicuíba, ADS
Equipe: Kleber Kauã, Gustavo Borges, Kevin Torquato e Amanda Ribeiro
Versão 1.0 · 25/11/2026 · COBIT DSS04 (continuidade), BAI04 (disponibilidade e capacidade), APO10 (fornecedores) ·
ISO/IEC 27002:2022 5.29, 5.30, 8.13, 8.14 · Achado: A-10 · Riscos: R-08, R-09, R-17, R-18
Base: `01-peti.md` §8, `05-catalogo-servicos-sla.md`, `docs/operacao/backup-restauracao.md`, `docs/operacao/monitoramento.md`

> **Cenário simulado.** O sistema usa **só dados fictícios** (D-11). Os tempos e impactos são propostas da equipe para
> aprovação da diretoria (§11). Os procedimentos técnicos estão nos runbooks de `docs/operacao/`; este documento diz
> **o que** recuperar, **em que ordem** e **em quanto tempo**.

---

## 1. Objetivo e alcance

Garantir que a construtora volte a ter os serviços de TI dentro de prazos combinados depois de uma interrupção, sem
perder mais dados do que o aceitável e sem descumprir a LGPD. O plano cobre:
- os serviços do catálogo (`05` §3);
- a infraestrutura que os sustenta (§2);
- as pessoas que operam o sistema.

Fica fora: a continuidade do negócio da construtora sem sistema (planilhas, telefone). Essa é responsabilidade da
diretoria, citada só onde o sistema depende dela (§5).

## 2. Inventário da infraestrutura

| Componente | Provedor e plano | Região | O que guarda ou processa | Dados pessoais | Criticidade | Dono |
|---|---|---|---|---|---|---|
| API (FastAPI, imagem Docker) | Render, gratuito | EUA (Oregon) | Processamento de todas as regras; jobs agendados (retenção, expurgo, SLA, alertas) | Em trânsito e em memória | **Alta** | Gestor de TI |
| Banco (PostgreSQL) | Neon, gratuito | A confirmar no painel (alvo: São Paulo, D-11) | Todos os dados do sistema, inclusive candidatos, trilha e pedidos do titular | **Sim** | **Alta** | Gestor de TI |
| Frontend (Next.js) | Vercel, gratuito | Global (funções: alvo `gru1`, D-11) | Telas; cookie de sessão | Cookie e IP | Média | Gestor de TI |
| Código, CI e histórico | GitHub | EUA | Código-fonte, workflows, PRs | Não (dados fictícios nos testes) | **Alta** para recuperar | Responsável pelo repositório |
| Backup próprio | Máquina da TI (§7) | Brasil | Cópia criptografada do banco, rotação de cerca de 35 dias | **Sim** (criptografado) | **Alta** | Gestor de TI |
| Segredos | Cofre de senhas da TI | — | `JWT_SECRET`, `DATABASE_URL`, `BACKUP_SENHA`, acessos aos painéis | Não | **Alta** | Gestor de TI e encarregado |
| E-mail (SMTP) | A escolher | — | Alertas de entrega e aviso de SLA | E-mail do destinatário | Baixa | Gestor de TI |
| Monitor de disponibilidade | Serviço externo gratuito (a configurar) | — | Chamadas a `/health/pronto` | Não | Média | Gestor de TI |

**Capacidade (BAI04).** Os planos gratuitos limitam horas de computação, memória e conexões, e o serviço adormece
quando ocioso (`05` §5.3). Os limites são conferidos no painel de cada provedor a cada 6 meses e no primeiro mês do
monitor externo (`monitoramento.md` §2). Os custos dos planos pagos estão no `10-custos-tco.md` (cenários B e C; R-18).

```mermaid
flowchart LR
    U[Funcionários<br/>navegador] -->|HTTPS| V[Vercel<br/>frontend]
    U -->|HTTPS, token| R[Render<br/>API]
    T[Titular<br/>/privacidade] -->|HTTPS| R
    R -->|SQL TLS| N[(Neon<br/>PostgreSQL)]
    N -.->|pg_dump criptografado<br/>diário| B[(Backup próprio<br/>máquina da TI)]
    B -.->|cópia semanal| C[(Cópia fora do local<br/>§7)]
    G[GitHub<br/>código + CI] -->|deploy só com CI verde| R
    G --> V
    M[Monitor externo] -->|/health/pronto| R
```

## 3. Análise de impacto no negócio (BIA)

Para cada serviço do catálogo, o impacto de ficar fora do ar e os objetivos de recuperação:
- **RTO**: tempo para voltar;
- **RPO**: perda máxima de dados aceitável;
- **PMTI**: período máximo tolerável de interrupção, depois do qual o dano ao negócio fica grave.

| Serviço (`05` §3) | Impacto da parada | RTO | RPO | PMTI | Prioridade |
|---|---|---|---|---|---|
| S-02 Logística e alertas | Pedido atrasado sem alerta pode **parar uma obra** (R-16) | **4 h** úteis | 24 h | 2 dias úteis | 1 |
| S-01 Gestão de obras | Consulta de obras e painel; contornável por 1 dia | 1 dia útil | 24 h | 3 dias úteis | 2 |
| S-07 Gestão de acessos | Desativar ex-funcionário não pode esperar (segurança) | 4 h úteis | 24 h | 1 dia útil | 1 |
| S-05 Canal do titular | O prazo legal é de 15 dias; a página fora do ar impede o pedido (o e-mail de privacidade continua) | 1 dia útil | 24 h | 5 dias úteis | 2 |
| S-04 Central de Serviços | Chamados podem ser abertos por e-mail ou telefone e registrados depois | 1 dia útil | 24 h | 3 dias úteis | 3 |
| S-03 Recrutamento | A seleção atrasa, sem dano imediato | 2 dias úteis | 24 h | 5 dias úteis | 3 |
| S-06 Governança e auditoria | Consulta mensal; a trilha continua sendo gravada | 3 dias úteis | 24 h | 10 dias úteis | 4 |

**Objetivos do sistema como um todo** (confirmam os provisórios do `ops-2`):
- **RPO de 24 horas**: backup próprio diário. Dentro da janela do Neon, a restauração nativa pode recuperar um ponto
  mais recente.
- **RTO de 4 horas úteis**: os serviços de prioridade 1 dependem da API e do banco inteiros, então o sistema volta
  todo de uma vez.

## 4. Cenários de interrupção

| # | Cenário | Exemplo | Detecção | Resposta (resumo) | RTO alcançável hoje |
|---|---|---|---|---|---|
| C1 | **API fora do ar** | Deploy quebrado, Render instável, cota esgotada | Monitor (`/health` e `/health/pronto` falham), usuários | Reverter o PR ou fazer redeploy do último commit verde (o CI garante a imagem); se for o Render, aguardar ou subir a imagem em outro provedor (C5) | 1–4 h |
| C2 | **Banco indisponível** | Neon fora, conexão recusada | `/health` ok e `/health/pronto` falha | Painel do Neon; aguardar o provedor; se passar do RTO, restaurar o backup num banco novo (C3) e trocar a `DATABASE_URL` | 1–4 h |
| C3 | **Dados perdidos ou corrompidos** | Exclusão em massa por erro, migração com defeito | Usuário, contagens, trilha de auditoria | Restauração nativa do Neon, se estiver dentro da janela; senão `restaurar.sh` com o backup mais recente, com **retenção reaplicada** (`backup-restauracao.md` §5.2) | 2–4 h |
| C4 | **Frontend fora** | Vercel instável, build quebrado | Monitor ou usuários | Reverter o deploy pelo painel da Vercel (versão anterior); a API continua de pé | < 1 h |
| C5 | **Perda do provedor** | Fim do plano gratuito, conta suspensa | Aviso do provedor, cobrança | As duas imagens rodam em qualquer host Docker (`docker-compose.yml`); a API sobe em outro provedor com o backup restaurado. Hospedagem alternativa: Fly.io `gru` (cenário B do `10`) | 1–2 dias (acima do RTO: risco aceito enquanto os dados forem fictícios) |
| C6 | **Credencial ou conta comprometida** | `JWT_SECRET` vazado, acesso indevido ao GitHub ou ao Neon | Trilha, alerta do provedor | `lgpd/07` §5.2: trocar o `JWT_SECRET`, revogar chaves, trocar senhas dos painéis, revisar os acessos | 1–4 h |
| C7 | **Incidente com dados pessoais** | Vazamento, acesso indevido a currículos | Trilha, L-04, titular | `lgpd/07`, com comunicação em 3 dias úteis | conforme `lgpd/07` |
| C8 | **Perda de pessoa-chave** | Saída de quem opera o sistema (R-17) | — | Vault, runbooks e rodadas registradas; acessos e senhas no cofre com **dois** responsáveis (§9) | depende do §9 |
| C9 | **Perda da máquina dos backups** | Furto, falha de disco | Backup diário falha | A cópia fora do local (§7) segura a perda; refazer o agendamento em outra máquina | 1 dia útil |

## 5. Ordem de recuperação

1. **Segurança antes de tudo.** Se houver suspeita de incidente (C6, C7), conter primeiro, seguindo o `lgpd/07`.
2. **Banco** (C2, C3): dados íntegros, com a retenção reaplicada.
3. **API** (C1): `/health/pronto` verde.
4. **Frontend** (C4).
5. **Conferência**: contagens do `restaurar.sh`, login de um usuário de cada perfil, alertas recalculados à mão
   (`POST /logistico/recalcular-alertas`; o job automático só roda às 07:00) e retenção e expurgos reaplicados (o
   `restaurar.sh` já faz isso).
6. **Liberação aos usuários** pelo gestor, com o RTO e o RPO efetivos registrados no chamado.

Enquanto o sistema está fora, a diretoria segue com os contornos manuais:
- **compras**: lista dos pedidos críticos mantida pelo setor de compras fora do sistema e atualizada toda semana (o
  sistema ainda não exporta pedidos; Backlog);
- **chamados**: e-mail e telefone;
- **pedidos do titular**: e-mail de privacidade.

## 6. Disponibilidade e redundância (ISO 27002 8.14)

- **Hoje não há redundância ativa.** Cada componente é uma instância única em plano gratuito, o que é coerente com
  o porte e com os dados fictícios (D-11).
- A recuperação se apoia em três pontos:
  - **portabilidade**: imagens Docker validadas no CI e `docker-compose.yml`;
  - **backup próprio** criptografado e testado;
  - **código** no GitHub, com o deploy só a partir do CI verde.
- Antes de dados reais, a mudança para o Brasil (D-11) é a oportunidade de rever: banco com réplica ou PITR maior, e
  plano pago com garantia de disponibilidade. Os custos estão no `10-custos-tco.md` (B: tudo no Brasil; C: com
  redundância).

## 7. Cópia do backup fora do local (proposta)

O `backup-restauracao.md` guarda os backups na máquina da TI. Para resistir ao C9 (perda da máquina), é preciso uma
segunda cópia em outro lugar. Proposta, por fase:

| Fase | Onde | Por quê |
|---|---|---|
| **Agora (dados fictícios, D-11)** | **Disco externo criptografado**, guardado pelo encarregado fora da sala da TI e atualizado **toda semana** com o backup de domingo | Não sai do Brasil, não depende de contrato com terceiro e custa quase nada |
| **Antes de dados reais** | **Armazenamento de objetos em região brasileira** (ex.: bucket em São Paulo), com o arquivo já criptografado pelo `backup.sh`, acesso só por chave da TI e retenção alinhada ao `lgpd/05` OT-09 | Automatiza a cópia, sem transferência internacional (`lgpd/08`, D-11); escolha e custo no `gov-9` |

Os backups seguem sendo os mesmos arquivos criptografados (AES-256 + HMAC). Quem guarda a cópia não precisa e não deve
ter a `BACKUP_SENHA`.

**A diretoria precisa aprovar esta proposta** (§11). Até lá, o RPO do cenário C9 depende de a máquina da TI não ser
perdida.

## 8. Testes do plano

| Teste | Frequência | Como | Evidência |
|---|---|---|---|
| Restauração automática (T-10) | Todo PR e push (CI) | Job "Teste de restauração" (`testar_restauracao.sh`) | Check verde no GitHub |
| Restauração do **último backup real** | Trimestral | `backup-restauracao.md` §5.1, num banco temporário; conferir as contagens | Registro no chamado; T-10 |
| **Exercício de mesa** de um cenário (C1–C9) | Semestral | Reunião de 1 hora: lê-se o cenário, cada papel diz o que faria, mede-se o tempo de cada fase com o runbook na mão | Ata com as lacunas encontradas → Backlog |
| Restauração de desastre em outro provedor (C5) | Anual | Subir as imagens num host Docker, restaurar o backup, apontar o frontend | Tempo real comparado ao RTO |
| Conferência do inventário (§2) e da capacidade | Semestral | Painéis dos provedores | Inventário atualizado |

Cada teste que não atingir o RTO ou o RPO vira item do Backlog com responsável. O resultado entra na pauta do comitê
(`03` §5.1).

## 9. Papéis e contatos

| Papel | Quem (cenário) | No plano |
|---|---|---|
| Coordenador da continuidade | Gestor de TI (a definir, R-17) | Declara a interrupção, decide a ordem de recuperação, registra o RTO e o RPO efetivos |
| Responsável técnico | Equipe de TI contratada | Executa os runbooks |
| Encarregado de dados | Sócio-gestor (D-08) | Incidente com dado pessoal (`lgpd/07`); guarda a cópia fora do local (§7) |
| Diretoria | Sócios | Aprova o plano e os gastos; aciona os contornos manuais (§5) |

**Acessos com dois responsáveis**, para o plano não depender de uma pessoa só (C8, R-17):
- painéis do Render, da Vercel, do Neon e do GitHub;
- cofre de senhas;
- `BACKUP_SENHA`.

A lista nominal de pessoas e telefones fica **fora do repositório**, no cofre de senhas, porque é dado pessoal.

## 10. Manutenção do plano

- Revisar a cada 6 meses e depois de qualquer interrupção real, troca de provedor ou mudança de arquitetura.
- Cada interrupção real gera uma lição aprendida (como no `lgpd/07` §5.7) e, se for o caso, atualização do plano.
- O `CHANGELOG.md` registra as mudanças de infraestrutura; o inventário (§2) acompanha.

## 11. Limitações conhecidas e aprovação

- O **monitor externo** e o **backup diário agendado** ainda dependem do responsável técnico (`monitoramento.md` §2,
  `backup-restauracao.md` §4). Sem eles, a detecção do C1 e do C2 depende dos usuários, e o RPO real é o do último
  backup manual.
- **Região do Neon** a confirmar no painel; a mudança para o Brasil antes de dados reais segue a D-11.
- **C5 (perda do provedor)** fica acima do RTO; o risco é aceito enquanto os dados forem fictícios.
- Ainda **não houve exercício de mesa** nem restauração do último backup real.

| Aprovação | Nome | Data |
|---|---|---|
| Diretoria | [nome] | [pendente] |
| Gestor de TI | [nome] | [pendente] |
| Encarregado (§7, cópia fora do local) | [nome] | [pendente] |

## Anexo — Rastreabilidade

| Exigência | Onde |
|---|---|
| Continuidade e objetivos de recuperação (COBIT DSS04; ISO 27002 5.29, 5.30) | §3, §4, §5, §8 |
| Backup (ISO 27002 8.13) | §2, §7; `docs/operacao/backup-restauracao.md` |
| Redundância (ISO 27002 8.14) | §6 |
| Disponibilidade e capacidade (COBIT BAI04) | §2 (capacidade), `monitoramento.md` |
| Fornecedores (COBIT APO10) | §2, §4 (C5), `05` §6 |
| Incidente com dados pessoais (LGPD art. 48) | §4 (C7); `lgpd/07` |
| Retenção depois de restaurar (`lgpd/05` §6.3) | §4 (C3), §5 |
| Dados no Brasil antes de dados reais (D-11) | §6, §7 |

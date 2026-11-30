# LGPD 08 — Avaliação de Transferência Internacional de Dados

**Sistema de Gestão para Construção Civil** · Programa de Privacidade
Disciplina: Gestão e Governança de TI (ITI-020) — FATEC Carapicuíba, ADS
Versão 1.1 · 25/11/2026 (decisão D-11) · LGPD arts. 33–36 · Resolução CD/ANPD nº 19/2024 · ISO/IEC 27002:2022 5.19–5.23 · COBIT APO10, APO14, MEA03
Achado: A-17 · Risco: R-07 (4×3 = 12) · Situação: **avaliação concluída; decisão D-11 tomada em 25/11/2026** (§7)

> **Cenário simulado.** As informações dos provedores vêm das páginas públicas deles, consultadas em 25/11/2026 (§9).
> A região do banco e os planos contratados em produção **não foram consultados**: o projeto não acessa os consoles
> de produção. Essas confirmações estão listadas como ações do controlador (§8).

---

## 1. Objetivo e conclusão

Este documento identifica quais dados pessoais saem do Brasil, para onde vão, com qual contrato e com qual mecanismo
do art. 33 da LGPD, e propõe o que fazer.

**Conclusão em uma frase**: hoje **nenhum dos três provedores tem um mecanismo de transferência válido pela regra
brasileira**.
- Os contratos usam as cláusulas-padrão **europeias**, que a ANPD não reconhece como equivalentes.
- A Vercel, no plano gratuito, **não oferece contrato de tratamento de dados**.
- O prazo para adotar as cláusulas-padrão da ANPD **terminou em 23/08/2025**.

A solução de menor custo é **manter os dados no Brasil**:
- banco no Neon São Paulo;
- API num provedor com região em São Paulo;
- frontend com dados mínimos.

Até isso ser decidido e feito, vale o parecer do RIPD: **só dados fictícios**.

## 2. A regra (arts. 33–36 e Res. CD/ANPD nº 19/2024)

| Mecanismo (art. 33) | Situação para este sistema |
|---|---|
| I — país com nível adequado reconhecido pela ANPD | A ANPD **não reconheceu** os EUA nem outro país usado aqui |
| II — cláusulas-padrão da ANPD (Res. 19/2024, Anexo II) | O mecanismo esperado para provedores de nuvem. **Só vale com o texto integral da ANPD, sem alteração**. O prazo para incorporar aos contratos foi de 12 meses e **terminou em 23/08/2025**. Cláusulas de outros países (EU SCCs) **não foram reconhecidas** como equivalentes |
| II — cláusulas específicas ou normas corporativas globais | Precisam de aprovação prévia da ANPD: inviável para um provedor de plano gratuito |
| VIII — consentimento específico e em destaque | Frágil: o titular teria de consentir com a transferência em si. Não serve aos funcionários (relação desigual) e enfraquece a base do processo seletivo (art. 7º, V). **Não recomendado** |
| IX — necessário para contrato ou procedimentos preliminares (art. 7º, V) | **Argumentável e frágil**: hospedar fora do Brasil é escolha de custo, não necessidade do contrato com o candidato. Não sustenta a transferência sozinha |

Como o tratamento é de **alto risco** (D-08, mantido pela D-10), a interpretação adotada é a conservadora.

## 3. Mapa dos fluxos

```mermaid
flowchart LR
    U[Navegador<br/>funcionário] -- páginas, cookie de sessão --> V[Vercel<br/>frontend]
    U -- dados de negócio e de candidatos<br/>(HTTPS, direto) --> R[Render · Oregon, EUA<br/>API]
    T[Navegador<br/>titular] -- pedido /privacidade --> R
    R -- SQL --> N[Neon<br/>região a confirmar<br/>banco + backups]
```

- Os dados de candidatos e os pedidos do titular **não passam pela Vercel**: o navegador fala direto com a API (`frontend/lib/api.ts`).
- A Vercel recebe o pedido das páginas, o IP e o cookie `auth_token`. O token guarda só o id do usuário, não o e-mail.

## 4. Avaliação por provedor

### 4.1 Render — API (processamento)

| Item | Situação |
|---|---|
| País | **EUA** (`region: oregon`, `render.yaml:8`) |
| Regiões oferecidas | Oregon, Ohio, Virginia (EUA), Frankfurt (Alemanha), Singapura. **Nenhuma no Brasil** |
| Dados que passam | Todos: candidatos (currículo mascarado, decisões), usuários, fornecedores, trilha, pedidos do titular. Ficam em memória durante a requisição; o armazenamento é no Neon |
| Logs da plataforma | IP, URL e user agent de cada requisição (OT-08), com retenção definida pelo provedor |
| Contrato | DPA público (`render.com/dpa`) com **cláusulas-padrão da UE e do Reino Unido**; a lista de suboperadores fica em `render.com/trust` |
| Mecanismo pela LGPD | **Nenhum válido**: o DPA não traz as cláusulas da ANPD |
| Lacuna | Alta: todos os dados pessoais passam pelos EUA sem mecanismo |

### 4.2 Vercel — frontend

| Item | Situação |
|---|---|
| País | Rede global (CDN). As funções rodam por padrão em **Washington, EUA (`iad1`)**. Existe a região `gru1` (São Paulo) |
| Dados que passam | IP, user agent, URL e o cookie `auth_token` (id do usuário) dos funcionários. **Não passam** dados de candidatos |
| Contrato | O DPA da Vercel **vale só para os planos Pro e Enterprise**. No plano gratuito (Hobby, premissa deste cenário), **não há contrato de tratamento de dados** |
| Mecanismo pela LGPD | **Nenhum** |
| Lacuna | Média: pouco dado e só de funcionários, mas sem contrato nenhum |

### 4.3 Neon — banco de dados e backups (armazenamento)

| Item | Situação |
|---|---|
| País | **A confirmar** no console (Pend-01). O Neon oferece **São Paulo (`aws-sa-east-1`)**, disponível desde 28/02/2025, além de regiões nos EUA, na Europa e na Ásia |
| Dados | **Todos os dados pessoais guardados** e os backups automáticos (OT-09) |
| Contrato | DPA (`neon.com/dpa`) incorporado aos termos de uso, inclusive no plano de autoatendimento, com **cláusulas-padrão da UE** |
| Mecanismo pela LGPD | **Não há transferência** se o projeto estiver em São Paulo. Se estiver fora do Brasil, **nenhum mecanismo válido** |
| Lacuna | Depende da região: nula em São Paulo, alta fora do Brasil |

### 4.4 Fora do sistema (para registro)
- **SMTP**: desligado (`SMTP_HOST` vazio).
- **LLM externa**: chaves vazias no `render.yaml`. Uso vedado pela D-05; se um dia for usada, exigirá esta mesma avaliação.

## 5. Lacunas

| # | Lacuna | Gravidade |
|---|---|---|
| L1 | API nos EUA sem cláusulas da ANPD | Alta |
| L2 | Região do banco desconhecida; se for fora do Brasil, armazenamento sem mecanismo | Alta até ser confirmada |
| L3 | Vercel sem contrato de tratamento no plano gratuito | Média |
| L4 | Logs de plataforma (IP) com retenção definida pelos provedores (Pend-03) | Baixa |
| L5 | A política de privacidade não citava país nem mecanismo | Corrigida na v1.2 da `04` |

## 6. Opções

| Opção | O que fazer | Mecanismo resultante | Custo e esforço | Efeito no R-07 |
|---|---|---|---|---|
| **A — Dados no Brasil** (recomendada) | (1) Neon em São Paulo: novo projeto em `aws-sa-east-1` e migração do banco. (2) API num provedor com região em São Paulo, já que o Render não tem. (3) Frontend com as funções em `gru1` e sem dados de candidatos | Sem transferência para os dados de negócio e de candidatos. Sobra só o tráfego de páginas da Vercel | Médio: migrar o banco e trocar o provedor da API; possível custo de plano | **1×3 = 3** (baixo), com L3 tratada |
| B — Manter os provedores e contratar as cláusulas da ANPD | Pedir a cada provedor a assinatura das cláusulas-padrão da ANPD, com o texto integral | Art. 33, II | Baixo em código, mas **improvável** para clientes de plano gratuito; depende dos provedores | 2×3 = 6, se todos assinarem |
| C — Consentimento específico (art. 33, VIII) | Pedir ao titular o consentimento para a transferência | Art. 33, VIII | Baixo em código; alto risco jurídico e de transparência | Não reduz de forma confiável |
| D — Não fazer nada agora | Manter só dados fictícios até a decisão | — | Nenhum | 4×3 = 12 (médio), aceitável **só enquanto não houver dado real** |

**Recomendação do operador**:
1. **Agora**: opção **D**, com o compromisso de não receber dados reais (o parecer do RIPD já exige isso).
2. **Antes do primeiro dado real**: opção **A**, começando pelo banco (Neon São Paulo), que concentra todos os dados guardados e os backups.

A escolha do provedor da API no Brasil (custo, plano, migração) é decisão do controlador.

## 7. Decisão pendente do controlador

| Pergunta | Opções | Decisão (D-11, 25/11/2026) |
|---|---|---|
| Qual caminho seguir para a transferência internacional? | A, B, C ou D (§6) | **D agora** (só dados fictícios); **A antes do primeiro dado real** (dados no Brasil) |

**Gatilho**: nenhum dado pessoal real entra no sistema até a opção A estar concluída. Isso soma-se às condições do
parecer do RIPD (`03` §9). A política (`04` §6) já descreve essa situação.

## 8. Ações do controlador (dependem dos consoles de produção)

1. Confirmar a região do projeto no console do Neon (Pend-01).
2. Confirmar o plano da Vercel (Hobby ou Pro) e a região das funções.
3. Confirmar a janela de backup do Neon e a retenção de logs do Render e da Vercel (Pend-03; `05` §6).
4. Se a opção A for escolhida: criar o projeto em `aws-sa-east-1` e planejar a migração (`ops-*`).

## 9. Fontes consultadas (25/11/2026)

- ANPD — Resolução CD/ANPD nº 19/2024, anexo: <https://www.gov.br/anpd/pt-br/acesso-a-informacao/institucional/atos-normativos/regulamentacoes_anpd/documentos/rtid_anexo_1_d.pdf>
- Lefosse — fim do prazo de adoção das cláusulas-padrão (23/08/2025): <https://lefosse.com/noticias/transferencia-internacional-de-dados-prazo-para-adocao-das-clausulas-padrao-da-anpd-se-encerra-em-23-de-agosto/>
- Mayer Brown — fim do período de transição: <https://www.mayerbrown.com/pt/insights/publications/2025/08/end-of-grace-period-implementation-of-brazils-standard-contractual-clauses-in-international-transfers-of-personal-data>
- Render — regiões: <https://render.com/docs/regions> · DPA: <https://render.com/dpa> · suboperadores: <https://render.com/trust>
- Vercel — DPA: <https://vercel.com/legal/dpa> · regiões: <https://vercel.com/docs/regions>
- Neon — regiões: <https://neon.com/docs/introduction/regions> · São Paulo disponível: <https://neon.com/docs/changelog/2025-02-28> · DPA: <https://neon.com/dpa>

As páginas dos provedores mudam com o tempo: reavaliar a cada troca de plano ou de provedor, e pelo menos uma vez por ano.

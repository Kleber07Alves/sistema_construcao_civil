# Catálogo de Serviços de TI e Acordo de Nível de Serviço (SLA)

**Sistema de Gestão para Construção Civil**
Disciplina: Gestão e Governança de TI (ITI-020) — FATEC Carapicuíba, ADS
Equipe: Kleber Kauã, Gustavo Borges, Kevin Torquato e Amanda Ribeiro
Versão 1.0 · 25/11/2026 · ITIL 4 (gestão do catálogo de serviços, gestão de nível de serviço, central de serviço) · COBIT APO09 (acordos de serviço), DSS02 (incidentes e requisições), APO10 (fornecedores)
Substitui a premissa **P-17** (SLA inicial do passo `svc-1`) · Base: `01-peti.md` §8, `02-bsc.md` §4, `03-modelo-governanca.md`

> **Cenário simulado.** Prestador: a equipe de TI contratada (operadora). Cliente: a construtora (controladora). Os
> valores são propostas da equipe para aprovação da diretoria (§10). Os prazos de atendimento **já estão no sistema**
> (`backend/app/services/chamados.py`); este documento os torna o acordo formal.

---

## 1. Objetivo

Dizer **quais serviços de TI a construtora recebe**, quem pode usá-los, como pedir ajuda, em quanto tempo cada pedido
é atendido e como o cumprimento é medido e revisado. O catálogo é a referência da Central de Serviços (`/chamados`)
e dos indicadores T-03, T-04, T-05 e L-01 do BSC.

## 2. Partes e papéis

| Papel | Quem (cenário) | Responsabilidade no acordo |
|---|---|---|
| Cliente | Diretoria da construtora | Aprova o catálogo e as metas; prioriza mudanças no comitê |
| Gestor do nível de serviço | Gestor de TI (equipe contratada) | Mantém o catálogo, mede o SLA e apresenta o relatório mensal |
| Central de serviço | Gestor da construtora (triagem) e equipe de TI (solução) | Recebe, classifica, acompanha e encerra chamados |
| Usuários | Gestor, operador e RH | Abrem chamados com informação suficiente, sem dado pessoal na descrição |
| Encarregado de dados | Sócio-gestor (D-08) | Dono dos serviços de privacidade (S-05) |

## 3. Catálogo de serviços

### 3.1 Serviços de negócio (o que o usuário vê)

| ID | Serviço | O que entrega | Quem usa | Dono |
|---|---|---|---|---|
| S-01 | **Gestão de obras** | Cadastro de obras, prioridade, painel inicial (Dashboard) | gestor, operador | Gestor da construtora |
| S-02 | **Logística e alertas de entrega** | Fornecedores, pedidos, risco de atraso, alertas verde/amarelo/vermelho e aviso por e-mail | gestor, operador | Compras |
| S-03 | **Recrutamento** | Vagas, candidatos, leitura de currículo em PDF, ranking de apoio com decisão humana registrada | gestor, rh | Analista de RH |
| S-04 | **Central de Serviços** | Abertura e acompanhamento de incidentes, requisições e dúvidas, com prazo visível | todos os perfis | Gestor de TI |
| S-05 | **Canal do titular (privacidade)** | Página pública `/privacidade`, protocolo e prazo; atendimento conforme `lgpd/06` | qualquer pessoa; atendido por gestor e rh | Encarregado |
| S-06 | **Governança e auditoria** | Painel de indicadores (`/governanca`) e consulta da trilha (`/auditoria`) | gestor | Gestor da construtora |
| S-07 | **Gestão de acessos** | Criar, alterar perfil e desativar usuários; trocar senha | pedido por chamado; executado pelo gestor | Gestor da construtora |

### 3.2 Requisições padrão

Pedidos já conhecidos, com o tipo `requisicao` na Central de Serviços:

| Requisição | Serviço | Quem aprova | Prioridade a atribuir na triagem |
|---|---|---|---|
| Criar usuário | S-07 | Gestor | média |
| Mudar o perfil de um usuário | S-07 | Gestor (o perfil `rh` dá acesso a currículos; registrar o motivo) | média |
| Desativar usuário que saiu da empresa | S-07 | Gestor | **alta** (acesso de ex-funcionário é risco) |
| Cadastrar ou corrigir fornecedor | S-02 | Compras | baixa |
| Abrir ou encerrar vaga | S-03 | Gestor | baixa |
| Restaurar um dado apagado por engano | S-01 a S-03 | Gestor | alta (backup próprio do `ops-2`, `docs/operacao/backup-restauracao.md` §5.1) |
| Pedido de titular | S-05 | Encarregado | chamado `lgpd` automático, prazo legal (§5.2) |

### 3.3 Serviços de apoio (o que o usuário não vê)

| Componente | Provedor e plano | Usado por |
|---|---|---|
| API (FastAPI) | Render, plano gratuito, região EUA (`render.yaml`) | Todos os serviços |
| Frontend (Next.js) | Vercel, plano gratuito | Todos os serviços |
| Banco de dados (PostgreSQL) | Neon, plano gratuito | Todos os serviços |
| E-mail (SMTP) | Opcional; desligado se não configurado | S-02 (alertas), S-04 (aviso de SLA ao gestor) |

## 4. Horário de atendimento

| Item | Definição |
|---|---|
| Atendimento da Central de Serviços | Segunda a sexta, 8h às 18h (horário de Brasília), exceto feriados nacionais |
| Fora do horário | Só prioridade **crítica**: contato por telefone com o responsável técnico, além do chamado |
| Abertura de chamado | A qualquer hora, pelo sistema |
| Janela de manutenção | Fora do horário de atendimento, com aviso aos usuários quando houver indisponibilidade prevista |

## 5. Níveis de serviço

### 5.1 Matriz de prioridade (impacto × urgência)

Quem abre o chamado escolhe a prioridade (padrão do sistema: média). Na **triagem**, o gestor reclassifica pela matriz
quando necessário, e o prazo é recalculado a partir da abertura. O rh também pode mudar a prioridade de chamados
`lgpd`, sem efeito no prazo, que é legal (§5.2).

| Impacto ↓ / Urgência → | **Alta** (trabalho parado, sem contorno) | **Média** (há contorno) | **Baixa** (pode esperar) |
|---|---|---|---|
| **Alto**: todos os usuários, uma obra parada ou dado pessoal envolvido | crítica | alta | média |
| **Médio**: um módulo ou um grupo de usuários | alta | média | baixa |
| **Baixo**: um usuário, sem efeito em obra | média | baixa | baixa |

Regras de triagem, aplicadas pelo gestor ao reclassificar (o sistema ainda não as impõe; Backlog):
- **Suspeita de incidente com dado pessoal é sempre crítica** e segue `lgpd/07-resposta-incidentes-dados.md`.
- **Dúvida** é no máximo média.

### 5.2 Prazo de solução

Prazos em **horas corridas** contadas da abertura. Esta é a regra que o sistema calcula (`PRAZO_POR_PRIORIDADE`).

| Prioridade | Exemplos | Prazo de solução | Meta de cumprimento |
|---|---|---|---|
| **Crítica** | Sistema fora do ar; acesso indevido a currículos; alertas de entrega sem funcionar com obra em risco | **8 h** | ≥ 90% no mês (T-03) |
| **Alta** | Um módulo fora do ar; desativar ex-funcionário; ranking com erro durante seleção | **24 h** | ≥ 90% |
| **Média** | Erro com contorno; criar usuário; relatório errado | **3 dias** | ≥ 90% |
| **Baixa** | Ajuste de cadastro; melhoria pequena; dúvida simples | **7 dias** | ≥ 90% |
| **Pedido de titular** (`lgpd`) | Qualquer direito do art. 18 | **15 dias** até o fim do dia-limite, sem depender da prioridade | **100%** (L-01) |

Como o tempo é contado:
- O prazo **para de contar só quando o chamado é resolvido ou cancelado**. Status "aguardando" (esperando o usuário)
  não pausa o relógio. É uma simplificação aceita nesta versão (Backlog).
- Cancelados ficam fora do cálculo do T-03.
- O T-03 é **agregado**: mede todos os resolvidos juntos, sem separar por prioridade, e inclui os chamados `lgpd`
  (como na fórmula do `02-bsc.md`). O T-04 exclui os `lgpd` e mostra as horas médias por prioridade. Até existir o T-03
  por prioridade (Backlog), a meta de ≥ 90% de cada prioridade é conferida no relatório mensal pela Central de Serviços
  (filtro "fora do SLA").
- **Horas corridas**: o prazo de 8 h de um chamado crítico aberto às 17h vence às 1h. Por isso a crítica tem
  atendimento fora do horário (§4). Trocar por horas úteis exige mudar o cálculo no sistema (Backlog).

### 5.3 Disponibilidade

| Indicador | Meta | Situação |
|---|---|---|
| **T-05** Disponibilidade em horário comercial | ≥ 99% (jan/2027) · ≥ 99,5% (dez/2027) | `/health/pronto` pronto (`ops-1`); medição começa quando o monitor externo for ligado (`docs/operacao/monitoramento.md`) |

**Ressalva do plano gratuito.** Os três provedores estão em planos gratuitos, **sem garantia de disponibilidade**
(P-07):
- a API do Render **adormece depois de um período sem acesso**, e a primeira requisição seguinte demora bem mais;
- o banco do Neon também suspende a computação quando ocioso;
- o plano gratuito da Vercel tem restrições de uso comercial que a diretoria precisa conferir nos termos do provedor.

Enquanto isso durar, a meta de disponibilidade é **objetivo interno, não garantia** ao cliente. O custo de passar para
planos pagos com garantia é calculado no TCO (`gov-9`).

## 6. Contratos de apoio (fornecedores)

| Provedor | O que garante hoje | Risco | Ação |
|---|---|---|---|
| Render | Nada contratual no plano gratuito; região EUA | Indisponibilidade; transferência internacional (A-17, D-11) | Região no Brasil antes de dados reais (D-11); avaliar plano pago (`gov-9`) |
| Vercel | Nada contratual no plano gratuito | Uso comercial limitado pelos termos; transferência internacional | Diretoria confere os termos; funções em `gru1` (D-11) |
| Neon | Restauração para um momento anterior, só dentro da janela curta do plano gratuito | Perda de dados além da janela (R-08) | Backup próprio criptografado e restauração testada (`ops-2`); falta agendar |
| SMTP | Depende do provedor escolhido | Avisos de SLA e de entrega não chegam | Escolher provedor e destinatários; testar o envio |

Gestão dos fornecedores (APO10):
- revisar termos e incidentes dos provedores a cada 6 meses e ao mudar de plano;
- todo aviso de incidente de provedor vira chamado (`lgpd/07` §4).

## 7. Responsabilidades do usuário

- Abrir chamado pelo sistema, sem e-mails e mensagens soltas, com o que aconteceu, onde e quando.
- **Não colocar dado pessoal** (currículo, CPF, lista de candidatos) na descrição do chamado.
- Responder quando o chamado estiver "aguardando": o prazo continua correndo.
- Reportar na hora qualquer suspeita de acesso indevido (prioridade crítica).

## 8. Medição e relatório mensal

O gestor do nível de serviço leva ao comitê (`03-modelo-governanca.md` §5.1) um resumo mensal:

| Item | Fonte |
|---|---|
| T-03 Chamados resolvidos no SLA | Painel de Governança (`/governanca`) |
| T-04 Tempo médio de resolução por prioridade | Painel de Governança |
| L-01 Pedidos de titulares no prazo | Painel de Governança |
| Violações de SLA no mês | Eventos `sla_violado` na trilha (`/auditoria`, filtro por ação); aviso por e-mail ao gestor (`svc-2`) |
| Chamados por tipo e por serviço | Central de Serviços |
| T-05 Disponibilidade | Relatório do monitor externo (`docs/operacao/monitoramento.md` §3) |

Um indicador fora da meta por dois meses seguidos vira item do Backlog, com a prioridade da regra do `03` §9
(`02-bsc.md` §8).

## 9. Revisão do catálogo

| Quando | O quê |
|---|---|
| A cada 6 meses | Revisar serviços, metas e contratos de apoio no comitê |
| Ao mudar de plano ou de provedor | Revisar §3.3, §5.3 e §6 |
| Novo serviço ou módulo | Entrar no catálogo antes de ir para produção |
| T-03 abaixo da meta por 2 meses | Rever a capacidade da equipe ou os prazos |

## 10. Aprovação

| Aprovação | Nome | Data |
|---|---|---|
| Diretoria (cliente) | [nome] | [pendente] |
| Gestor de TI (prestador) | [nome] | [pendente] |

## Anexo — Rastreabilidade

| Exigência | Onde está atendida |
|---|---|
| Catálogo de serviços (ITIL 4; COBIT APO09) | §3 |
| Acordo de nível de serviço com metas mensuráveis (APO09) | §5; indicadores T-03, T-04, T-05, L-01 |
| Classificação e priorização de incidentes e requisições (DSS02) | §5.1; Central de Serviços (`svc-1`, `svc-3`) |
| Contratos de apoio e fornecedores (APO10) | §6 |
| Prazo legal do titular (LGPD art. 19) | §5.2; `lgpd/06` |
| Relatório e revisão (APO09, MEA01) | §8, §9; Painel de Governança (`svc-5`) |

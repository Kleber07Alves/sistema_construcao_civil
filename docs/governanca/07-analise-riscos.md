# Análise de Riscos de TI e de Privacidade

**Sistema de Gestão para Construção Civil**
Disciplina: Gestão e Governança de TI (ITI-020) — FATEC Carapicuíba, ADS
Versão 1.21 · 25/11/2026 (v1.1: R-21..R-23 vindos do RIPD; v1.2: R-03 após `priv-3`; v1.3: R-05 após `priv-4` e `priv-5`; v1.4: ações de R-02 e R-14 com `aud-1`..`aud-3`; v1.5: ações de R-05 e R-22 com `priv-6`; v1.6: R-04 após `priv-7`; v1.7: ações de R-06 e R-21 com `lgpd-4`; v1.8: R-21 após `priv-8`; v1.9: R-07 avaliado, `lgpd-8`; v1.10: R-14 após `aud-4`; v1.11: R-06 após `lgpd-6`; v1.12: ação de R-06 com `lgpd-7`; v1.13: ação de R-09 com `ops-1`; v1.14: ação de R-08 com `ops-2`; v1.15: ações de R-10 e R-13 com `ops-3`; v1.16: R-13 após o A-26, de 9 para 6; v1.17: ação de R-10 com `ops-4`; v1.18: R-13 no alvo após `ops-5`; v1.19: ações de R-08, R-09 e R-17 com `gov-10`; v1.20: ação de R-18 com `gov-9`; v1.21: ação de R-10 com `gov-11`) · Objetivos COBIT: EDM03 (otimização do risco), APO12 (gestão de risco)
Referências de método: ABNT NBR ISO 31000:2018 e ABNT NBR ISO/IEC 27005, aplicadas de forma simplificada

> **Cenário simulado.** Probabilidades e impactos foram estimados pela equipe a partir das evidências do código e da
> auditoria (`09-relatorio-auditoria.md`). Devem ser revistos com a diretoria na primeira reunião do comitê.

---

## 1. Objetivo

1. Definir o **apetite a risco** da construtora para a TI e para a privacidade (EDM03).
2. Registrar os riscos com probabilidade, impacto, dono e tratamento (APO12).
3. Mostrar quanto a frente de segurança já reduziu cada risco e quanto o roadmap ainda deve reduzir.

O documento alimenta o RIPD do módulo de RH (`lgpd/03`, passo `lgpd-3`) e a reauditoria (`gov-12`).

## 2. Método

1. **Identificação**: a partir dos 24 achados de auditoria, do RIPD do módulo de RH (`lgpd/03`, R-21 a R-23), dos controles parciais e planejados da política de segurança (`06`), dos riscos do PETI (`01`, §11) e do Backlog.
2. **Análise**: probabilidade (P) e impacto (I) de 1 a 5. **Nível = P × I.**
3. **Avaliação**: o nível é comparado com o apetite a risco (§3).
4. **Tratamento**: mitigar, transferir, evitar ou aceitar, sempre com dono e ação.
5. **Três momentos**:
   - **inerente**: antes de qualquer controle, no commit `220888e`;
   - **atual**: em 24/11/2026, depois da frente de segurança e de `priv-1`/`priv-2`;
   - **alvo**: depois do roadmap, em jan/2027.

### 2.1 Escalas

| Nota | Probabilidade (em 12 meses) | Impacto |
|---|---|---|
| 1 | Rara: dificilmente acontece | Insignificante: incômodo sem efeito no negócio |
| 2 | Improvável: pode acontecer uma vez | Menor: retrabalho de horas, sem dado pessoal exposto |
| 3 | Possível: pode acontecer algumas vezes | Moderado: um dia de processo parado ou não conformidade pontual |
| 4 | Provável: deve acontecer | Grave: obra parada, exposição de dados de poucas pessoas ou sanção leve |
| 5 | Quase certa: já está acontecendo ou acontece com frequência | Crítico: exposição ampla de dados pessoais, perda de dados ou sanção da ANPD |

**Faixas**: 🟢 Baixo 1–6 · 🟡 Médio 8–12 · 🔴 Alto 15–25 (com escalas de 1 a 5, P × I nunca vale 7, 11, 13 ou 14).

## 3. Apetite a risco (EDM03)

| Faixa | Posição da construtora | Exigência |
|---|---|---|
| 🔴 Alto | **Não aceito** | Plano de tratamento com prazo; acompanhado em toda reunião do comitê |
| 🟡 Médio | Aceito temporariamente | Plano de tratamento no roadmap; revisão trimestral |
| 🟢 Baixo | Aceito | Monitorar; registrar a aceitação |

Regras adicionais:
- **Dados pessoais**: risco com impacto 5 sobre dados de candidatos nunca é aceito sem decisão registrada do comitê, mesmo que a probabilidade seja baixa.
- **Aceitação de risco** é sempre uma decisão de governança (`03-modelo-governanca.md`, §5.2) e vira decisão numerada.

## 4. Registro de riscos

| ID | Categoria | Risco | Causa / evidência | Consequência | Inerente | Atual (24/11) | Alvo (jan/2027) |
|---|---|---|---|---|---|---|---|
| R-01 | Segurança | Acesso total por credenciais de demonstração em produção | Seed criava gestor/123456 em produção e o README publicava a senha (A-01) | Qualquer pessoa administra o sistema e lê currículos | 4×5 = **20** Alto | 2×5 = **10** Médio | 1×5 = **5** Baixo |
| R-02 | Privacidade | Acesso indevido a dados de candidatos | Operador lia currículos; listas traziam o texto integral (A-02, A-14) | Exposição de dados pessoais de pessoas externas; sanção da ANPD | 4×5 = **20** Alto | 2×5 = **10** Médio | 1×5 = **5** Baixo |
| R-03 | Privacidade | Dados sensíveis guardados sem necessidade | Texto do currículo salvo sem filtro (A-15) | Tratamento de dado sensível sem base do art. 11; risco de discriminação | 4×4 = **16** Alto | 2×4 = **8** Médio | 1×4 = **4** Baixo |
| R-04 | Privacidade | Decisão sobre candidato só pelo score, sem revisão humana | Ranking automático sem registro de decisão humana (A-16) | Violação do art. 20; viés do algoritmo afeta acesso a emprego | 3×5 = **15** Alto | 2×5 = **10** Médio | 1×5 = **5** Baixo |
| R-05 | Privacidade | Dados de candidatos guardados indefinidamente | Sem base legal, prazo nem descarte registrados (A-18) | Violação dos arts. 15–16; volume de dados exposto cresce sem limite | 5×3 = **15** Alto | 2×3 = **6** Baixo | 1×3 = **3** Baixo |
| R-06 | Privacidade | Titular sem canal e incidente sem resposta no prazo | Sem página de privacidade, formulário nem procedimento de incidente (A-19) | Descumprimento dos arts. 18, 41 e 48; dano à imagem | 3×4 = **12** Médio | 2×4 = **8** Médio | 1×4 = **4** Baixo |
| R-07 | Privacidade | Transferência internacional sem mecanismo legal | API no Render (EUA); Vercel e Neon sem avaliação (A-17) | Descumprimento dos arts. 33–36 | 4×3 = **12** Médio | 4×3 = **12** Médio | 1×3 = **3** Baixo |
| R-08 | Continuidade | Perda de dados sem backup próprio | Só o recurso nativo do Neon gratuito; sem restauração testada (A-10) | Perda do histórico de fornecedores e pedidos que alimenta o risco logístico | 2×5 = **10** Médio | 2×5 = **10** Médio | 1×5 = **5** Baixo |
| R-09 | Continuidade | Indisponibilidade ou lentidão da API | Plano gratuito do Render suspende o serviço por inatividade; sem monitoramento; `/health` sem banco (A-11) | Compras e RH sem sistema em horário de trabalho | 4×3 = **12** Médio | 4×3 = **12** Médio | 2×3 = **6** Baixo |
| R-10 | Mudanças | Mudança com defeito chega à produção | Deploy automático a cada push, sem CI (A-12) | Quebra de funcionalidade ou de controle de segurança em produção | 3×4 = **12** Médio | 2×4 = **8** Médio | 1×4 = **4** Baixo |
| R-11 | Segurança | Senha descoberta por força bruta | Login sem limite e senha mínima de 6 (A-06); PBKDF2 com 120 mil iterações (A-24) | Acesso indevido a uma conta com dados pessoais | 3×4 = **12** Médio | 1×4 = **4** Baixo | 1×4 = **4** Baixo |
| R-12 | Segurança | Bloqueio proposital da conta de outra pessoa | Efeito do limite de login por e-mail (`seg-4`): 6 tentativas travam a conta por 15 min | Gestor ou RH sem acesso por períodos curtos e repetidos | 2×3 = **6** Baixo | 2×3 = **6** Baixo | 2×3 = **6** Baixo |
| R-13 | Segurança | Componente vulnerável ou fora de suporte | `python-jose` com CVEs (A-07, resolvido); frontend em Node 20, fora de suporte (A-23) | Exploração de falha conhecida sem correção disponível | 3×4 = **12** Médio | 1×3 = **3** Baixo | 1×3 = **3** Baixo |
| R-14 | Auditoria | Sem como provar quem fez o quê | Nenhum registro de data, autor ou acesso (A-04) | Investigação de incidente e prestação de contas (art. 6º X) inviáveis | 4×3 = **12** Médio | 2×3 = **6** Baixo | 1×3 = **3** Baixo |
| R-15 | Segurança | Sessão roubada por XSS | Token e nome no `localStorage` e em cookie sem `HttpOnly` (A-20) | Uso da sessão de outra pessoa enquanto o token valer | 2×4 = **8** Médio | 2×4 = **8** Médio | 1×4 = **4** Baixo |
| R-16 | Negócio | Alerta logístico falha e a obra para | Faixas com lacuna (A-03, resolvido); heurística sem dados reais para calibrar | Atraso de material não antecipado → obra parada (ON-01) | 3×4 = **12** Médio | 2×4 = **8** Médio | 1×4 = **4** Baixo |
| R-17 | Pessoas | Dependência de poucas pessoas na TI | Equipe terceirizada pequena; gestor de TI ainda não definido (Pend-06) | Paralisação de manutenção e perda de conhecimento | 4×3 = **12** Médio | 3×3 = **9** Médio | 2×3 = **6** Baixo |
| R-18 | Custos | Fim ou mudança de preço do plano gratuito dos provedores | Render, Vercel e Neon no plano gratuito (P-07) | Custo inesperado ou necessidade de migrar às pressas | 3×3 = **9** Médio | 3×3 = **9** Médio | 3×2 = **6** Baixo |
| R-19 | Privacidade | Uso de LLM externa com currículos sem base legal | Configuração da API Anthropic/OpenAI existe no código, sem uso | Transferência internacional de dado pessoal sem RIPD; sanção | 2×5 = **10** Médio | 2×5 = **10** Médio | 1×5 = **5** Baixo |
| R-20 | Projeto | Metas e premissas de negócio não validadas | Cenário simulado, sem acesso à construtora (D-03) | Indicadores e metas desalinhados da realidade | 4×3 = **12** Médio | 4×3 = **12** Médio | 2×3 = **6** Baixo |
| R-21 | Privacidade | Candidato não sabe que seus dados são tratados e ranqueados | Sem aviso de privacidade no recebimento do currículo nem política publicada (identificado no RIPD) | Violação da transparência (arts. 6º VI e 9º); titular não exerce direitos que não conhece | 5×3 = **15** Alto | 3×3 = **9** Médio | 1×3 = **3** Baixo |
| R-22 | Privacidade | Dados inexatos extraídos do currículo distorcem o ranking | Extração automática (spaCy/regex) de cargo, experiência e habilidades sem conferência (identificado no RIPD) | Candidato prejudicado por informação errada (art. 6º V, qualidade dos dados) | 3×3 = **9** Médio | 3×3 = **9** Médio | 2×3 = **6** Baixo |
| R-23 | Privacidade | Reidentificação de candidato anonimizado | Estatísticas mantidas após a anonimização podem apontar a pessoa (identificado no RIPD) | Dado tratado como anônimo volta a ser pessoal (art. 12) | 2×3 = **6** Baixo | 2×3 = **6** Baixo | 1×3 = **3** Baixo |

## 5. Resumo

| Faixa | Inerente | Atual (24/11) | Alvo (jan/2027) |
|---|---|---|---|
| 🔴 Alto (15–25) | 6 | 0 | 0 |
| 🟡 Médio (8–12) | 15 | 17 | 0 |
| 🟢 Baixo (1–6) | 2 | 6 | 23 |
| **Soma dos níveis** | 279 | 193 | 103 |

- **Altos hoje**: nenhum. Todos têm passo no roadmap até o fim do projeto.
- **Altos no alvo**: nenhum, o que atende ao apetite a risco.
- O trabalho até 25/11 já reduziu 13 riscos: R-01, R-11, R-13 e R-16 (frente de segurança), R-02 (`priv-1`, `priv-2`), R-03 (`priv-3`), R-04 (`priv-7`), R-05 (`priv-4`, `priv-5`), R-21 (`lgpd-4`, `priv-8`), R-14 (`aud-1`..`aud-4`), R-06 (`priv-8`, `svc-1`, `lgpd-6`), R-10 (revisão independente em toda rodada) e R-17 (vault, rodadas e skills). O R-06 chega ao alvo com a aprovação do procedimento (`lgpd-6`) e do plano de incidentes (`lgpd-7`) e com o primeiro exercício simulado.

## 6. Mapas de calor

**Atual (24/11/2026)**

| P \ I | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| **5** | 🟢 | 🟡 | 🔴 | 🔴 | 🔴 |
| **4** | 🟢 | 🟡 | 🟡 R-07, R-09, R-20 | 🔴 | 🔴 |
| **3** | 🟢 | 🟢 | 🟡 R-17, R-18, R-21, R-22 | 🟡 | 🔴 |
| **2** | 🟢 | 🟢 | 🟢 R-05, R-12, R-14, R-23 | 🟡 R-03, R-06, R-10, R-15, R-16 | 🟡 R-01, R-02, R-04, R-08, R-19 |
| **1** | 🟢 | 🟢 | 🟢 R-13 | 🟢 R-11 | 🟢 |

**Alvo (jan/2027)**

| P \ I | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| **5** | 🟢 | 🟡 | 🔴 | 🔴 | 🔴 |
| **4** | 🟢 | 🟡 | 🟡 | 🔴 | 🔴 |
| **3** | 🟢 | 🟢 R-18 | 🟡 | 🟡 | 🔴 |
| **2** | 🟢 | 🟢 | 🟢 R-09, R-12, R-17, R-20, R-22 | 🟡 | 🟡 |
| **1** | 🟢 | 🟢 | 🟢 R-05, R-07, R-13, R-14, R-21, R-23 | 🟢 R-03, R-06, R-10, R-11, R-15, R-16 | 🟢 R-01, R-02, R-04, R-08, R-19 |

## 7. Tratamento

| ID | Tratamento | Ações (achados e passos) | Dono |
|---|---|---|---|
| R-01 | Mitigar | `seg-1` ✔; desativar contas demo em produção (ação da diretoria) | Diretoria |
| R-02 | Mitigar | `priv-1` ✔, `priv-2` ✔, `aud-3` ✔ (registro de acesso) | Encarregado |
| R-03 | Mitigar | `priv-3` ✔ (mascaramento heurístico: resíduo conhecido de formatos sem rótulo); `lgpd-5` ✔; revisão humana do texto | Encarregado |
| R-04 | Mitigar | `priv-7` ✔ (decisão humana registrada, aviso, revisão encadeada); tela de registro (Backlog) | Analista de RH |
| R-05 | Mitigar | `lgpd-5` ✔, `priv-4` ✔, `priv-5` ✔ (anonimização diária), `priv-6` ✔ (eliminação a pedido auditada) | Encarregado |
| R-06 | Mitigar | `lgpd-4` ✔ (redigida), `priv-8` ✔ (canal), `svc-1` ✔ e `svc-2` ✔ (chamado com SLA e aviso), `lgpd-6` ✔ (procedimento), `lgpd-7` ✔ (plano de incidentes); alvo com a aprovação e o 1º exercício | Encarregado |
| R-07 | Mitigar | `lgpd-8` ✔ (avaliação: nenhum mecanismo válido); manter dados no Brasil antes de dados reais (decisão do controlador, `lgpd/08` §7) | Gestor de TI |
| R-08 | Mitigar | `ops-2` ✔ (scripts, criptografia, rotação, teste de restauração); agendar o backup diário; `gov-10` ✔ (plano `11`: RPO 24 h, cópia fora do local proposta) | Equipe de TI |
| R-09 | Mitigar | `ops-1` ✔ (health com banco, log, runbook); ligar o monitor externo; `gov-10` ✔ (cenários C1/C2, RTO 4 h); plano pago se o uso crescer (`gov-9`) | Gestor de TI |
| R-10 | Mitigar | Revisão independente ✔ (rodadas); `ops-3` ✔ (CI + deploy só com checks verdes); `ops-4` ✔ (template de PR, CHANGELOG); `gov-11` ✔ (processo de mudanças, `12`); proteção da `main` | Gestor de TI |
| R-11 | Mitigar | `seg-4` ✔; A-24 (Backlog) | Equipe de TI |
| R-12 | Aceitar (proposta) | Bloqueio temporário e registrado em log; revisar se houver ocorrência | Comitê |
| R-13 | Mitigar | `seg-5` ✔; varredura semanal de dependências (`ops-3` ✔); A-26 ✔ (sem vulnerabilidade conhecida em 25/11/2026); `ops-5` ✔ (Node 24 LTS, containers sem root) | Equipe de TI |
| R-14 | Mitigar | `aud-1` ✔, `aud-2` ✔, `aud-3` ✔, `aud-4` ✔ (consulta só do gestor, registrada); IP real atrás do proxy (Backlog) | Gestor de TI |
| R-15 | Mitigar | `seg-5` ✔ (e-mail fora do token); cookie `HttpOnly` (Backlog) | Equipe de TI |
| R-16 | Mitigar | `seg-2` ✔; carga de histórico real (2027); indicador P-01 | Dono de compras |
| R-17 | Mitigar | Vault, rodadas registradas e skills ✔; acessos com dois responsáveis (`11` §9); definir gestor de TI | Diretoria |
| R-18 | Mitigar / aceitar | `gov-9` ✔ (cenários pagos com preço: B cerca de R$ 1,1 mil/ano de hospedagem; `10-custos-tco.md`); arquitetura portátil em Docker | Diretoria |
| R-19 | Evitar | Decisão D-05: só com `lgpd-3` e `lgpd-8` e nova decisão | Comitê |
| R-20 | Mitigar | Premissas marcadas (P-xx); validar no primeiro contato | Gestor de TI |
| R-21 | Mitigar | `lgpd-4` ✔ (redigida; aguarda aprovação), `priv-8` ✔ (página `/privacidade` com aviso e canal; depende do deploy); aviso no e-mail de vagas e no cartaz | Encarregado |
| R-22 | Mitigar | correção pelo titular (`priv-6` ✔); revisão humana (`priv-7` ✔) | Analista de RH |
| R-23 | Mitigar | Desenho da anonimização em `lgpd-5` e `priv-5` | Encarregado |

## 8. Riscos aceitos (proposta ao comitê)

| ID | Nível residual | Justificativa | Condição para rever |
|---|---|---|---|
| R-12 | 2×3 = 6, Baixo | É o custo inevitável de bloquear força bruta mesmo com a senha certa. O bloqueio dura 15 minutos, é registrado em log sem o e-mail e não impede o uso das outras contas | Qualquer ocorrência registrada de bloqueio repetido da mesma conta |
| R-18 | 3×2 = 6, Baixo (alvo) | O custo de planos pagos é baixo diante do faturamento (meta F-02 ≤ 1%) e a aplicação é portátil | Aviso de mudança de preço ou de limite de qualquer provedor |

A aceitação de R-12 e R-18 vira decisão numerada quando o comitê aprovar.

## 9. Indicadores de risco (ligação com o BSC)

| Risco | Indicador do BSC (`02-bsc.md`) | Alerta |
|---|---|---|
| R-01, R-02, R-11 | T-07 achados críticos/altos abertos | > 0 críticos |
| R-02 | L-04 acessos a currículo por usuário | > 3× a média do mês |
| R-04 | L-05 decisões com revisão humana | < 100% |
| R-05 | L-02 candidatos com retenção vencida | > 0 |
| R-06 | L-01 solicitações de titulares no prazo | < 100% |
| R-21 | L-07 achados de privacidade abertos (aviso de privacidade publicado) | aviso ausente |
| R-08 | T-10 dias desde o último teste de restauração | > 90 dias |
| R-09 | T-05 disponibilidade mensal | < 99% |
| R-10 | T-06 mudanças com CI e revisão | < 100% |
| R-16 | P-01 taxa de acerto do alerta | < 80% |

## 10. Monitoramento e revisão

- **Mensal**: o comitê revisa os riscos altos e médios, com os indicadores da §9.
- **A cada rodada de código**: o revisor independente pode criar achados, que entram como risco novo ou atualizam um risco existente.
- **Reavaliação completa**: na reauditoria (`gov-12`), quando o nível "atual" passa a ser medido de novo.
- **Gatilhos de revisão extraordinária**: incidente de segurança ou com dados pessoais, novo provedor, nova finalidade de tratamento, achado crítico.

## Referências

- ABNT. *NBR ISO 31000:2018 — Gestão de riscos — Diretrizes*.
- ABNT. *NBR ISO/IEC 27005 — Segurança da informação, segurança cibernética e proteção à privacidade — Orientações para gestão de riscos de segurança da informação*.
- ISACA. *COBIT 2019* — EDM03, APO12. ISACA, 2018.
- BRASIL. *Lei nº 13.709/2018 (LGPD)*, arts. 6º, 11, 15–20, 33–38, 46, 48.
- FERNANDES, A. A.; ABREU, V. F. *Governança Digital 4.0*. Brasport, 2019.

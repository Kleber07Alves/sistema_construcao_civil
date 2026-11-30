# LGPD 03 — Relatório de Impacto à Proteção de Dados Pessoais (RIPD): Módulo de RH

**Sistema de Gestão para Construção Civil** · Programa de Privacidade
Disciplina: Gestão e Governança de TI (ITI-020) — FATEC Carapicuíba, ADS
Versão 1.9 · 25/11/2026 (R-06 após `lgpd-6`; v1.1: R-03 após `priv-3`; v1.2: R-05 após `priv-4` e `priv-5`; v1.3: registro de acesso, `aud-3`; v1.4: direitos do titular, `priv-6`; v1.5: R-04 após `priv-7`; v1.6: política de privacidade redigida, `lgpd-4`; v1.7: canal do titular, `priv-8`; v1.8: transferência avaliada, `lgpd-8`) · Base legal do relatório: LGPD, arts. 5º XVII e 38 · Situação: **aguarda aprovação do encarregado e da diretoria**

> **Cenário simulado.** O relatório descreve o tratamento como ele existe no código e como foi planejado no roadmap.
> Probabilidades e impactos usam a mesma escala e os mesmos valores da análise de riscos (`../07-analise-riscos.md`, v1.1).

---

## 1. Identificação

| Item | Valor |
|---|---|
| Controlador | Construtora (empresa familiar de Belo Horizonte) |
| Operador | Equipe de TI do projeto |
| Encarregado | Sócio-gestor da construtora, indicado de forma voluntária (decisão D-08) |
| Suboperadores | Render (API, EUA), Vercel (frontend), Neon (banco, região a confirmar) |
| Tratamento avaliado | Recrutamento e seleção: recebimento de currículos, extração de dados, ranking por vaga, decisão sobre o candidato e banco de talentos (OT-01, OT-02, OT-03 e OT-13 do inventário `02-inventario-dados.md`) |
| Elaborado por | Operador (equipe de TI), com apoio do encarregado |

## 2. Por que este RIPD é necessário

1. **Tratamento de alto risco**: o módulo atende a um critério geral (afeta o acesso a emprego) e a um critério
   específico (decisão automatizada, inclusive de perfil) da Resolução CD/ANPD nº 2/2022, art. 4º
   (`01-papeis-e-escopo.md`, §4.2).
2. **Possível dado sensível**: currículos podem conter dados do art. 5º II (saúde, religião, filiação sindical).
3. **Titular vulnerável na relação**: o candidato depende da decisão da empresa e não usa o sistema.
4. **Decisão D-08**: o RIPD é exigido mesmo que o enquadramento de pequeno porte volte a valer depois das correções.

A ANPD pode pedir o RIPD a qualquer momento (art. 38). Este documento é a resposta preparada.

## 3. Descrição do tratamento

### 3.1 Natureza e ciclo de vida

```mermaid
flowchart LR
    C["Candidato envia<br/>currículo (PDF)"] --> U["Upload pelo RH<br/>POST /rh/candidatos/upload"]
    U --> V{"Validação<br/>PDF real ≤ 5 MB<br/>nome e e-mail"}
    V -- recusado --> X["Erro 400/413/422<br/>nada é gravado"]
    V -- aceito --> E["Extração local<br/>PyMuPDF + spaCy"]
    E --> B[("Banco Neon<br/>tabela candidatos")]
    B --> R["Ranking por vaga<br/>score + motivos<br/>(não armazenado)"]
    R --> H["Decisão humana<br/>(priv-7)"]
    B --> T["Banco de talentos<br/>com consentimento (priv-4)"]
    B --> D["Retenção vencida →<br/>anonimização (priv-5)"]
```

| Etapa | Como acontece hoje | O que muda no roadmap |
|---|---|---|
| Coleta | O candidato entrega o currículo à construtora e o RH faz o upload ou cadastra manualmente | Aviso de privacidade no momento da coleta: **texto pronto** (`04`, Anexo A); falta entregá-lo no formulário, no e-mail e no cartaz |
| Armazenamento | Texto **mascarado** (desde `priv-3`), nome, e-mail e campos extraídos, no Neon | Retenção e anonimização (**feito**, `priv-4`, `priv-5`) |
| Uso | Listagem e ranking só para gestor e RH; o currículo sai apenas no detalhe por id | Registro de cada acesso (**feito**, `aud-3`: detalhe por candidato; listagem e ranking como acesso genérico); decisão humana registrada (**feito**, `priv-7`) |
| Compartilhamento | Nenhum terceiro além dos suboperadores de hospedagem; processamento de NLP local, sem envio externo | Avaliação de transferência internacional (`lgpd-8`) |
| Eliminação | Anonimização no fim do prazo (`priv-5`) e a pedido do titular (`priv-6`), registrada na trilha | **Feito** (24/11/2026) |

### 3.2 Escopo e contexto

- **Volume** (premissa P-02): até cerca de 300 candidatos por ano, em Belo Horizonte.
- **Titulares**: pessoas externas, sem acesso ao sistema, numa relação de dependência com a empresa.
- **Expectativa razoável do titular**: que o currículo seja lido por quem conduz a seleção. Ele não espera ser ranqueado automaticamente, nem que o currículo fique guardado indefinidamente ou seja enviado a terceiros.

### 3.3 Finalidades

| Finalidade | Base legal (aprovada, D-07) |
|---|---|
| Avaliar o candidato para uma vaga aberta e contatá-lo durante o processo | Art. 7º, V — procedimentos preliminares a contrato, a pedido do titular |
| Ordenar candidatos para priorizar a análise humana | Art. 7º, V, com as garantias do art. 20 |
| Manter o candidato no banco de talentos para vagas futuras | Art. 7º, I — consentimento específico e revogável |

Finalidades **vedadas**: perfilamento para outros fins, venda ou cessão de dados, envio a LLM externa sem nova decisão (D-05).

## 4. Tipos de dados pessoais (art. 38, parágrafo único)

| Dado | Origem | Necessário? | Tratamento |
|---|---|---|---|
| Nome | Candidato | Sim | Validado (1 a 160 caracteres) |
| E-mail | Candidato | Sim (contato) | Validado e normalizado |
| Cargo, experiência, habilidades | Extraídos do currículo ou informados | Sim (avaliação) | Exibidos na lista; usados no score |
| Resumo | Gerado localmente | Sim (triagem rápida) | Exibido na lista |
| Texto do currículo | Candidato | Parcialmente: só para extrair os campos acima e para a leitura humana | Hoje guardado inteiro; plano de mascarar e não guardar o bruto (`priv-3`) |
| CPF, RG, data de nascimento, estado civil, endereço, telefone (dentro do texto) | Candidato, sem que se peça | **Não** | Mascarar (`priv-3`) |
| Dados sensíveis do art. 5º II (dentro do texto) | Candidato, sem que se peça | **Não** e sem base no art. 11 | Mascarar (`priv-3`) |
| Score e motivos | Calculados | Sim (apoio à decisão) | Não armazenados |
| Decisão sobre o candidato | RH | Sim | **Registrada** com responsável, data, score do momento e justificativa (`priv-7`) |

## 5. Metodologia de coleta e de segurança (art. 38, parágrafo único)

| Aspecto | Medida | Situação |
|---|---|---|
| Coleta | Upload só por gestor ou RH; PDF real validado por assinatura; limite de 5 MB; nome e e-mail validados pelo mesmo schema do cadastro (`seg-6`) | Implementada |
| Acesso | Leitura de candidatos e ranking só para gestor e RH (`priv-1`); 137 testes de permissão | Implementada |
| Minimização na saída | Lista e ranking sem currículo; detalhe por id (`priv-2`) | Implementada |
| Autenticação | Senha mínima de 12 caracteres, bloqueio após 5 tentativas, token sem e-mail (`seg-4`, `seg-5`) | Implementada |
| Processamento | Extração e score locais (PyMuPDF, spaCy), sem envio a terceiros | Implementada |
| Transmissão | HTTPS fornecido pelas plataformas | Não verificada em produção |
| Registro | Trilha de auditoria de acessos e alterações (`aud-*`) | Planejada |
| Retenção | Prazos e anonimização (`lgpd-5`, `priv-4`, `priv-5`) | **Implementada** (24/11/2026) |

## 6. Consulta às partes interessadas

| Parte | Como foi considerada |
|---|---|
| Encarregado e diretoria | Revisam e aprovam este relatório (§10) |
| RH (dono do processo) | Requisitos do ranking e da revisão humana (RACI, `03`, §7.2) |
| Candidatos | **Não consultados**, por ser cenário acadêmico simulado. Recomendação: no primeiro processo seletivo real, pedir a percepção dos candidatos sobre o aviso de privacidade e o uso do ranking |
| Equipe de TI | Revisões independentes de código com checklist de privacidade em todas as rodadas |

## 7. Necessidade e proporcionalidade

| Princípio (art. 6º) | Avaliação |
|---|---|
| Finalidade e adequação | Finalidades da §3.3 compatíveis com a entrega do currículo. Sem uso secundário |
| Necessidade | Lista e ranking já minimizados. **Lacuna**: texto integral e dados não necessários ainda guardados (R-03) |
| Livre acesso e transparência | **Lacuna**: não há aviso no momento da coleta nem política publicada (R-21) |
| Qualidade dos dados | **Lacuna**: dados extraídos automaticamente, sem conferência (R-22). Mitigado pela revisão humana e pelo direito de correção |
| Segurança e prevenção | Controles de acesso, autenticação e upload implementados. Trilha de auditoria pendente |
| Não discriminação | O score usa só habilidades e experiência, comparadas à vaga. Não usa idade, gênero, endereço nem dado sensível. **Lacuna**: dado sensível ainda guardado no texto (R-03); decisão sem revisão registrada (R-04) |
| Responsabilização | Este RIPD, o inventário e a análise de riscos. Trilha de auditoria pendente |

**Alternativas menos invasivas consideradas**:
1. Não guardar o texto do currículo, só os campos extraídos. **Adotada** (`priv-3`).
2. Ranking só como ordenação visual, sem score numérico. Descartada: o score com motivos é mais transparente para quem decide e para o titular que pede revisão.
3. Triagem por LLM externa. **Rejeitada por enquanto** (D-05): aumenta o risco de transferência internacional e reduz o controle sobre a explicação.

## 8. Riscos ao titular e medidas

Escala e valores iguais aos de `../07-analise-riscos.md`. Nível = P × I; 🔴 alto 15–25 · 🟡 médio 8–12 · 🟢 baixo 1–6.

| Risco | Inerente | Atual (24/11) | Medidas (situação) | Alvo |
|---|---|---|---|---|
| **R-02** Acesso indevido a dados de candidatos | 4×5 = 20 🔴 | 2×5 = 10 🟡 | Acesso só gestor e RH (**feito**); minimização (**feito**); registro de acesso (`aud-3`) | 1×5 = 5 🟢 |
| **R-03** Dados sensíveis guardados sem necessidade | 4×4 = 16 🔴 | 2×4 = 8 🟡 | Mascaramento antes da extração e texto bruto não guardado (**feito**, `priv-3`; heurístico, com resíduo conhecido); prazo de retenção (**definido**, `lgpd-5`) | 1×4 = 4 🟢 |
| **R-04** Decisão só pelo score, sem revisão humana | 3×5 = 15 🔴 | 2×5 = 10 🟡 | Motivos exibidos (**feito**); aviso de apoio à decisão e coluna "Decisão" no ranking, decisão humana registrada com revisão encadeada (**feito**, `priv-7`); falta a tela de registro (hoje só pela API) | 1×5 = 5 🟢 |
| **R-05** Retenção indefinida | 5×3 = 15 🔴 | 2×3 = 6 🟢 | Campos de base legal e prazo (**feito**, `priv-4`); anonimização automática diária (**feito**, `priv-5`); eliminação a pedido como anonimização auditada (**feito**, `priv-6`) | 1×3 = 3 🟢 |
| **R-06** Titular sem canal; incidente sem resposta | 3×4 = 12 🟡 | 2×4 = 8 🟡 | Canal `/privacidade` (**feito**, `priv-8`, depende do deploy); chamado com SLA e aviso (**feito**, `svc-1`, `svc-2`); procedimento de atendimento em 15 dias (**feito**, `lgpd-6`, `06-atendimento-titular.md`); plano de incidentes (**redigido**, `lgpd-7`, `07-resposta-incidentes-dados.md`; alvo com aprovação e 1º exercício) | 1×4 = 4 🟢 |
| **R-07** Transferência internacional sem mecanismo | 4×3 = 12 🟡 | 4×3 = 12 🟡 | Avaliação por provedor **feita** (`08`): nenhum mecanismo válido hoje; recomendação: dados no Brasil (Neon São Paulo e API em região no Brasil) antes de dados reais; decisão do controlador pendente | 1×3 = 3 🟢 |
| **R-19** Uso de LLM externa sem base legal | 2×5 = 10 🟡 | 2×5 = 10 🟡 | Vedado até nova decisão (D-05); este RIPD precisa ser revisto antes | 1×5 = 5 🟢 |
| **R-21** Candidato não sabe do tratamento e do ranking | 5×3 = 15 🔴 | 3×3 = 9 🟡 | Política e aviso de coleta **redigidos** (`lgpd-4`); página pública `/privacidade` com o aviso e o canal (**feito**, `priv-8`). Falta aprovar e publicar a política, fazer o deploy e entregar o aviso no e-mail de vagas e no cartaz | 1×3 = 3 🟢 |
| **R-22** Dados inexatos distorcem o ranking | 3×3 = 9 🟡 | 3×3 = 9 🟡 | Direito de correção (**feito**, `priv-6`); revisão humana (**feito**, `priv-7`) | 2×3 = 6 🟢 |
| **R-23** Reidentificação após anonimização | 2×3 = 6 🟢 | 2×3 = 6 🟢 | Anonimização implementada (**feito**, `priv-5`): nome e e-mail sobrescritos, datas no mês, experiência em faixas, cargo e habilidades só da lista controlada; falta a regra de grupos ≥ 5 (`svc-4`) | 1×3 = 3 🟢 |

**Resumo**: na situação atual, **nenhum risco alto**, 8 médios e 2 baixos (R-03 saiu da faixa alta com o `priv-3`, R-05 caiu para baixo com o `priv-4` e o `priv-5`, R-04 caiu para médio com o `priv-7`, em 24/11/2026, e R-21 caiu para médio com o `priv-8`, em 25/11/2026). Com as medidas
planejadas, todos ficam baixos.

## 9. Risco residual e parecer

**Situação atual (24/11/2026).** O tratamento tem controles de acesso, coleta e minimização adequados (frente de
segurança, `priv-1` e `priv-2`). Desde o `priv-8` (25/11/2026), **nenhum risco ao titular está na faixa alta**. Os médios restantes ainda estão
acima do alvo, e a redução do R-21 só vale em produção depois do deploy e da publicação da política (`07`, §3).

**Parecer do operador ao encarregado.**
1. **Não iniciar o recebimento de currículos reais** antes de concluir:
   - ~~`priv-3`: mascaramento de dados sensíveis e descarte do texto bruto~~ (concluído em 24/11/2026);
   - ~~`priv-4` e `priv-5`~~ ✔ (24/11/2026): base legal, prazo de retenção e anonimização;
   - ~~`priv-7`~~ ✔ (24/11/2026): decisão humana registrada;
   - **dados no Brasil** (banco e API em São Paulo), conforme a decisão D-11 sobre a transferência internacional (`08`);
   - `lgpd-4` e um aviso de privacidade no momento da coleta — **redigidos** em 25/11/2026 (`04`); falta aprovar, publicar e entregar o aviso.

   Isso atualiza o parecer da auditoria, que pedia `seg-1`, `priv-1`, `priv-2` e `priv-3`. Os três primeiros já foram concluídos.
2. Até lá, usar o módulo só com **dados fictícios** (demonstração e testes).
3. Concluídas essas medidas, o risco residual fica **baixo** em todos os itens, e o tratamento pode começar com dados reais. O canal do titular (`priv-8`), a trilha de auditoria (`aud-*`) e a avaliação de transferência (`lgpd-8`) devem ser concluídos no mesmo ciclo.

| Assinatura | Papel | Data | Situação |
|---|---|---|---|
| Equipe de TI | Operador (elaboração) | 24/11/2026 | Emitido |
| Sócio-gestor | Encarregado (parecer) | — | **Pendente** |
| Diretoria | Controlador (aprovação) | — | **Pendente** |

## 10. Revisão

Este RIPD deve ser revisto:
- quando as medidas da §9 forem concluídas, para registrar o novo risco residual;
- **antes** de qualquer uso de LLM ou serviço externo com dados de candidatos (D-05);
- quando surgir nova finalidade, novo dado coletado, novo suboperador ou mudança de país de hospedagem;
- depois de incidente com dados de candidatos;
- anualmente, junto com o PETI.

## Referências

- BRASIL. *Lei nº 13.709/2018 (LGPD)*: arts. 5º II, XVII; 6º; 7º I e V; 9º; 11; 12; 15–20; 33–38; 46.
- ANPD. *Resolução CD/ANPD nº 2/2022*, art. 4º (tratamento de alto risco).
- ANPD. *Guia orientativo — Hipóteses legais de tratamento de dados pessoais: legítimo interesse* (2024).
- ABNT. *NBR ISO/IEC 29134 — Avaliação de impacto de privacidade — Diretrizes* (estrutura de referência).
- ABNT. *NBR ISO/IEC 27701 — Extensão da ISO/IEC 27001 e 27002 para gestão da privacidade da informação*.

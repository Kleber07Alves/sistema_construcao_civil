# Plano Estratégico de Tecnologia da Informação (PETI)

**Sistema de Gestão para Construção Civil**
Disciplina: Gestão e Governança de TI (ITI-020) — FATEC Carapicuíba, ADS
Versão 1.2 · 25/11/2026 (§9 com o TCO do `gov-9`; §8.1 atualizado com os módulos de governança e o catálogo `05`) · Horizonte: dezembro/2026 a dezembro/2028 · Revisão: anual (ou extraordinária, ver §10)
Objetivos COBIT: EDM01, APO02

> **Cenário simulado.** O plano parte das evidências reais levantadas com a construtora em 2026 (documentação
> original do projeto). Dados de negócio sem fonte direta são **premissas** numeradas (P-xx) e devem ser
> validados quando houver novo contato com a empresa.

---

## 1. Objetivo e escopo

O PETI define como a tecnologia apoia a estratégia da construtora: o que a TI precisa entregar, em que ordem, com
quais recursos e como o resultado é medido. Ele cobre:
- o sistema de gestão (módulos Core, Logístico, RH e Notificações);
- a hospedagem em nuvem (Vercel, Render, Neon);
- os processos de TI e de privacidade descritos nos demais documentos de governança.

Ficam fora os equipamentos de escritório, a telefonia e os sistemas contábeis terceirizados (premissa P-04: a
contabilidade é feita por escritório externo, com sistema próprio).

## 2. Contexto da organização

### 2.1 Identidade (premissas da equipe, a validar com a diretoria)

| Elemento | Proposta |
|---|---|
| **Missão** | Entregar obras residenciais e comerciais de pequeno e médio porte em Belo Horizonte no prazo combinado, com qualidade e segurança para quem constrói e para quem vai usar |
| **Visão (2028)** | Ser reconhecida na região como a construtora que cumpre prazo, apoiada em informação confiável sobre materiais, fornecedores e equipe |
| **Valores** | Cumprimento de prazo · transparência com o cliente · segurança no canteiro · respeito às pessoas (funcionários, candidatos e fornecedores) |

### 2.2 Situação atual

- **Empresa**: construtora familiar, 5 a 8 obras simultâneas (P-05), com equipe própria pequena e mão de obra
  complementada por contratações por obra (P-06).
- **Problemas de negócio validados** (documentação original, 2026):
  1. **atraso na entrega de materiais**, que para a obra e atrasa o cronograma;
  2. **falta de mão de obra especializada**, com demora para encontrar e comparar profissionais.
- **TI**: terceirizada (a equipe do projeto). Há um sistema em produção que atende aos dois problemas (MVP de 2026).
  A auditoria inicial encontrou controle de nível inicial (`09-relatorio-auditoria.md`), com capacidade COBIT média
  de 0,50, que passou a 0,94 após a primeira semana de trabalho (`04-cobit-maturidade.md`).

## 3. Análise SWOT

| | Positivo | Negativo |
|---|---|---|
| **Interno** | **Forças**: sistema próprio já em produção, feito para os dois problemas reais · custo de hospedagem baixo, em plano gratuito (P-07) · arquitetura modular e testada (277 testes no backend após a frente de segurança) · decisão rápida, por ser empresa familiar | **Fraquezas**: TI dependente de poucas pessoas externas · nenhum histórico real de fornecedores ainda carregado (a heurística de risco não está calibrada) · processos de TI recém-definidos e ainda não praticados (comitê, SLA, backup) · dados de candidatos tratados sem retenção definida (A-18) |
| **Externo** | **Oportunidades**: mercado aquecido em reformas e obras de pequeno porte (P-08) · ferramentas de nuvem baratas e escaláveis · uso de IA para triagem de currículos, quando houver base legal e RIPD · exigência crescente de clientes por previsibilidade de prazo | **Ameaças**: escassez regional de mão de obra qualificada · atraso e alta de preço de insumos · fiscalização da ANPD e expectativa de privacidade dos candidatos · fim do plano gratuito ou mudança de preço dos provedores · ataques automatizados a sistemas expostos na internet |

**Estratégias derivadas (cruzamento SWOT)**
- **Forças × oportunidades**: usar o sistema próprio para oferecer ao cliente previsibilidade de prazo, com alertas de risco de material.
- **Forças × ameaças**: usar o ranking e o banco de talentos para reagir mais rápido à escassez de mão de obra.
- **Fraquezas × oportunidades**: carregar o histórico real de entregas para calibrar o risco logístico, e só então avaliar IA.
- **Fraquezas × ameaças**: priorizar segurança, LGPD e continuidade antes de crescer o uso do sistema.

## 4. Objetivos estratégicos do negócio

| ID | Objetivo de negócio | Indicador | Meta (dez/2027, premissa) |
|---|---|---|---|
| ON-01 | Reduzir paradas de obra por falta de material | Dias de obra parada por material/mês | −30% sobre a linha de base de 2026 (P-09) |
| ON-02 | Contratar mão de obra especializada mais rápido | Dias entre abrir e preencher uma vaga | ≤ 20 dias (P-10) |
| ON-03 | Cumprir a LGPD e as normas aplicáveis | Achados de conformidade abertos | 0 críticos ou altos |
| ON-04 | Manter a operação funcionando mesmo com falhas de TI | Tempo de indisponibilidade do sistema em horário comercial | ≤ 4 h/mês |
| ON-05 | Decidir com informação confiável | % de decisões do comitê baseadas em indicador do sistema | ≥ 80% |
| ON-06 | Manter o custo de TI compatível com o porte da empresa | Custo anual de TI ÷ faturamento | ≤ 1% (P-11) |

## 5. Alinhamento estratégico

### 5.1 Modelo de Alinhamento Estratégico (SAM — Henderson e Venkatraman)

O SAM cruza quatro domínios: estratégia de negócio, estratégia de TI, infraestrutura e processos organizacionais, e
infraestrutura e processos de TI. A perspectiva adotada é a de **execução da estratégia**: a estratégia de negócio
define os processos da empresa, e estes definem o que a infraestrutura de TI precisa suportar. É a perspectiva
indicada quando a TI tem papel de **suporte**, como aqui (fator de desenho "papel da TI", `04-cobit-maturidade.md`).

```mermaid
flowchart LR
    EN["Estratégia de negócio<br/>prazo de obra · mão de obra · conformidade"] --> PO["Processos organizacionais<br/>compras · recrutamento · decisão do comitê"]
    PO --> IT["Infraestrutura e processos de TI<br/>sistema · nuvem · SLA · backup · segurança"]
    ET["Estratégia de TI<br/>(este PETI)"] -. ajuste funcional .- EN
    ET -. integração .- IT
```

| Vínculo do SAM | Como se materializa |
|---|---|
| Ajuste estratégico (negócio ↔ processos) | Os problemas validados viram processos com dono na RACI (`03`, §7.2) |
| Integração funcional (negócio ↔ TI) | Este PETI e o comitê mensal de TI e Privacidade (`03`, §5.1) |
| Processos → infraestrutura de TI | Catálogo de serviços e SLA (`05`), continuidade (`11`) |

### 5.2 Cascata de objetivos (COBIT 2019)

Objetivos de negócio (ON) → **objetivos corporativos** COBIT (EG) → **objetivos de alinhamento** (AG) → objetivos de
governança e gestão priorizados em `04-cobit-maturidade.md`.

| ON | Objetivo corporativo (EG) | Objetivo de alinhamento (AG) | Objetivos COBIT priorizados |
|---|---|---|---|
| ON-01 Paradas de material | EG08 Otimização da funcionalidade dos processos internos · EG07 Qualidade da informação gerencial | AG08 Suporte aos processos de negócio pela integração de aplicações e tecnologia · AG10 Qualidade da informação gerencial de I&T | MEA01, BAI03, APO05 |
| ON-02 Contratação mais rápida | EG10 Competências, motivação e produtividade da equipe · EG08 | AG08 · AG05 Entrega de serviços de I&T alinhada aos requisitos do negócio | BAI03, APO09, DSS02 |
| ON-03 Conformidade | EG03 Conformidade com leis e regulamentos externos · EG02 Risco de negócio gerenciado | AG01 Conformidade de I&T com leis externas · AG07 Segurança da informação, da infraestrutura e das aplicações, e privacidade · AG02 Risco de I&T gerenciado | MEA03, APO14, APO13, DSS05, EDM03, APO12 |
| ON-04 Operação contínua | EG06 Continuidade e disponibilidade dos serviços | AG07 · AG05 | DSS01, DSS04 |
| ON-05 Informação confiável | EG07 Qualidade da informação gerencial | AG10 Qualidade da informação gerencial de I&T | MEA01, EDM01 |
| ON-06 Custo compatível | EG09 Otimização de custos dos processos de negócio | AG03 Benefícios realizados com investimentos e serviços de I&T | APO05 (APO06 avaliado em `10-custos-tco.md`) |
| Transversal: mudar com segurança | EG11 Conformidade com políticas internas | AG11 Conformidade de I&T com políticas internas · AG09 Entrega de programas no prazo, custo e qualidade | BAI06, MEA04 |

## 6. Objetivos de TI

Cada objetivo de TI (OTI) atende a um ou mais objetivos de negócio e vira indicador no BSC (`02-bsc.md`, passo `gov-5`).

| ID | Objetivo de TI | Atende | Indicador | Meta (jan/2027 · dez/2027) | Passos |
|---|---|---|---|---|---|
| OTI-01 | Alerta de risco de material confiável e usado na rotina | ON-01, ON-05 | % de pedidos atrasados que tinham alerta amarelo ou vermelho | — · ≥ 80% | `seg-2` ✔, `svc-4`, calibração com dados reais (2027) |
| OTI-02 | Triagem de candidatos mais rápida, explicável e revisada por pessoas | ON-02, ON-03 | % de decisões sobre candidatos com revisão humana registrada | 100% · 100% | `priv-7`, telas de RH (opcional) |
| OTI-03 | Dados pessoais tratados só no necessário, pelo tempo necessário | ON-03 | Candidatos com retenção vencida · % com base legal | 0 · 0 / 100% · 100% | `priv-1` ✔, `priv-2` ✔, `priv-3`..`priv-6`, `lgpd-*` |
| OTI-04 | Titulares atendidos no prazo | ON-03 | % de solicitações respondidas em até 15 dias | 100% · 100% | ~~`priv-8`~~, ~~`svc-1`~~, ~~`lgpd-6`~~ (L-01 no painel, `svc-5`) |
| OTI-05 | Sistema protegido contra acessos indevidos | ON-03, ON-04 | Achados de segurança críticos ou altos abertos | 0 · 0 | `seg-1`..`seg-7` ✔ (exceto ação em produção do A-01), `aud-*` |
| OTI-06 | Serviço disponível e recuperável | ON-04 | Disponibilidade mensal · restauração de backup testada | ≥ 99% · ≥ 99,5% / trimestral | `ops-1`, `ops-2`, `gov-10` |
| OTI-07 | Mudanças entregues sem quebrar a produção | ON-04, ON-05 | % de mudanças com CI verde e revisão independente | 100% · 100% | `ops-3`, `ops-4`, `gov-11` |
| OTI-08 | Governança de TI em funcionamento | ON-05 | Reuniões do comitê com quórum · capacidade COBIT média | 1 simulada · 2,19 / 12 · 2,5 | `gov-2` ✔, `gov-12` |
| OTI-09 | Custo de TI conhecido e controlado | ON-06 | Custo anual de TI (TCO) dentro do orçamento aprovado | TCO calculado · ±10% | `gov-9` |

## 7. Portfólio e horizonte de ações

| Horizonte | Iniciativas | Objetivos |
|---|---|---|
| **Curto** (até jan/2027, este projeto) | Frentes SEG (concluída), PRIV, AUD, SVC e OPS do roadmap; documentos LGPD e de governança | OTI-03..OTI-09 |
| **Médio** (2027) | Carregar o histórico real de entregas e calibrar a heurística de risco · telas de RH (vaga, candidato, upload) · sessão em cookie HttpOnly (A-20) · Node e dependências em versão suportada (A-23) · decisão sobre IA na triagem, só com RIPD e transferência internacional avaliadas (D-05) | OTI-01, OTI-02, OTI-05 |
| **Longo** (2028) | Modelo preditivo treinado com histórico rotulado (substituir a heurística) · portal do candidato para banco de talentos com consentimento · integração com fornecedores para previsão de entrega | OTI-01, OTI-02, OTI-04 |

A ordem dentro de cada horizonte segue a regra de priorização do portfólio (`03-modelo-governanca.md`, §9): risco e
conformidade, depois valor ao negócio, urgência e esforço.

## 8. Planejamento de sistemas e infraestrutura

### 8.1 Sistemas

| Sistema / módulo | Situação | Diretriz |
|---|---|---|
| Core (obras, usuários) | Em produção | Manter; trilha de auditoria (`aud-*`) |
| Logístico (fornecedores, pedidos, risco) | Em produção, heurística não calibrada | Calibrar com dados reais (2027); depois avaliar modelo treinado |
| RH (vagas, candidatos, ranking) | Em produção, com controles de privacidade em implantação | Concluir a frente PRIV antes de ampliar o uso |
| Notificações | Simulação; SMTP opcional | Ativar SMTP: o catálogo (`05` §3.3, §6) define os usos (alertas de entrega, aviso de SLA ao gestor); falta escolher o provedor |
| Governança (chamados, indicadores, auditoria) | Em produção (`svc-1`..`svc-5`, `aud-1`..`aud-4`) | Serviços S-04 a S-06 do catálogo (`05`) |

### 8.2 Infraestrutura

| Componente | Hoje | Alvo | Passo |
|---|---|---|---|
| Frontend | Vercel; imagem Docker em Node 24 LTS, sem root (`ops-5`) | Node 24 LTS | ~~`ops-5`~~ |
| API | Render, região EUA, 1 worker, plano gratuito | Região no Brasil antes de dados reais (D-11): Fly.io `gru` + Neon `aws-sa-east-1` (cenário B do `10`) | ~~`lgpd-8`~~, ~~`gov-9`~~; migração |
| Banco | Neon gratuito; scripts de backup criptografado e teste de restauração prontos (`ops-2`) | Backup diário agendado + restauração testada | ~~`ops-2`~~, ~~`gov-10`~~ (`11`); agendamento e cópia fora do local |
| Monitoramento | `/health/pronto` com banco e log de requisições sem dado pessoal (`ops-1`); monitor externo a ligar | Monitor externo em horário comercial, T-05 mensal | ~~`ops-1`~~; ação do responsável técnico |
| Mudanças | CI (`ci.yml`) e deploy do Render só com checks verdes (`ops-3`); proteção da `main` a configurar | CI obrigatório e template de PR | ~~`ops-3`~~, ~~`ops-4`~~ |

## 9. Recursos e orçamento

O custo atual de hospedagem é próximo de zero, porque todos os provedores estão no plano gratuito (P-07). O custo
relevante é o de pessoas: as horas da equipe e o tempo do encarregado. O TCO de 12 meses está em `10-custos-tco.md`
(passo `gov-9`), em três cenários, todos com o custo de conformidade com a LGPD:

| Cenário | TCO do 1º ano | F-02 |
|---|---|---|
| **A**, gratuito, só com dados fictícios | cerca de R$ 40,6 mil | 0,51% |
| **B**, tudo no Brasil, exigido antes de dados reais pela D-11 | cerca de R$ 44,6 mil | 0,56% |
| **C**, com redundância | cerca de R$ 54,5 mil | 0,68% |

Pessoas são cerca de 90% do custo. O orçamento proposto é o do cenário B (R$ 45 mil), base do T-02.

## 10. Governança do PETI

| Item | Definição |
|---|---|
| Dono | Diretoria (aprova); gestor de TI (mantém) — RACI `03`, linha APO02 |
| Acompanhamento | Mensal, no comitê de TI e Privacidade, pelos indicadores do BSC |
| Revisão | Anual. Revisão extraordinária se houver: incidente com dados pessoais; mudança de provedor ou de custo acima de 20%; nova exigência legal; reauditoria com achado crítico |
| Mudança de prioridade | Pela regra de priorização (`03`, §9), registrada como decisão do comitê |

## 11. Riscos do plano

| Risco | Efeito no plano | Resposta |
|---|---|---|
| Premissas não confirmadas pela construtora (cenário simulado) | Metas de negócio irreais | Marcar premissas (P-xx) e revisá-las no primeiro contato real |
| Dependência de poucas pessoas na TI | Atrasos e perda de conhecimento | Vault de documentação, rodadas registradas, revisão independente |
| Sem dados históricos de fornecedores | OTI-01 não atinge a meta | Priorizar a carga de dados em 2027 antes de investir em ML |
| Fim do plano gratuito dos provedores | Aumento de custo | Cenário pago no TCO; arquitetura portátil em Docker |
| Uso de IA sem base legal | Sanção da ANPD e dano à imagem | Decisão D-05: só com RIPD e avaliação de transferência internacional |

## 12. Premissas

| ID | Premissa |
|---|---|
| P-04 | Contabilidade terceirizada, com sistema próprio fora do escopo |
| P-05 | 5 a 8 obras simultâneas |
| P-06 | Mão de obra complementada por contratações por obra |
| P-07 | Todos os provedores de nuvem no plano gratuito em 2026 |
| P-08 | Mercado regional aquecido em obras de pequeno porte |
| P-09 | Linha de base de dias de obra parada por material a ser medida a partir dos pedidos de 2026 |
| P-10 | Tempo atual de preenchimento de vaga acima de 30 dias |
| P-11 | Custo de TI-alvo de até 1% do faturamento |

P-01 a P-03 estão em `lgpd/01-papeis-e-escopo.md`; P-12 a P-16, em `lgpd/05`; P-18 a P-23 (câmbio, horas, valores-hora,
faturamento e volume de dados), em `10-custos-tco.md` §2.

## Referências

- DECOURT, F.; NEVES, H. R.; BALDNER, P. R. *Planejamento e gestão estratégica*. 1. ed. Editora FGV, 2012.
- HENDERSON, J. C.; VENKATRAMAN, N. Strategic alignment: leveraging information technology for transforming organizations. *IBM Systems Journal*, v. 32, n. 1, 1993.
- ISACA. *COBIT 2019 Framework: Introduction and Methodology* (cascata de objetivos) e *Design Guide*. ISACA, 2018.
- FERNANDES, A. A.; ABREU, V. F. *Governança Digital 4.0*. Brasport, 2019.
- MOLINARO, C. R. *Gestão de tecnologia da informação – Governança de TI: Arquitetura e Alinhamento entre Sistemas de Informação e o Negócio*. LTC, 2010.

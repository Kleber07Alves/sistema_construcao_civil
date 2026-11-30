# Avaliação de Capacidade COBIT 2019 — Situação Atual (*as-is*)

**Sistema de Gestão para Construção Civil**
Disciplina: Gestão e Governança de TI (ITI-020) — FATEC Carapicuíba, ADS
Versão 2.0 · 25/11/2026 (reavaliação final, §8, `gov-12`; BAI06 com `gov-11`; DSS04 com `gov-10`; BAI06 com `ops-4`; BAI06 com `ops-3`; DSS04 com `ops-2`; DSS01 com `ops-1`; APO09 com o catálogo, `gov-8`; DSS02 com o plano de incidentes, `lgpd-7`; evidências de DSS05/MEA04 com `aud-4`; painel de MEA01 com `svc-5`; evidência de MEA01 com `svc-4`; evidências de DSS02/APO09 com `svc-1`; reavaliação formal no `gov-12`) · Reavaliação prevista: passo `gov-12` (19/01/2027)

> **Autoavaliação simplificada.** Não é uma avaliação formal pelo COBIT Performance Management (CPM) nem uma
> certificação. Cada nível se apoia em evidências verificáveis no repositório e nos documentos do projeto. No cenário
> simulado, os processos da construtora são inferidos da documentação original.

---

## 1. Objetivo

Medir o **nível de capacidade** dos objetivos de governança e gestão do COBIT 2019 que importam para o sistema, em
dois momentos:
- **linha de base**: commit `220888e`, antes da disciplina;
- **após a Semana 1**: 24/11/2026, depois dos documentos de diagnóstico.

O documento também fixa a **meta** para o fim do projeto e liga cada lacuna aos passos do roadmap. A reauditoria
(`gov-12`) repetirá a avaliação para medir a evolução.

## 2. Escala de capacidade (COBIT 2019)

| Nível | Nome | Significado aplicado ao projeto |
|---|---|---|
| 0 | Incompleto | O processo não existe ou não atinge o propósito |
| 1 | Inicial | Atinge o propósito de forma incompleta, informal ou dependente de uma pessoa |
| 2 | Gerenciado | Atinge o propósito com atividades básicas completas, planejadas e com responsável |
| 3 | Definido | Padronizado e documentado, com ativos organizacionais reutilizáveis (políticas, modelos, automação) |
| 4 | Quantitativo | Medido por indicadores, com metas acompanhadas |
| 5 | Otimizado | Melhoria contínua baseada nas medições |

**Regra usada:** um processo só recebe o nível N se **todos os critérios até N** têm evidência. Documentos sem prática
correspondente não sobem o nível além de 1, exceto quando o próprio propósito do processo é documental, como o
inventário (APO14) ou a auditoria (MEA04).

## 3. Seleção dos objetivos (fatores de desenho)

O COBIT 2019 recomenda escolher os objetivos com base em **fatores de desenho**. Aplicados à construtora:

| Fator de desenho | Situação (premissa) | Efeito na seleção |
|---|---|---|
| Estratégia da empresa | Crescimento com controle de custo e prazo de obra | Priorizar desempenho (MEA01) e portfólio (APO05) |
| Objetivos da empresa | Reduzir paradas de obra por falta de material; contratar mão de obra mais rápido | MEA01, APO09 |
| Perfil de risco | Dados pessoais de candidatos; credenciais padrão; sem backup | EDM03, APO12, APO13, DSS05, DSS04 |
| Questões de TI | TI terceirizada, sistema único, sem processos formais | EDM01, BAI06, DSS02 |
| Ambiente de ameaças | Normal (empresa pequena, sistema exposto na internet) | APO13, DSS05 |
| Requisitos de conformidade | **Altos**: LGPD, com o RH tratado como alto risco (D-08; mantido pela D-10 até a tela de decisão e a `lgpd-4`) | APO14, MEA03 |
| Papel da TI | Suporte (*support*): importante, mas não é o produto da empresa | Nível-alvo moderado (2 a 3) |
| Modelo de fornecimento | Terceirizado (equipe externa) e nuvem (Render, Vercel, Neon) | APO09, MEA04 |
| Métodos de implementação | Ágil, entregas pequenas (rodadas) | BAI03, BAI06 |
| Estratégia de adoção | Seguidor (*follower*) | Nível-alvo moderado |
| Tamanho da empresa | Pequena e média empresa | Conjunto enxuto de objetivos e um comitê único |

Resultado: **16 objetivos** — EDM01, EDM03, APO05, APO09, APO12, APO13, APO14, BAI03, BAI06, DSS01, DSS02, DSS04,
DSS05, MEA01, MEA03 e MEA04. São os objetivos da RACI (`03-modelo-governanca.md`, §7.1), exceto APO02 e APO06, que
são cobertos pelo PETI e pelo TCO e serão avaliados na reavaliação.

## 4. Avaliação

Legenda: **Base** = commit `220888e` · **S1** = após a Semana 1 (24/11/2026) · **Meta** = 19/01/2027.

| Objetivo | Base | S1 | Meta | Evidência da avaliação atual | Lacuna principal |
|---|---|---|---|---|---|
| **EDM01** Governança | 0 | 1 | 2 | Base: nenhuma estrutura de decisão. S1: modelo de governança, comitê e RACI definidos (`03`); decisões D-01..D-08 registradas, mas o comitê ainda não se reuniu | Comitê funcionando; decisões revisadas a cada ciclo |
| **EDM03** Otimização de risco | 0 | 0 | 2 | Apetite a risco não definido; só a D-08 trata um risco específico | Apetite e tolerância definidos (`gov-7`) |
| **APO05** Portfólio | 1 | 2 | 2 | Base: lista informal de "próximos passos" na documentação. S1: roadmap com 52 passos datados e regra de priorização aplicada (`03`, §9) | Reaplicar a regra a cada novo item |
| **APO09** Acordos de serviço | 0 | 0 | 2 | Sem catálogo nem SLA. **Evidência (25/11/2026)**: catálogo com 7 serviços, requisições padrão, matriz de prioridade, SLA e contratos de apoio (`05`, `gov-8`); prazo calculado por chamado (`svc-1`) e aviso de violação com registro na trilha (`svc-2`); relatório mensal pelo painel (`svc-5`) | aprovação do catálogo; primeiro relatório mensal no comitê; disponibilidade medida (`ops-1`) |
| **APO12** Gestão de risco | 0 | 1 | 2 | S1: 20 achados identificados com severidade (`09`); sem matriz de probabilidade × impacto | Análise de riscos com tratamento (`gov-7`) |
| **APO13** Segurança | 1 | 1 | 2 | Base: senha com hash PBKDF2, JWT, RBAC parcial, bloqueio de segredos fracos em produção (`backend/app/config.py:89-118`). Lacunas A-01, A-06..A-09, A-20; sem política | Política de segurança (`gov-6`) e correções `seg-*` |
| **APO14** Dados | 0 | 1 | 3 | S1: inventário completo com bases legais aprovadas (`lgpd/02`). Retenção e descarte ainda não são praticados | Retenção automatizada (`priv-4`, `priv-5`); inventário mantido a cada mudança |
| **BAI03** Construção de soluções | 2 | 2 | 3 | Arquitetura modular, migrações Alembic, 45 testes automatizados (`backend/tests/`); sem testes de perfil nem do frontend | Testes de RBAC (`seg-3`); CI (`ops-3`) |
| **BAI06** Mudanças | 1 | 1 | 3 | Base: 19 PRs mesclados a partir de branches de feature, mas **todos os 71 commits são de um mesmo autor**, o que indica que não há revisão independente; deploy automático sem barreira (`render.yaml:10`). S1: processo de rodada com revisor independente definido, ainda sem execução em código. **Evidência (25/11/2026)**: CI no GitHub Actions (backend, frontend, teste de restauração) e deploy no Render só com checks verdes (`ops-3`); template de PR com checklist de privacidade e CHANGELOG versionado (`ops-4`); processo de mudanças com tipos, aprovação, janela, emergência e volta atrás (`12`, `gov-11`) | CI, template de PR e CHANGELOG (`ops-3`, `ops-4`, `gov-11`); revisão independente em toda rodada de código |
| **DSS01** Operações | 1 | 1 | 2 | Hospedagem em nuvem com health check (`render.yaml:9`), mas `/health` não testa o banco e não há monitoramento (A-11). **Evidência (25/11/2026)**: `/health/pronto` com banco, log de requisições sem dado pessoal e runbook de monitoramento (`ops-1`) | monitor externo ligado; T-05 no relatório mensal |
| **DSS02** Incidentes e requisições | 0 | 0 | 2 | Nenhum registro de incidentes ou requisições. **Evidência (25/11/2026)**: Central de Serviços com chamados, prioridade, SLA e trilha (`svc-1`) e tela `/chamados` com fila do titular (`svc-3`); plano de resposta a incidentes com dados (`lgpd-7`) | primeiro exercício de incidente; aprovação do plano |
| **DSS04** Continuidade | 0 | 0 | 2 | Sem backup próprio, RTO/RPO ou teste de restauração (A-10). **Evidência (25/11/2026)**: scripts de backup criptografado e restauração, RPO 24 h / RTO 4 h provisórios e teste de restauração automático (`ops-2`); plano de continuidade com BIA, RTO/RPO por serviço, cenários e testes (`11`, `gov-10`) | primeiro exercício de mesa; backup real agendado e cópia fora do local |
| **DSS05** Serviços de segurança | 1 | 1 | 2 | Autenticação e perfis existem; falhas de acesso a candidatos (A-02), credenciais padrão (A-01), upload (A-08), sessão (A-20). **Evidência (25/11/2026)**: trilha de auditoria completa — data e autor (`aud-1`), escrita e login (`aud-2`), leitura de dado pessoal (`aud-3`) e consulta pelo gestor, somente leitura e registrada (`aud-4`) | `seg-*`, `priv-1`, `priv-2` |
| **MEA01** Desempenho | 1 | 1 | 2 | Base: painel operacional com indicadores de negócio (alertas, pedidos, vagas); nenhum indicador de TI; indicador de alerta com defeito (A-03). **Evidência (25/11/2026)**: 15 indicadores do BSC calculados pelo sistema, com meta e situação, em `GET /governanca/indicadores` (`svc-4`) e no Painel de Governança, tela `/governanca` (`svc-5`) | uso do painel na pauta mensal do comitê (ata) |
| **MEA03** Conformidade externa | 0 | 1 | 2 | S1: papéis, enquadramento e inventário (`lgpd/01`, `lgpd/02`); decisões D-07 e D-08. Nenhum controle implementado ainda | RIPD (`lgpd-3`), controles `priv-*`, canal do titular (`priv-8`) |
| **MEA04** Asseguração | 0 | 2 | 2 | S1: auditoria planejada e executada com metodologia, critérios, evidências e relatório formal (`09`). **Evidência (25/11/2026)**: a trilha do sistema é consultável pelo gestor (`aud-4`), base para a reauditoria | Reauditoria com verificador independente da correção (`gov-12`) |

### 4.1 Visão consolidada

| Domínio | Objetivos | Média Base | Média S1 | Média Meta |
|---|---|---|---|---|
| EDM — Governança | EDM01, EDM03 | 0,0 | 0,5 | 2,0 |
| APO — Alinhar, planejar, organizar | APO05, APO09, APO12, APO13, APO14 | 0,4 | 1,0 | 2,2 |
| BAI — Construir, adquirir, implementar | BAI03, BAI06 | 1,5 | 1,5 | 3,0 |
| DSS — Entregar, servir, suportar | DSS01, DSS02, DSS04, DSS05 | 0,5 | 0,5 | 2,0 |
| MEA — Monitorar, avaliar, analisar | MEA01, MEA03, MEA04 | 0,3 | 1,3 | 2,0 |
| **Geral** | 16 objetivos | **0,50** | **0,94** | **2,19** |

```mermaid
xychart-beta
    title "Capacidade média por domínio COBIT"
    x-axis [EDM, APO, BAI, DSS, MEA]
    y-axis "Nível" 0 --> 5
    bar [0.0, 0.4, 1.5, 0.5, 0.3]
    bar [0.5, 1.0, 1.5, 0.5, 1.3]
    line [2.0, 2.2, 3.0, 2.0, 2.0]
```
*Barras: linha de base e após a Semana 1; linha: meta.*

## 5. Leitura dos resultados

1. **Ponto de partida típico de um MVP.** A capacidade técnica de construção (BAI03 = 2) é o único processo
   gerenciado. Governança, serviço, continuidade e conformidade estavam no nível 0. Isso confirma o parecer da
   auditoria: nível de controle inicial.
2. **A Semana 1 subiu principalmente processos documentais.** MEA04 foi a 2 porque a própria auditoria é a prática;
   APO05 foi a 2 porque o roadmap e a regra de priorização já estão em uso. EDM01, APO12, APO14 e MEA03 foram a 1,
   porque estão documentados, mas ainda não praticados. A regra da seção 2 impede que documentação sozinha conte como
   processo gerenciado.
3. **DSS é o domínio mais fraco e sem evolução até agora.** Continuidade (DSS04) e atendimento (DSS02) são zero.
   Para o negócio, isso significa que uma falha do banco pode parar o acompanhamento de pedidos sem plano de
   recuperação.
4. **A meta é moderada de propósito** (média 2,19). A TI tem papel de suporte, a empresa é pequena e a estratégia
   de adoção é de seguidor. A meta é nível 3 apenas onde há automação que padroniza o processo: dados (retenção
   automática), construção e mudanças (CI e template de PR).

## 6. Lacunas priorizadas

Ordem aplicando a regra de priorização (`03-modelo-governanca.md`, §9) às lacunas:

| # | Lacuna | Objetivos | Passos | Prazo |
|---|---|---|---|---|
| 1 | Controles de acesso e credenciais | DSS05, APO13 | `seg-1`, `priv-1`, `seg-3` | 01–04/12/2026 |
| 2 | Indicador confiável do negócio | MEA01 | `seg-2` | 02/12/2026 |
| 3 | Minimização e retenção de dados | APO14, MEA03 | `priv-2`..`priv-5` | 05–22/12/2026 |
| 4 | Apetite e análise de risco | EDM03, APO12 | `gov-7` | 16/12/2026 |
| 5 | Trilha de auditoria | MEA04, DSS05 | `aud-1`..`aud-4` | 23/12/2026–08/01/2027 |
| 6 | Catálogo, SLA e atendimento | APO09, DSS02 | `gov-8`, `svc-1`..`svc-3`, `priv-8` | 29/12/2026–07/01/2027 |
| 7 | Indicadores de TI e conformidade | MEA01 | `gov-5`, `svc-4`, `svc-5` | 14/12/2026–11/01/2027 |
| 8 | Continuidade e operação | DSS01, DSS04 | `ops-1`, `ops-2`, `gov-10` | 14–17/01/2027 |
| 9 | Processo de mudanças | BAI06 | `ops-3`, `ops-4`, `gov-11` | 15–18/01/2027 |
| 10 | Governança em funcionamento | EDM01 | comitê com pauta do §5.1 de `03` | mensal |

## 7. Critérios para a reavaliação (`gov-12`)

Para atingir a meta, cada objetivo precisa apresentar:

| Objetivo | Evidência exigida |
|---|---|
| EDM01 | Ata (decisões D-xx) de pelo menos uma reunião simulada do comitê, com a pauta fixa |
| EDM03 / APO12 | Matriz de riscos com dono e tratamento para cada risco alto |
| APO05 | Itens novos do backlog com nota calculada |
| APO09 / DSS02 | Chamados com prazo de SLA calculado e indicador de cumprimento |
| APO13 / DSS05 | Achados A-01, A-02, A-06..A-09 e A-20 resolvidos, com teste |
| APO14 | Job de retenção executando, com teste; inventário atualizado com OT-03, OT-11..OT-13 |
| BAI03 / BAI06 | CI verde em PR; template de PR com checklist; revisão independente registrada em toda rodada de código |
| DSS01 / DSS04 | Health check com banco; restauração de backup testada e documentada |
| MEA01 | Painel com indicadores do BSC calculados pelo sistema |
| MEA03 | RIPD aprovado; canal do titular funcionando |
| MEA04 | Reauditoria com status de cada achado, verificada por quem não implementou a correção |

## 8. Reavaliação final (`gov-12`, 25/11/2026)

A reavaliação aplica os critérios do §7 com a regra do §2: um documento sem a prática correspondente **não sobe o
nível além de 1**. As evidências de código vêm da reauditoria independente (`09` §11). Como **nada foi commitado,
implantado nem rodado no CI**, todo controle que depende de produção ou de uma reunião real conta como ainda não
praticado.

| Objetivo | Base | S1 | **Final** | Meta | Atingiu? | Por quê |
|---|---|---|---|---|---|---|
| **EDM01** Governança | 0 | 1 | **1** | 2 | Não | Modelo, comitê, RACI e 11 decisões registradas (D-01..D-11), mas **nenhuma ata de reunião do comitê** (critério do §7). A pauta está pronta (`13` §6) |
| **EDM03** Otimização de risco | 0 | 0 | **2** | 2 | Sim | Apetite definido e matriz com dono e tratamento por risco (`07`); nenhum risco alto; a análise foi revisada a cada rodada (v1.0 a v1.21) |
| **APO05** Portfólio | 1 | 2 | **2** | 2 | Sim | Roadmap executado em 54 rodadas registradas, na ordem de prioridade; itens novos do Backlog priorizados a cada rodada. Ressalva: a nota numérica do `03` §9 não foi calculada item a item |
| **APO09** Acordos de serviço | 0 | 0 | **2** | 2 | Sim | Catálogo e SLA (`05`); prazo calculado por chamado, aviso de violação e T-03 no painel, com teste |
| **APO12** Gestão de risco | 0 | 1 | **2** | 2 | Sim | Registro com 23 riscos, tratamento e dono, recalculado a cada mudança; RIPD |
| **APO13** Segurança | 1 | 1 | **1** | 2 | Não | Política (`06`) com 13 controles implementados e 12 parciais, mas o critério exige A-01, A-02, A-06..A-09 e A-20 resolvidos: **A-01, A-06 e A-20 estão parciais** (`09` §11) |
| **APO14** Dados | 0 | 1 | **3** | 3 | Sim | Inventário mantido em toda rodada (OT-01..OT-14); retenção e anonimização **automáticas** e testadas; descarte de logs, trilha, chamados e pedidos por job |
| **BAI03** Construção | 2 | 2 | **2** | 3 | Não | 711 testes no backend e 98 no frontend, padrões reutilizáveis (`exigir_perfis`, `descrever_erro`). Mas o nível 3 exige **CI verde em PR**, e o CI nunca rodou; a 1ª execução vai falhar (A-27) |
| **BAI06** Mudanças | 1 | 1 | **2** | 3 | Não | Revisão independente registrada em toda rodada de código (com 2 ciclos quando houve achado alto); template de PR, CHANGELOG e processo (`12`). Falta a prática padronizada: PR com CI verde e `main` protegida |
| **DSS01** Operações | 1 | 1 | **2** | 2 | Sim | `/health/pronto` com banco, log sem dado pessoal, runbook de monitoramento, testes. Ressalva: monitor externo ainda não ligado |
| **DSS02** Incidentes e requisições | 0 | 0 | **2** | 2 | Sim | Chamados com prioridade, SLA e indicador; fila do titular; plano de incidentes com dados (`lgpd/07`) |
| **DSS04** Continuidade | 0 | 0 | **2** | 2 | Sim | RPO/RTO por serviço (`11`); backup criptografado; **restauração testada** em PostgreSQL descartável (rodadas 46–47) e automatizada no CI. Ressalva: backup diário real não agendado |
| **DSS05** Serviços de segurança | 1 | 1 | **1** | 2 | Não | Trilha, RBAC, logs e imagens endurecidas, mas o critério é o mesmo do APO13: A-01, A-06 e A-20 parciais. Há também os pendentes A-22 e A-24 e o novo A-28 |
| **MEA01** Desempenho | 1 | 1 | **2** | 2 | Sim | 15 indicadores do BSC calculados pelo sistema, com meta e situação, no painel `/governanca` |
| **MEA03** Conformidade externa | 0 | 1 | **1** | 2 | Não | Programa LGPD completo e controles `priv-*` implementados, mas o critério exige **RIPD aprovado** e **canal funcionando**: o RIPD aguarda o encarregado e o canal ainda não foi implantado |
| **MEA04** Asseguração | 0 | 2 | **2** | 2 | Sim | Reauditoria com status de cada achado, **verificada por quem não implementou as correções** (`09` §11) |

### 8.1 Visão consolidada final

| Domínio | Base | S1 | **Final** | Meta |
|---|---|---|---|---|
| EDM — Governança | 0,0 | 0,5 | **1,5** | 2,0 |
| APO — Alinhar, planejar, organizar | 0,4 | 1,0 | **2,0** | 2,2 |
| BAI — Construir, adquirir, implementar | 1,5 | 1,5 | **2,0** | 3,0 |
| DSS — Entregar, servir, suportar | 0,5 | 0,5 | **1,75** | 2,0 |
| MEA — Monitorar, avaliar, analisar | 0,3 | 1,3 | **1,67** | 2,0 |
| **Geral (16 objetivos)** | **0,50** | **0,94** | **1,81** | **2,19** |

```mermaid
xychart-beta
    title "Capacidade média por domínio COBIT: base, final e meta"
    x-axis [EDM, APO, BAI, DSS, MEA]
    y-axis "Nível" 0 --> 3
    bar [0.0, 0.4, 1.5, 0.5, 0.3]
    bar [1.5, 2.0, 2.0, 1.75, 1.67]
    line [2.0, 2.2, 3.0, 2.0, 2.0]
```
*Barras: linha de base e final; linha: meta.*

### 8.2 Leitura

1. **A capacidade média subiu de 0,50 para 1,81**, mais que o triplo. **10 dos 16 objetivos atingiram a meta**, e o
   APO14 chegou a 3 porque retenção e descarte são automáticos.
2. **Os 6 que ficaram abaixo** (EDM01, APO13, DSS05, MEA03, BAI03 e BAI06) se dividem em dois grupos:
   - **por ação de pessoas**:
     - reunir o comitê (EDM01);
     - aprovar o RIPD (MEA03);
     - desativar as contas demo (A-01);
     - fazer o push com CI verde (BAI03, BAI06);
   - **por código ainda pendente**: cookie `HttpOnly` (A-20), limite por IP com o proxy configurado (A-06, A-28) e o
     A-21/A-27, que hoje deixaria o CI vermelho.
3. **Com essas ações, a média projetada é 2,19**, igual à meta: EDM01, APO13, DSS05 e MEA03 sobem para 2, e BAI03 e
   BAI06 para 3. Nenhuma dessas ações exige um projeto novo. São os itens do §9 do relatório final (`13`).

## Referências

- ISACA. *COBIT 2019 Framework: Introduction and Methodology*. ISACA, 2018 (níveis de capacidade e fatores de desenho).
- ISACA. *COBIT 2019 Design Guide: Designing an Information and Technology Governance Solution*. ISACA, 2018.
- ISACA. *COBIT 2019 Framework: Governance and Management Objectives*. ISACA, 2018.
- FERNANDES, A. A.; ABREU, V. F. *Governança Digital 4.0*. Brasport, 2019.
- MOLINARO, C. R. *Gestão de tecnologia da informação – Governança de TI*. LTC, 2010.

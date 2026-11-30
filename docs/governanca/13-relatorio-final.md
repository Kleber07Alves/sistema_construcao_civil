# Relatório Final — Governança de TI do Sistema de Gestão para Construção Civil

**Sistema de Gestão para Construção Civil**
Disciplina: Gestão e Governança de TI (ITI-020) — FATEC Carapicuíba, ADS
Equipe: Kleber Kauã, Gustavo Borges, Kevin Torquato e Amanda Ribeiro
Versão 1.0 · 25/11/2026 · Passo `gov-12` · COBIT MEA01, MEA04, EDM01

> **Cenário simulado.** O grupo atuou como a área de TI de uma construtora familiar de Belo Horizonte, sem acesso
> direto à empresa (D-03). Premissas estão marcadas como P-xx. Toda a documentação está em `docs/governanca/` e
> `docs/operacao/`, e o histórico das 54 rodadas de trabalho está no vault do projeto.

---

## 1. Sumário executivo

O MVP de Engenharia de Software III resolvia os dois problemas do negócio: atraso de materiais e falta de mão de obra.
Mas operava com **nível de controle inicial**. A auditoria de 24/11/2026 encontrou credenciais padrão, nenhuma
trilha de auditoria e currículos de candidatos sem controle de acesso, retenção ou transparência (`09` §10).

Em 54 rodadas, cada artefato de governança gerou uma melhoria concreta no sistema:

| Dimensão | Antes | Agora |
|---|---|---|
| Capacidade COBIT média (16 objetivos) | **0,50** | **1,81**, com meta de 2,19; 10 de 16 objetivos na meta (`04` §8) |
| Riscos altos | **6** | **0**; soma dos níveis de 279 para 193 (`07`) |
| Controles ISO 27002 | maioria inexistente | **13 implementados**, 12 parciais, 2 planejados (`06`) |
| Achados de auditoria (26) | 20 abertos | **14 resolvidos**, 8 parciais, 1 risco aceito, 3 pendentes (`09` §11) |
| Testes automatizados | 45 (backend) | **711** no backend e **98** no frontend, mais o teste de restauração do backup |
| Indicadores do BSC calculados pelo sistema | 0 | **15**, no Painel de Governança |

**O desenho dos controles está pronto, mas ainda não foi posto em operação.** Nada foi commitado nem implantado, o CI
nunca rodou e as aprovações formais estão pendentes. A reauditoria independente recomenda **não carregar dados reais
de candidatos** antes dos itens do §9. Os quatro primeiros são pré-requisito.

## 2. Objetivos e alinhamento

O PETI (`01`) ligou os objetivos de negócio aos de TI pela cascata do COBIT 2019:

| Objetivo de negócio (`01` §4) | Objetivos de TI (`01` §6) | Onde o projeto entregou |
|---|---|---|
| ON-01: reduzir paradas de obra por falta de material | OTI-01: alerta de risco confiável | Faixas do alerta corrigidas (A-03); P-01, P-04 e F-01 no painel |
| ON-02: contratar mão de obra especializada mais rápido | OTI-02: triagem explicável e revisada por pessoas | Ranking com motivos e decisão humana registrada (`priv-7`) |
| ON-03: cumprir a LGPD | OTI-03, OTI-04: dados só no necessário; titulares no prazo | Programa LGPD completo; retenção automática; canal do titular com SLA de 15 dias |
| ON-04: manter a operação mesmo com falhas de TI | OTI-06: serviço disponível e recuperável | Health com banco, backup testado, plano de continuidade |
| ON-05: decidir com informação confiável | Indicadores calculados pelo sistema | 15 indicadores do BSC no Painel de Governança |
| ON-06: custo de TI compatível com o porte | OTI-09: TCO conhecido e controlado | TCO em 3 cenários; F-02 estimado em 0,56% |
| ON-04 e ON-05: mudanças sem quebrar a produção | OTI-07: mudanças entregues sem quebrar a produção | CI, template de PR, CHANGELOG e processo de mudança |

## 3. Cobertura da ementa (ITI-020)

| Tema da ementa | Documento | Melhoria no sistema |
|---|---|---|
| Planejamento estratégico e alinhamento negócio-TI | `01-peti.md` (SWOT, SAM, cascata COBIT) | Roadmap priorizado e executado |
| Balanced Scorecard | `02-bsc.md` (26 indicadores) | `GET /governanca/indicadores` e tela `/governanca` |
| Governança corporativa e de TI | `03-modelo-governanca.md` (comitê, RACI, três linhas) | RBAC derivado da RACI, com matriz testada |
| COBIT | `04-cobit-maturidade.md` (16 objetivos, as-is e final) | Evidências de código por objetivo |
| ITIL, catálogo de serviços e SLA | `05-catalogo-servicos-sla.md`, `12-gestao-mudancas.md` | Central de Serviços com SLA e aviso de violação |
| ISO/IEC 27001/27002 e segurança | `06-politica-seguranca.md`, `07-analise-riscos.md` | Correções `seg-*`, logs sem dado pessoal, imagens endurecidas |
| Planejamento de sistemas e infraestrutura | `01` §8, `11-infra-continuidade.md` | `/health/pronto`, backup, Docker sem root |
| Custos de TI | `10-custos-tco.md` | Base do orçamento (T-02) |
| Auditoria de sistemas | `09-relatorio-auditoria.md` (inicial e reauditoria) | Trilha de auditoria completa e consulta pelo gestor |
| LGPD (eixo transversal, D-06) | `lgpd/01` a `lgpd/08` | Minimização, mascaramento, retenção, direitos do titular, decisão humana |

## 4. O que foi entregue

**Documentos de governança** (13 em `docs/governanca/`, 8 em `lgpd/`, 3 runbooks em `docs/operacao/`):
- PETI, BSC, modelo de governança, maturidade COBIT, catálogo e SLA, política de segurança, análise de riscos,
  relatório de auditoria, TCO, continuidade, gestão de mudanças, este relatório e o roteiro da apresentação;
- papéis e escopo, inventário (ROPA), RIPD, política de privacidade, retenção, atendimento ao titular, incidentes e
  transferência internacional;
- monitoramento, backup e restauração, integração contínua.

**Melhorias no sistema**, por frente:

| Frente | Entregas |
|---|---|
| Segurança (`seg-*`) | Seed só fora de produção; faixas do alerta; testes de RBAC; limite de login; PyJWT; upload seguro; redirect seguro |
| Privacidade (`priv-*`) | Acesso só de gestor e RH; minimização; mascaramento; base legal e retenção; anonimização automática; direitos do titular; decisão humana; canal `/privacidade` |
| Auditoria (`aud-*`) | Data e autor; trilha de escrita, login e leitura de dado pessoal; tela `/auditoria` |
| Serviços (`svc-*`) | Central de Serviços com SLA; aviso de violação; tela de chamados; indicadores do BSC; Painel de Governança |
| Operação (`ops-*`) | Health com banco e logs sem dado pessoal; backup criptografado e restauração; CI e deploy só com CI verde; template de PR e CHANGELOG; imagens sem root, Node 24, `/docs` fechado |
| Correções extras | A-25 (logs com dado pessoal); A-26 (dependências críticas) |

**Processo**: toda rodada com código passou por **revisão independente**. Ela encontrou e fez corrigir, entre outros:
- uma URL malformada no script de restauração que desviaria a restauração para outro banco;
- dois erros de CI que só apareceriam no runner Linux;
- quebras de contrato da API que faltavam no CHANGELOG.

## 5. Resultados por indicador de governança

- **Achados**: dos 11 críticos e altos, **7 resolvidos** e 4 parciais por ação externa (`09` §11.4).
- **Riscos**: nenhum alto; o R-13 (componente vulnerável) chegou ao alvo; R-06, R-08 e R-09 dependem de práticas
  ainda não executadas (aprovação, exercício, agendamento).
- **COBIT**: APO14 em nível 3; EDM03, APO05, APO09, APO12, DSS01, DSS02, DSS04, MEA01 e MEA04 na meta 2.
- **BSC**: 15 indicadores automáticos. T-03 (SLA), L-01 (titular no prazo) e L-04 (acessos a currículo) passam a
  ser medidos assim que houver uso real.
- **Custo**: no cenário recomendado (B), o TCO é de cerca de **R$ 44,6 mil** no 1º ano, ou **0,56%** do faturamento
  premissa, abaixo da meta de 1% (`10`).

## 6. Pauta da primeira reunião do Comitê de TI e Privacidade

O EDM01 só chega ao nível 2 com uma **ata de reunião real**. A pauta abaixo, com a pauta fixa do `03` §5.1, já vem
preenchida com os dados atuais. A ata, com as decisões, é registrada pelo comitê depois da reunião.

1. **Indicadores do BSC**: Painel `/governanca` (depois do deploy).
2. **Achados abertos**: A-01, A-06, A-10, A-11, A-12, A-19, A-20, A-26 (parciais); A-21, A-22, A-24 (pendentes);
   A-27 a A-30 (novos).
3. **Mudanças**: publicação da versão 2.0.0 (`CHANGELOG.md`), que quebra contratos da API e inclui 6 migrações.
4. **Incidentes e SLA**: ainda sem dados de produção.
5. **Titulares**: canal pronto; depende do deploy.
6. **Decisões a tomar**:
   - aprovar a política de privacidade, o RIPD, o atendimento ao titular e os planos de incidente e continuidade;
   - aprovar o orçamento do cenário B (R$ 45 mil);
   - decidir sobre o Vercel Hobby;
   - aprovar a cópia do backup fora do local;
   - definir o gestor de TI e os dois responsáveis por acesso (R-17).

## 7. Lições aprendidas

1. **Teste local verde não basta.** Três problemas só apareceram na revisão ou na reauditoria, porque o ambiente
   local diferia do CI e da produção:
   - o glob do `npm test` no Node 20;
   - o socket do PostgreSQL no Ubuntu;
   - o modelo spaCy ausente (A-27).
2. **Documento não é prática.** A regra do `04` §2 impediu que a maturidade subisse só com papel. As lacunas que
   sobraram são, quase todas, de execução: reunião, aprovação, deploy.
3. **Revisão independente compensa.** Achados altos foram pegos antes de chegar ao código final, e a reauditoria
   corrigiu o próprio registro (A-02 estava desatualizado).
4. **Privacidade puxa segurança.** O eixo LGPD (D-06) levou à trilha de auditoria, à minimização, aos logs sem dado
   pessoal e à continuidade. São controles que protegem o negócio inteiro, não só o RH.
5. **Pessoas custam mais que nuvem.** Cerca de 90% do TCO são horas de trabalho, e a escolha de provedor quase não
   mexe no orçamento (`10` §8).

## 8. Limitações

- Cenário simulado: premissas de negócio, horas e faturamento não validadas com a empresa (D-03).
- Nada commitado, implantado nem executado no CI. A comprovação em operação é o primeiro passo do §9.
- Testes locais em Python 3.12, enquanto a produção e o CI usam 3.11.
- Preços dos provedores pesquisados em 25/11/2026; os da região de São Paulo ainda precisam ser conferidos.
- Ficou de fora do escopo executado o `lgpd-9` (privacy by design e ISO/IEC 27701), além das telas de RH e do resumo
  de currículo com LLM, que segue proibido pela D-05.

## 9. Plano de ação depois do projeto

Em ordem. Os quatro primeiros são **pré-requisito para dados reais** (reauditoria, `09` §11.5).

| # | Ação | Tipo | Achado ou passo |
|---|---|---|---|
| 1 | Corrigir o fallback do spaCy e baixar o modelo no CI | Código | A-21, A-27 |
| 2 | Commit, push, PR com CI verde e proteção da `main` | Ação + configuração | A-12, A-13, A-23 |
| 3 | Deploy da versão 2.0.0, com backup antes, e desativação das contas demo | Ação | A-26, A-01 |
| 4 | Configurar o uvicorn para o proxy do Render | Código | A-28, A-06, A-19 |
| 5 | Cookie de sessão `HttpOnly` + `Secure` | Código | A-20 |
| 6 | Primeira reunião do comitê, com ata e aprovações (§6) | Governança | EDM01, MEA03 |
| 7 | Agendar o backup diário, ligar o monitor externo, fazer a cópia fora do local | Operação | A-10, A-11 |
| 8 | Migrar para o cenário B (dados no Brasil) **antes do primeiro dado real** | Infraestrutura | A-17, D-11 |
| 9 | A-22, A-24, A-29, A-30 e o `lgpd-9` | Código e documentação | — |

Com os itens 1 a 6, a capacidade COBIT projetada chega a **2,19**, a meta.

## 10. Conclusão

O projeto mostrou, num sistema real, o ciclo completo da governança de TI: diagnóstico (auditoria, COBIT as-is),
direção (PETI, BSC, modelo de governança), controles (política de segurança, programa LGPD, catálogo, continuidade,
mudanças), implementação com evidência em código e testes, e verificação independente (reauditoria). O sistema saiu
de um MVP funcional com nível de controle inicial para um desenho de controles gerenciado. O que falta é sobretudo
**colocar em operação** o que já está pronto, e o plano do §9 diz como.

## Anexo — Documentos do projeto

| # | Documento | Passo |
|---|---|---|
| 01 | PETI | `gov-4` |
| 02 | BSC | `gov-5` |
| 03 | Modelo de governança e RACI | `gov-2` |
| 04 | Maturidade COBIT (as-is e final) | `gov-3`, `gov-12` |
| 05 | Catálogo de serviços e SLA | `gov-8` |
| 06 | Política de segurança | `gov-6` |
| 07 | Análise de riscos | `gov-7` |
| 09 | Relatório de auditoria e reauditoria | `gov-1`, `gov-12` |
| 10 | Custos e TCO | `gov-9` |
| 11 | Infraestrutura e continuidade | `gov-10` |
| 12 | Gestão de mudanças | `gov-11` |
| 13 | Este relatório | `gov-12` |
| 14 | Roteiro da apresentação | `gov-12` |
| lgpd/01–08 | Programa de privacidade | `lgpd-1` a `lgpd-8` |
| operacao/* | Runbooks de monitoramento, backup e CI | `ops-1` a `ops-3` |

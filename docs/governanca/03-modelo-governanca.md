# Modelo de Governança de TI

**Sistema de Gestão para Construção Civil**
Disciplina: Gestão e Governança de TI (ITI-020) — FATEC Carapicuíba, ADS
Versão 1.8 · 25/11/2026 (processo de mudanças no `12`, `gov-11`; consulta da trilha de auditoria, `aud-4`; Painel de Governança, `svc-5`; indicadores do BSC só para o gestor, `svc-4`; Central de Serviços, `svc-1`; decisão humana, `priv-7`; direitos do titular, `priv-6`; detalhe do candidato com registro de acesso, `aud-3`) · Objetivos COBIT: EDM01, APO01, APO05 · Achados relacionados: A-02, A-05

> **Cenário simulado.** A estrutura da construtora (sócios, setores, número de pessoas) é **premissa**, baseada na
> documentação original do projeto: empresa familiar de Belo Horizonte, com TI terceirizada.

---

## 1. Objetivo

Definir **quem decide sobre a TI, com base em quê e como isso é acompanhado** na construtora. O documento cobre:
- os princípios do modelo;
- a separação entre governança e gestão;
- a estrutura de decisão e os papéis;
- a matriz RACI dos processos de TI e de negócio;
- o controle de acesso do sistema derivado dessa matriz (RBAC-alvo);
- a regra de priorização do portfólio de TI.

## 2. Contexto organizacional (premissas)

| Área | Pessoas | Relação com o sistema |
|---|---|---|
| Diretoria | Sócio-diretor (presidente) e sócio-gestor (administrativo-financeiro) | Patrocina a TI; aprova riscos, orçamento e políticas |
| Engenharia e obras | Engenheiro responsável e mestres de obra | Perfil **gestor**: acompanha obras, alertas e indicadores |
| Compras e logística | Comprador | Perfil **operador**: pedidos, fornecedores, entregas |
| Recursos humanos | Analista de RH | Perfil **rh**: vagas, candidatos, ranking |
| TI (terceirizada) | Equipe do projeto (4 pessoas) | **Operador** no sentido da LGPD: desenvolve, opera e mantém o sistema |

O sócio-gestor acumula a função de **encarregado** pelo tratamento de dados pessoais (decisão D-08; `lgpd/01-papeis-e-escopo.md`, §5).

## 3. Princípios

**Governança corporativa (IBGC) aplicada à TI**

| Princípio | Como se aplica |
|---|---|
| Transparência | Indicadores de TI e de privacidade visíveis à diretoria (BSC, `02-bsc.md`); decisões registradas |
| Equidade | Mesmas regras de acesso para todos de um mesmo perfil; candidatos avaliados pelos mesmos critérios explicados |
| Prestação de contas | Trilha de auditoria (passo `aud-2`); cada mudança ligada a um achado ou objetivo; reauditoria final |
| Responsabilidade corporativa | Proteção de dados de candidatos externos; continuidade do sistema que evita parada de obra |

**Sistema de governança (COBIT 2019).** O modelo segue os seis princípios do COBIT 2019:
1. gerar valor para as partes interessadas: menos atrasos de material e contratação mais rápida;
2. abordagem holística: processos, pessoas, informação e tecnologia;
3. sistema dinâmico: revisão a cada reauditoria;
4. **governança distinta da gestão**;
5. adequação ao porte da empresa: estrutura enxuta, um comitê único;
6. cobertura de ponta a ponta: do negócio à hospedagem.

## 4. Governança × gestão

| | Governança (EDM) | Gestão (APO, BAI, DSS, MEA) |
|---|---|---|
| Verbos | **Avaliar, Dirigir, Monitorar** | **Planejar, Construir, Executar, Monitorar** |
| Quem | Diretoria e Comitê de TI e Privacidade | Gestor de TI, equipe de TI, donos de processo |
| Decide | O que a TI deve entregar, quanto risco é aceitável, quais políticas valem | Como entregar: backlog, código, operação, atendimento |
| Exemplos no projeto | Aprovar bases legais (D-07), tratar o RH como alto risco (D-08), aprovar o PETI e o BSC | Implementar `priv-1`, operar o deploy, atender chamados |
| Evidência | Decisões D-xx no registro de decisões | Notas de rodada, PRs, chamados, logs |

## 5. Estrutura de decisão

### 5.1 Comitê de TI e Privacidade

| Item | Definição |
|---|---|
| Composição | Sócio-diretor (presidente), sócio-gestor/encarregado, engenheiro responsável, analista de RH, gestor de TI |
| Frequência | Mensal (1 hora); extraordinária em caso de incidente de segurança ou com dados pessoais |
| Quórum | Presidente e mais dois membros, sempre com o encarregado quando houver pauta de dados pessoais |
| Pauta fixa | 1. Indicadores do BSC; 2. achados de auditoria abertos; 3. mudanças previstas e realizadas; 4. incidentes e chamados fora do SLA; 5. solicitações de titulares; 6. priorização do portfólio |
| Saídas | Decisões numeradas (D-xx) com contexto, alternativas e consequências; prioridades do mês |

### 5.2 Fluxo de decisão

```mermaid
flowchart TD
    N[Necessidade, achado ou risco] --> T[Gestor de TI registra no backlog<br/>e calcula a prioridade §8]
    T --> Q{Exige decisão de governança?<br/>risco alto · dado pessoal · custo · política}
    Q -- não --> G[Gestão executa:<br/>rodada → testes → revisão independente → registro]
    Q -- sim --> C[Comitê avalia e decide<br/>decisão D-xx]
    C --> G
    G --> M[Indicadores e reauditoria<br/>monitoram o resultado]
    M --> C
```

São sempre decisões de governança:
- tratar um novo dado pessoal ou uma nova finalidade;
- enviar dados a um terceiro (por exemplo, uma LLM) ou para outro país;
- aceitar um risco alto sem tratá-lo;
- contratar ou trocar um fornecedor de hospedagem;
- mudar uma política (segurança, privacidade, retenção, SLA).

### 5.3 Três linhas

| Linha | Quem | Papel |
|---|---|---|
| 1ª — gestão operacional | Equipe de TI e donos de processo | Executam os controles: código seguro, testes, perfis de acesso, retenção |
| 2ª — riscos e conformidade | Encarregado e revisor independente de código | Definem e checam os controles de privacidade e segurança; o revisor aplica o checklist P1–P9 a cada mudança |
| 3ª — auditoria | Auditoria de sistemas (`09-relatorio-auditoria.md` e reauditoria) | Avalia de forma independente se os controles funcionam |

> **Limitação de independência.** No cenário acadêmico, a mesma equipe desenvolve e audita. Para atenuar: (1) a
> revisão de código é feita por um revisor independente, que só recebe o diff e o objetivo; (2) na reauditoria
> (`gov-12`), cada achado deve ser verificado por um integrante que não implementou a correção.

## 6. Papéis e responsabilidades

| Papel | Quem | Responsabilidades principais |
|---|---|---|
| Diretoria (DIR) | Sócios | Patrocínio; aprova orçamento, apetite a risco e políticas; responde à ANPD como controlador |
| Comitê (COM) | Seção 5.1 | Avalia, dirige e monitora a TI; prioriza o portfólio; registra decisões |
| Encarregado (ENC) | Sócio-gestor | Canal com titulares e ANPD; orienta sobre LGPD; conduz o RIPD e a resposta a incidentes com dados |
| Gestor de TI (GTI) | Integrante da equipe (**a definir pelo grupo**) | Responde pela entrega e operação do sistema; mantém o backlog; leva pautas ao comitê |
| Equipe de TI (EQ) | Equipe do projeto | Desenvolve, testa, implanta e opera; mantém inventário e documentação técnica |
| Donos de processo (DP) | Engenheiro (obras), comprador (logística), analista de RH | Definem regras do seu processo; aprovam acessos do seu setor; validam entregas |
| Usuários (US) | Pessoas com perfil gestor, operador ou rh | Usam o sistema conforme a política; abrem chamados; não registram dados pessoais em campos livres |
| Auditoria/revisão (AUD) | Revisor independente de código; auditoria de sistemas | Revisa mudanças; audita controles; emite parecer |

## 7. Matriz RACI

**R** executa · **A** aprova e responde (um por linha) · **C** consultado · **I** informado

### 7.1 Processos de TI (COBIT 2019)

| Objetivo | Processo | DIR | COM | ENC | GTI | EQ | DP | US | AUD |
|---|---|---|---|---|---|---|---|---|---|
| EDM01 | Definir e revisar o modelo de governança | A | R | C | C | I | I | — | I |
| EDM03 | Definir o apetite a risco | A | R | C | C | I | C | — | C |
| APO02 | Elaborar o plano estratégico de TI (PETI) | A | C | C | R | C | C | — | — |
| APO05 | Priorizar o portfólio e o backlog | I | A | C | R | C | C | — | — |
| APO06 | Orçamento e custos de TI | A | C | — | R | C | — | — | — |
| APO09 | Catálogo de serviços e SLA | I | A | C | R | C | C | I | — |
| APO12 | Gestão de riscos de TI | I | A | C | R | C | C | — | C |
| APO13 | Segurança da informação | I | I | C | A | R | C | I | C |
| APO14 | Gestão de dados (inventário, retenção, descarte) | I | I | A | C | R | C | — | C |
| BAI03 | Desenvolver e alterar o sistema | — | I | C | A | R | C | — | C |
| BAI06 | Gerenciar mudanças (PR, CI, deploy; processo em `12-gestao-mudancas.md`) | — | I | — | A | R | I | I | C |
| DSS01 | Operar hospedagem e monitoramento | — | — | — | A | R | — | — | — |
| DSS02 | Atender incidentes e requisições (Central de Serviços) | — | I | C | A | R | C | C | — |
| DSS04 | Continuidade, backup e restauração | I | I | — | A | R | C | — | C |
| DSS05 | Gestão de acessos (contas e perfis) | — | — | C | C | R | A | I | I |
| MEA01 | Monitorar desempenho (BSC) | I | A | C | R | C | C | — | — |
| MEA03 | Conformidade com requisitos externos (LGPD) | A | C | R | C | C | C | — | C |
| MEA04 | Auditoria e asseguração | I | A | C | C | C | — | — | R |

### 7.2 Processos de negócio e de privacidade

| Processo | DIR | COM | ENC | GTI | EQ | DP | US | AUD |
|---|---|---|---|---|---|---|---|---|
| Registrar obras, pedidos e entregas | — | — | — | — | I | A | R | — |
| Abrir vaga e triar candidatos | — | — | I | — | — | A | R | — |
| Decidir sobre candidato (revisão humana do ranking) | — | — | C | — | — | A | R | — |
| Atender solicitação de titular | A | I | R | C | C | C | — | — |
| Responder a incidente com dados pessoais | A | I | R | C | R | I | I | — |
| Aplicar retenção e anonimização | I | — | A | C | R | I | — | C |
| Contratar ou trocar suboperador | A | C | C | R | C | — | — | — |
| Usar LLM externa com dados de candidatos | A | R | C | C | C | C | — | C |

## 8. Controle de acesso derivado da RACI (RBAC)

Princípios: **menor privilégio** (cada perfil acessa só o necessário à sua linha R/A na RACI) e **necessidade**
(LGPD, art. 6º III). O encarregado usa o perfil **gestor**. Situação atual levantada do código no commit `220888e`.

| Recurso | Atual | Alvo | Passo |
|---|---|---|---|
| Usuários (CRUD) | gestor | gestor | — |
| Obras: ler / criar e editar / excluir | todos / gestor, operador / gestor | igual | — |
| Fornecedores, pedidos, alertas e painel logístico: ler | todos | todos | — |
| Fornecedores e pedidos: criar, editar, entregar, recalcular | gestor, operador | igual | — |
| Pedidos: excluir (só pendentes); histórico de entregas: registrar | gestor, operador | igual | — |
| Fornecedores: excluir | gestor | igual | — |
| Notificações | gestor, operador | igual | — |
| Vagas: ler / escrever | todos / gestor, rh | igual | — |
| **Candidatos: listar** | gestor, rh, **sem currículo** (desde `priv-2`; antes: todos, com currículo) | gestor, rh, sem currículo | ~~`priv-1`~~, ~~`priv-2`~~ |
| **Ranking da vaga** | gestor, rh, só id/nome/cargo/experiência (desde `priv-2`; antes: todos, currículo completo) | gestor, rh, só id/nome/cargo/experiência + score e motivos (resumo e e-mail ficam na listagem) | ~~`priv-1`~~, ~~`priv-2`~~ |
| Candidato: detalhe com currículo | gestor, rh, **com registro de acesso** (desde `aud-3`; listagem e ranking também registrados) | gestor, rh, com registro de acesso | ~~`priv-2`~~, ~~`aud-3`~~ |
| Candidatos: criar, upload | gestor, rh | igual | — |
| Candidato: excluir | gestor, rh: **anonimização auditada** (desde `priv-6`; antes: exclusão física) | gestor, rh (anonimização auditada) | ~~`priv-6`~~ |
| Registrar decisão sobre candidato | rh, gestor (desde `priv-7`; revisão encadeada à decisão atual) | rh, gestor | ~~`priv-7`~~ |
| Direitos do titular (exportar, corrigir, anonimizar, revogar consentimento) | gestor, rh (desde `priv-6`) | gestor (encarregado), rh | ~~`priv-6`~~ |
| Trilha de auditoria: consultar | gestor, somente leitura (desde `aud-4`; API sem rota de escrita; cada consulta registrada na trilha) | gestor (somente leitura; ninguém altera nem apaga) | ~~`aud-4`~~ |
| Chamados: abrir / tratar | todos abrem e veem os próprios; gestor vê e trata todos; rh vê e acompanha os `lgpd` (API `svc-1`, tela `/chamados` `svc-3`) | todos / gestor | ~~`svc-1`~~, ~~`svc-3`~~ |
| Solicitação de titular (formulário público) | — | qualquer pessoa / tratada pelo gestor | `priv-8` |
| Indicadores do BSC (`GET /governanca/indicadores`) | gestor (desde `svc-4`) | gestor | ~~`svc-4`~~ |
| Painel de governança (tela `/governanca`) | gestor (desde `svc-5`; link no menu só para ele) | gestor | ~~`svc-5`~~ |
| Link "RH" no menu e página `/rh` | gestor, rh (desde `priv-1`; antes: todos) | gestor, rh | ~~`priv-1`~~ |

**Segregação de funções.** O perfil gestor concentra a administração de usuários e a consulta da auditoria. Como
atenuação: (1) a trilha de auditoria não tem rota de alteração nem de exclusão; (2) a criação, a alteração e a
desativação de usuários também são registradas na trilha. Criar um perfil `ti` separado fica como item a avaliar
quando a Central de Serviços existir.

## 9. Priorização do portfólio (APO05)

Todo item do backlog recebe notas de 1 a 5 em quatro critérios:

| Critério | 1 | 5 |
|---|---|---|
| **R** — Risco e conformidade | Sem risco relevante | Achado crítico ou obrigação legal descumprida |
| **V** — Valor ao negócio | Conveniência | Ataca diretamente atraso de materiais ou falta de mão de obra |
| **U** — Urgência | Pode esperar o próximo ciclo | Exposição ativa em produção |
| **E** — Esforço | Menos de uma rodada | Várias rodadas, migração, risco técnico |

**Prioridade = 0,4·R + 0,3·V + 0,2·U + 0,1·(6 − E)**

Faixas: ≥ 4,0 imediata (🔺) · 3,0–3,9 alta (⏫) · 2,0–2,9 média (🔼) · < 2,0 baixa (🔽).

**Regras de exceção**
- Dependências técnicas ou documentais definem a ordem entre itens de faixa próxima. Exemplo: `priv-4` depende do inventário e da política de retenção.
- Uma obrigação legal com decisão do comitê pode elevar a faixa. Exemplo: D-08 elevou `priv-7`.

**Aplicação a itens do roadmap e do backlog**

| Item | R | V | U | E | Prioridade | Faixa | No roadmap |
|---|---|---|---|---|---|---|---|
| `seg-1` Seed só fora de produção (A-01) | 5 | 3 | 5 | 1 | 4,4 | 🔺 | 🔺 ✔ |
| `priv-1` Candidatos só para gestor e rh (A-02) | 5 | 3 | 5 | 1 | 4,4 | 🔺 | 🔺 ✔ |
| `seg-2` Faixas do alerta logístico (A-03) | 3 | 5 | 4 | 1 | 4,0 | 🔺 | ⏫ → **ajustar para 🔺** |
| `priv-7` Revisão humana do ranking (A-16) | 5 | 3 | 3 | 3 | 3,8 | ⏫ | 🔺 (exceção: D-08) |
| `priv-2` Minimização nas respostas (A-14) | 4 | 2 | 4 | 2 | 3,4 | ⏫ | ⏫ ✔ |
| `ops-3` Integração contínua (A-12) | 3 | 2 | 2 | 2 | 2,6 | 🔼 | ⏫ (dependência de `gov-11`; manter) |
| Sessão em cookie HttpOnly (A-20) | 3 | 1 | 2 | 3 | 2,2 | 🔼 | backlog 🔼 ✔ |
| Telas de RH para criar vaga e candidato | 1 | 4 | 2 | 3 | 2,3 | 🔼 | opcional 🔽 |
| Vincular candidato a vaga | 1 | 3 | 1 | 3 | 1,8 | 🔽 | backlog 🔽 ✔ |

Resultado: a regra reproduz a ordem do roadmap. Há uma correção (`seg-2` sobe para 🔺) e duas divergências
justificadas (`priv-7` por decisão do comitê; `ops-3` por dependência do processo de mudanças). As telas de RH ficam
em 🔼 por valor ao negócio, mas seguem opcionais até a frente de privacidade do RH estar concluída.

## 10. Indicadores de governança

Detalhados no BSC (`02-bsc.md`, passo `gov-5`):
- % de decisões de governança registradas com contexto e alternativas;
- achados de auditoria abertos por severidade;
- % de mudanças com revisão independente registrada;
- comparecimento às reuniões do comitê (quórum atingido).

## 11. Pendências

| ID | Pendência | Encaminhamento |
|---|---|---|
| Pend-06 | Definir qual integrante será o gestor de TI e a divisão de papéis na equipe | Decisão do grupo |
| Pend-07 | Avaliar um perfil `ti` separado do gestor | Junto com `svc-1` |
| Pend-08 | Ajustar a prioridade de `seg-2` para 🔺 no roadmap | Feito nesta rodada |

## Referências

- IBGC. *Código das Melhores Práticas de Governança Corporativa*. 6. ed. IBGC, 2023.
- ISACA. *COBIT 2019 Framework: Introduction and Methodology* e *Governance and Management Objectives*. ISACA, 2018.
- IIA. *Modelo das Três Linhas do IIA 2020*. The Institute of Internal Auditors, 2020.
- FERNANDES, A. A.; ABREU, V. F. *Governança Digital 4.0*. Brasport, 2019.
- MOLINARO, C. R. *Gestão de tecnologia da informação – Governança de TI*. LTC, 2010.
- BRASIL. *Lei nº 13.709/2018 (LGPD)*, arts. 6º, 41 e 50.

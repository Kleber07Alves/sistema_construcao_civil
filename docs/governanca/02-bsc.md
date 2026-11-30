# Balanced Scorecard do Negócio e de TI

**Sistema de Gestão para Construção Civil**
Disciplina: Gestão e Governança de TI (ITI-020) — FATEC Carapicuíba, ADS
Versão 1.12 · 25/11/2026 (fontes de F-02 e T-02 no `10`, `gov-9`; fonte do T-06, `ops-4`; fontes de T-06 e T-09 no CI, `ops-3`; fonte do T-10, `ops-2`; fonte do T-05, `ops-1`; SLA de T-03/T-04 no catálogo `05`, `gov-8`; L-06 com o registro de incidentes, `lgpd-7`; Painel de Governança com `svc-5`; §7 implementado com `svc-4`, situação `acompanhamento`; T-03, T-04 e L-01 com `svc-1`; L-02, L-03 e P-03 atualizados com `priv-4`, `priv-5`, `aud-1`; AP-02 com `aud-2`; L-04 com `aud-3`; L-05 com `priv-7`) · Objetivos COBIT: MEA01 (desempenho), MEA03 (conformidade) · Base: `01-peti.md`

> **Nomenclatura.** Indicadores usam prefixos F, C, P, AP, T e L; os achados de auditoria usam A-xx.
>
> **Cenário simulado.** Metas de negócio derivam das premissas do PETI (P-04 a P-11). As fórmulas usam os dados que
> o sistema realmente guarda; quando um dado ainda não existe, a ficha indica o passo do roadmap que o cria.

---

## 1. Objetivo

Transformar os objetivos do PETI em **indicadores medidos**, organizados em três quadros:
1. **BSC do negócio** — as quatro perspectivas de Kaplan e Norton: financeira, clientes, processos internos, aprendizado e crescimento;
2. **BSC de TI** — as quatro perspectivas de Van Grembergen: contribuição corporativa, orientação ao usuário, excelência operacional e orientação para o futuro;
3. **Perspectiva de conformidade** — LGPD, acrescentada por causa do tratamento de dados de candidatos (decisões D-06 e D-08).

Os indicadores marcados como **sistema** são calculados pelo endpoint `GET /governanca/indicadores` (passo `svc-4`)
e exibidos no Painel de Governança (tela `/governanca`, só gestor, passo `svc-5`).

## 2. Mapa estratégico

A lógica de causa e efeito: pessoas e dados melhores → processos melhores → obras no prazo → resultado financeiro,
com conformidade e TI confiável sustentando tudo.

```mermaid
flowchart BT
    subgraph APR["Aprendizado e crescimento"]
        A1["Histórico de fornecedores<br/>suficiente (AP-01)"]
        A2["Uso efetivo do sistema (AP-02)"]
    end
    subgraph PRO["Processos internos"]
        P1["Alerta de risco acerta (P-01)"]
        P2["Menos atraso nas entregas (P-02)"]
        P3["Vagas preenchidas rápido (P-03)"]
    end
    subgraph CLI["Clientes"]
        C1["Obras sem material em risco (C-01)"]
    end
    subgraph FIN["Financeira"]
        F1["Menos pedidos atrasados (F-01)"]
        F2["Custo de TI proporcional (F-02)"]
    end
    subgraph CONF["Conformidade (LGPD)"]
        L1["Titular atendido no prazo"]
        L2["Retenção cumprida"]
    end
    subgraph TI["TI (Van Grembergen)"]
        T1["Disponível e recuperável"]
        T2["Mudanças seguras"]
    end
    A1 --> P1
    A2 --> P1
    A2 --> P3
    P1 --> P2
    P2 --> C1
    C1 --> F1
    T1 --> A2
    T2 --> T1
    CONF --> P3
    TI --> F2
```

## 3. BSC do negócio

| ID | Perspectiva | Indicador | Fórmula | Fonte | Disponível | Meta (dez/2027) | Freq. | Dono | Liga a |
|---|---|---|---|---|---|---|---|---|---|
| F-01 | Financeira | Pedidos entregues com atraso | `count(pedidos status = atrasado) / count(pedidos status ∈ {entregue, atrasado})` no período | `pedidos` | **sistema, hoje** | ≤ 15% | mensal | Dono do processo de compras | ON-01, OTI-01 |
| F-02 | Financeira | Custo de TI sobre o faturamento | `TCO anual de TI / faturamento anual` | `10-custos-tco.md` §7 + contabilidade | manual; estimativa de 0,56% no cenário B (`gov-9`) | ≤ 1% | anual | Diretoria | ON-06, OTI-09 |
| C-01 | Clientes | Obras ativas sem pedido em risco crítico | `count(obras em_andamento sem pedido pendente vermelho) / count(obras em_andamento)` | `obras`, `pedidos` | **sistema, hoje** | ≥ 85% | semanal | Engenheiro responsável | ON-01 |
| P-01 | Processos | Taxa de acerto do alerta | `count(pedidos atrasado com nivel_alerta ∈ {amarelo, vermelho}) / count(pedidos atrasado)` — o nível fica congelado na entrega | `pedidos` | **sistema, hoje** | ≥ 80% | mensal | Gestor de TI | OTI-01 |
| P-02 | Processos | Atraso médio das entregas | `avg(historico_entregas.dias_atraso)` no período | `historico_entregas` | **sistema, hoje** | −30% sobre 2026 (P-09) | mensal | Dono do processo de compras | ON-01 |
| P-03 | Processos | Tempo médio de preenchimento de vaga | `avg(encerrada_em − criado_em)` das vagas encerradas no período | `vagas` | `criado_em` existe desde 24/11/2026 (`aud-1`); falta a coluna `encerrada_em` (Backlog) | ≤ 20 dias | mensal | Analista de RH | ON-02, OTI-02 |
| P-04 | Processos | Pedidos pendentes em vermelho | `count(pedidos status = pendente e nivel_alerta = vermelho)` | `pedidos` (já no `/logistico/dashboard`) | **sistema, hoje** | tendência de queda | diária | Dono do processo de compras | ON-01 |
| AP-01 | Aprendizado | Fornecedores com histórico suficiente | `count(fornecedores total_pedidos ≥ 5) / count(fornecedores)` | `fornecedores` | **sistema, hoje** | ≥ 70% | trimestral | Gestor de TI | OTI-01 (calibração) |
| AP-02 | Aprendizado | Usuários ativos que usaram o sistema no mês | `count(usuários distintos com login no mês) / count(usuários ativos)` | `audit_log` (`acao = login`) | **calculável desde 24/11/2026** (`aud-2`) | ≥ 90% | mensal | Gestor de TI | ON-05 |

## 4. BSC de TI (Van Grembergen)

| ID | Perspectiva | Indicador | Fórmula | Fonte | Disponível | Meta (jan/2027 · dez/2027) | Freq. | Dono | Liga a |
|---|---|---|---|---|---|---|---|---|---|
| T-01 | Contribuição corporativa | Objetivos de TI na meta | `count(OTI com meta atingida) / 9` | este BSC (avaliação no comitê) | manual | — · ≥ 7/9 | trimestral | Comitê | OTI-08 |
| T-02 | Contribuição corporativa | Desvio do orçamento de TI | `(gasto real − orçado) / orçado` | `10-custos-tco.md` §10–§11 (orçamento do cenário B, R$ 45 mil no 1º ano) | manual, trimestral (`gov-9`) | — · ±10% | trimestral | Diretoria | OTI-09 |
| T-03 | Orientação ao usuário | Chamados resolvidos no SLA | `count(chamados status=resolvido com resolvido_em ≤ prazo_sla) / count(chamados status=resolvido)`; cancelados ficam fora | `chamados` | **calculável desde 25/11/2026** (`svc-1`; SLA: catálogo `05` §5.2, `gov-8`; substitui a P-17) | ≥ 90% · ≥ 95% | mensal | Gestor de TI | OTI-07 |
| T-04 | Orientação ao usuário | Tempo médio de resolução de chamado | `avg(resolvido_em − criado_em)` dos resolvidos, por prioridade | `chamados` | **calculável desde 25/11/2026** (`svc-1`) | dentro do SLA (`05` §5.2: crítica 8 h, alta 24 h, média 3 dias, baixa 7 dias) | mensal | Gestor de TI | OTI-07 |
| T-05 | Excelência operacional | Disponibilidade mensal | `1 − (minutos indisponível / minutos do mês)` em horário comercial | monitor externo sobre `/health/pronto` (`docs/operacao/monitoramento.md`) | endpoint pronto (`ops-1`); medição quando o monitor for ligado | ≥ 99% · ≥ 99,5% | mensal | Equipe de TI | ON-04, OTI-06 |
| T-06 | Excelência operacional | Mudanças com CI verde e revisão independente | `count(PRs mesclados com CI verde e revisão registrada) / count(PRs mesclados)` | checks do CI no GitHub (`ci.yml`, desde `ops-3`) + notas de rodada | CI (`ops-3`), template de PR (`ops-4`) e processo (`12` §9, que também define a taxa de falha de mudança); medição a partir do primeiro PR | 100% · 100% | mensal | Gestor de TI | OTI-07 |
| T-07 | Excelência operacional | Achados críticos ou altos abertos | `count(achados severidade ∈ {crítica, alta} e status ≠ resolvido)` | relatório de auditoria / vault | manual, hoje | 0 · 0 | mensal | Comitê | OTI-05 |
| T-08 | Orientação para o futuro | Capacidade COBIT média | média dos níveis dos 16 objetivos | `04-cobit-maturidade.md` | manual, hoje | 2,19 · 2,5 | semestral | Comitê | OTI-08 |
| T-09 | Orientação para o futuro | Testes automatizados | `nº de testes no backend + frontend` e, depois, % de cobertura | `pytest`, `npm test` (CI) | **hoje** (contagem, no log do CI desde `ops-3`); cobertura: Backlog | ≥ 300 · cobertura ≥ 80% | por mudança | Equipe de TI | OTI-07 |
| T-10 | Excelência operacional | Restauração de backup testada | `dias desde o último teste de restauração bem-sucedido` | saída de `scripts/backup/testar_restauracao.sh` e restauração trimestral do último backup real (`docs/operacao/backup-restauracao.md` §6) | desde `ops-2` | ≤ 90 dias | trimestral | Equipe de TI | OTI-06 |

## 5. Perspectiva de conformidade (LGPD)

| ID | Indicador | Fórmula | Fonte | Disponível | Meta | Freq. | Dono | Liga a |
|---|---|---|---|---|---|---|---|---|
| L-01 | Solicitações de titulares respondidas no prazo | `count(chamados tipo lgpd resolvidos até prazo_sla) / count(chamados tipo lgpd resolvidos)`; o prazo do lgpd é o legal (15 dias, fim do dia) | `chamados` | **calculável desde 25/11/2026** (`priv-8` + `svc-1`) | 100% | mensal | Encarregado | OTI-04 |
| L-02 | Candidatos com retenção vencida | `count(candidatos retencao_ate < hoje e anonimizado_em nulo)` | `candidatos` | **cobrável desde 24/11/2026** (`priv-4`, `priv-5`; job diário) | 0 | diária | Encarregado | OTI-03 |
| L-03 | Candidatos com base legal registrada | `count(candidatos base_legal não nula) / count(candidatos não anonimizados)` | `candidatos` | **calculável desde 24/11/2026** (`priv-4`; coluna obrigatória) | 100% | mensal | Encarregado | OTI-03 |
| L-04 | Acessos a currículo por usuário | `count(audit_log acao = visualizou_curriculo) agrupado por usuario_id` no mês | `audit_log` | **calculável desde 24/11/2026** (`aud-3`); hoje a tela de RH não abre o detalhe, então o valor tende a zero até ela usar `GET /rh/candidatos/{id}` (Backlog) | sem meta fixa: o comitê investiga desvios (acima de 3× a média) | mensal | Encarregado | OTI-03 |
| L-05 | Decisões sobre candidato com revisão humana | `count(decisoes_candidato com criado_por_id) / count(decisoes_candidato)` | `decisoes_candidato` | **calculável desde 24/11/2026** (`priv-7`); por construção a API sempre grava o responsável | 100% | mensal | Analista de RH | OTI-02 |
| L-06 | Incidentes com dados comunicados no prazo | `count(incidentes comunicados à ANPD em ≤ 3 dias úteis) / count(incidentes comunicáveis)` | registro de incidentes (`lgpd/07` §8) | desde `lgpd-7` | 100% | por evento | Encarregado | ON-03 |
| L-07 | Achados de privacidade abertos | `count(A-02, A-14..A-20 com status ≠ resolvido)` | vault / relatório | manual, hoje | 0 críticos ou altos | mensal | Encarregado | ON-03 |

## 6. Situação atual (24/11/2026)

Indicadores que já dá para apurar, ou que dependem de avaliação manual:

| ID | Valor | Observação |
|---|---|---|
| T-07 | 7 achados altos abertos (A-02 em andamento, A-04, A-10, A-15, A-16, A-18, A-19) e 1 crítico em andamento (A-01) | Os altos A-03 e A-14 já estão resolvidos |
| T-08 | 0,94 | Após a Semana 1 (`04-cobit-maturidade.md`) |
| T-09 | 277 testes no backend + 28 no frontend = 305 | Antes do projeto: 45 |
| L-07 | 7 abertos ou em andamento (A-02, A-15..A-20); 1 resolvido (A-14) | Frente PRIV em curso |
| F-01, C-01, P-01, P-02, P-04, AP-01 | — | Calculáveis hoje, mas o banco de produção não foi consultado (sem acesso, §3 do relatório de auditoria) |

## 7. Endpoint de indicadores (`svc-4`, implementado)

`GET /governanca/indicadores?inicio=&fim=` (só perfil gestor; `backend/app/routers/governanca.py`, cálculo em
`backend/app/services/indicadores.py`) devolve os indicadores automáticos do período. O padrão é o mês corrente no
horário de Brasília. Período com `inicio > fim` ou maior que 366 dias recebe 422.

Formato da resposta: `{periodo: {inicio, fim}, gerado_em, indicadores: [...]}`. Formato de cada item:
`{id, nome, perspectiva, valor, meta, unidade, situacao, periodo, detalhe?}`.

| `situacao` | Quando |
|---|---|
| `na_meta` / `fora_da_meta` | Há valor e meta numérica |
| `sem_dados` | Denominador zero ou fonte ainda inexistente; `valor` é `null`, **nunca zero** |
| `acompanhamento` | Extensão desta versão: indicador sem meta numérica verificável no sistema (P-02, P-04, T-04) |

| ID | Fonte / cálculo | Tipo |
|---|---|---|
| F-01 | Pedidos `atrasado` ÷ (`entregue` + `atrasado`), pela data real de entrega no período | % |
| C-01 | Obras em andamento sem pedido pendente em alerta vermelho ÷ obras em andamento (foto do momento) | % |
| P-01 | Atrasados que tinham alerta amarelo/vermelho ÷ atrasados no período | % |
| P-02 | Média de `historico_entregas.dias_atraso` pelo mês de referência, sempre em **meses inteiros** (o mês do início entra completo); a meta de −30% depende da base de 2026 | acompanhamento |
| P-03 | Sempre `sem_dados` até existir `vagas.encerrada_em` (Backlog) | — |
| P-04 | Pedidos pendentes em alerta vermelho (foto do momento) | acompanhamento |
| AP-01 | Fornecedores com 5 ou mais pedidos ÷ fornecedores (foto) | % |
| AP-02 | Usuários distintos com `login` no período ÷ usuários ativos **hoje** (limitação: em períodos passados, desativados saem e novos entram no denominador) | % |
| T-03 | Chamados resolvidos no período dentro do SLA ÷ resolvidos (cancelados ficam fora) | % |
| T-04 | Horas médias até a resolução dos chamados comuns (sem `lgpd`); `detalhe` por prioridade | acompanhamento |
| L-01 | Chamados `lgpd` resolvidos no prazo ÷ `lgpd` resolvidos | % |
| L-02 | Candidatos com retenção vencida e não anonimizados (foto); contagem, zero é valor real | contagem |
| L-03 | Candidatos com base legal ÷ não anonimizados | % |
| L-04 | Eventos `visualizou_curriculo` no período; `detalhe` por id de usuário; fora da meta se algum usuário passar de 3× a média | contagem |
| L-05 | Decisões sobre candidatos com responsável registrado ÷ decisões do período | % |

Ficam fora do endpoint: os indicadores manuais (F-02, T-01, T-02, T-07, T-08, L-06, L-07), apresentados no comitê,
e os que dependem de passos futuros (T-05, T-06, T-09). Testes: `backend/tests/test_indicadores.py`.

**Painel (`svc-5`).** A tela `/governanca` (`frontend/app/governanca/page.tsx`, regras em `frontend/lib/governanca.ts`)
mostra o mês escolhido (padrão: mês corrente em Brasília). No topo fica um resumo por situação; abaixo, os cartões
agrupados por perspectiva, cada um com valor, meta e selo da situação. "Sem dados" aparece como "—". O detalhe do L-04
mostra só o id do funcionário com mais acessos e a média, sem o nome (minimização).

## 8. Ritual de uso

| Quando | O quê | Quem |
|---|---|---|
| Diário | P-04 e L-02 no painel | Compras e encarregado |
| Mensal | Todos os indicadores mensais na pauta fixa do comitê (`03-modelo-governanca.md`, §5.1) | Comitê |
| Trimestral | T-01, T-02, AP-01, T-10; revisão de metas | Comitê |
| Anual | Revisão do BSC junto com o PETI | Diretoria |

Um indicador fora da meta por dois meses seguidos vira item do backlog, com prioridade calculada pela regra do `03`, §9.

## Referências

- KAPLAN, R. S.; NORTON, D. P. *The Balanced Scorecard: Translating Strategy into Action*. Harvard Business School Press, 1996.
- VAN GREMBERGEN, W.; DE HAES, S. *Enterprise Governance of Information Technology*. Springer, 2009 (IT Balanced Scorecard).
- ISACA. *COBIT 2019 Framework: Governance and Management Objectives* — MEA01, MEA03. ISACA, 2018.
- FERNANDES, A. A.; ABREU, V. F. *Governança Digital 4.0*. Brasport, 2019.
- BRASIL. *Lei nº 13.709/2018 (LGPD)*, arts. 19, 20, 48.

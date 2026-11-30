# LGPD 05 — Política de Retenção e Descarte de Dados Pessoais

**Sistema de Gestão para Construção Civil** · Programa de Privacidade
Disciplina: Gestão e Governança de TI (ITI-020) — FATEC Carapicuíba, ADS
Versão 1.7 · 25/11/2026 (OT-14 chamados, `svc-1`; expurgo das solicitações do titular, `priv-8`; decisão humana, `priv-7`; §5 implementado, `priv-6`; §8.1 e §8.2 implementados; §4 com datas generalizadas; trilha e expurgo implementados, `aud-2`) · LGPD arts. 15, 16 e 18 · ISO/IEC 27002:2022 8.10 · COBIT APO14
Achado: A-18 · Riscos: R-05 (retenção indefinida), R-23 (reidentificação) · Base: `02-inventario-dados.md`

> **Cenário simulado.** Prazos de negócio são **premissas** (P-12 a P-16), propostas ao controlador. Os prazos que
> têm base legal indicam a norma.

---

## 1. Objetivo

Definir, para cada dado pessoal do sistema:
- **por quanto tempo** ele é guardado;
- **o que dispara** a contagem do prazo;
- **o que acontece no fim**: anonimização ou eliminação;
- **quem** faz e **como** isso é comprovado.

A política encerra o achado A-18 no plano documental e especifica os passos `priv-4` (campos) e `priv-5` (job de anonimização).

## 2. Princípios

1. **Término do tratamento** (art. 15): o dado deixa de ser tratado quando a finalidade é alcançada, o prazo vence, o titular revoga o consentimento ou a ANPD determina.
2. **Conservação só nas hipóteses do art. 16**: cumprimento de obrigação legal (I), estudo por órgão de pesquisa com anonimização sempre que possível (II), transferência a terceiro dentro da lei (III) ou uso exclusivo do controlador, **anonimizado e sem acesso de terceiros** (IV).
3. **Anonimizar é o padrão**: a construtora quer manter estatísticas de recrutamento (quantos candidatos por cargo, tempo de seleção). Por isso, em vez de eliminar, aplica-se a anonimização da §4, que mantém só dados sem identificação (art. 16 IV).
4. **Automático quando possível**: um job diário aplica os prazos de candidatos. O processo não depende de alguém lembrar.
5. **Comprovável**: cada descarte gera registro e entra no indicador L-02 do BSC.

## 3. Tabela de retenção

| Operação (`02`) | Dado | Gatilho do prazo | Prazo | No fim do prazo | Fundamento | Mecanismo | Dono |
|---|---|---|---|---|---|---|---|
| OT-01 Triagem | Candidato: nome, e-mail, cargo, experiência, habilidades, resumo | Data da coleta (`coletado_em`) | **6 meses** (P-12), renovado enquanto o candidato estiver em processo seletivo aberto | Anonimizar (§4) | Art. 15 I; art. 16 IV para as estatísticas | Job diário (`priv-5`) | Encarregado |
| OT-01 Triagem | Texto bruto do currículo | Fim da extração dos campos | **Não é guardado** | Descartado na hora; só ficam o texto mascarado ou os campos extraídos | Art. 6º III (necessidade) | Upload (`priv-3`) | Equipe de TI |
| OT-02 Ranking | Score e motivos | — | Não armazenados | — | — | Calculados a cada consulta | — |
| OT-03 Banco de talentos | Dados da OT-01 com consentimento | Data do consentimento | **12 meses** (P-13), renováveis com novo consentimento | Anonimizar | Art. 7º I; art. 8º §5º | Job diário | Encarregado |
| OT-03 Banco de talentos | Revogação do consentimento | Pedido do titular | **Imediato** (até o fim do dia útil seguinte) | Anonimizar, salvo processo seletivo em andamento com outra base | Art. 8º §5º; art. 18 IX | Ação do RH (`priv-6`) | Analista de RH |
| OT-04 Contas | Usuário: nome, e-mail, hash da senha | Desativação da conta | **2 anos** (P-14), para manter a trilha de auditoria coerente | Anonimizar nome e e-mail e invalidar a senha; manter o id | Art. 16 IV; art. 6º X | Revisão semestral do gestor | Gestor |
| OT-05 Sessão | Token, nome e perfil no navegador | Login | **480 min**, ou até o logout | Expira | Art. 15 I | Automático (`exp` do JWT) | — |
| OT-06 Fornecedores | Contato e observação | Fim da relação comercial | **5 anos** (P-15) | Anonimizar o contato; manter a empresa | Art. 16 I: guarda de documentos fiscais e contratuais (CTN, arts. 173–174) | Revisão anual do dono de compras | Dono de compras |
| OT-07 Obras e pedidos | Endereço da obra, observações | Conclusão da obra | **5 anos** (P-16) | Generalizar o endereço (manter bairro e cidade); limpar observações | Art. 16 I: responsabilidade do construtor pela solidez e segurança da obra (Código Civil, art. 618) | Revisão anual | Engenheiro responsável |
| OT-08 Logs da aplicação | IP, data, rota (sem conteúdo pessoal) | Registro | **6 meses** | Eliminar | Art. 7º IX; referência: art. 15 do Marco Civil da Internet | Rotação automática (`ops-1`) | Equipe de TI |
| OT-08 Logs das plataformas | IP, user agent, URL | Registro | Política de cada provedor | Conforme o provedor | Contrato do provedor | A confirmar em `lgpd-8` | Gestor de TI |
| OT-09 Backups | Cópia do banco | Data do backup | Diários por **7 dias** + semanais por **4 semanas** (≈ 35 dias no máximo) | Rotação (eliminação do backup) | Art. 46 (segurança) | Script e rotação (`ops-2`) | Equipe de TI |
| OT-10 Alertas por e-mail | E-mail do destinatário | Envio | Política de e-mail da empresa | — | — | Fora do sistema | Diretoria |
| OT-11 Trilha de auditoria | Usuário, ação, entidade, id, campos alterados (sem valores pessoais), IP, data | Registro | **2 anos** | Eliminar | Art. 6º X; art. 7º IX | Job mensal (`aud-2`) | Gestor de TI |
| OT-12 Atendimento ao titular | Nome, contato, pedido, resposta | Encerramento do pedido | **5 anos** (P-15) | Eliminar | Art. 16 I: prova de cumprimento dos arts. 18–19 | Job mensal (`expurgar_solicitacoes`, `priv-8`), também na subida do app | Encarregado |
| OT-13 Decisão humana | Candidato, vaga, decisão, responsável, justificativa | Igual ao candidato (OT-01) | Igual à OT-01 | Anonimizar junto com o candidato (o responsável fica, porque é usuário) | Art. 20; art. 16 IV | Job diário | Analista de RH |
| OT-14 Central de Serviços | Solicitante e responsável (ids), texto livre do chamado | Encerramento do chamado | **24 meses** | Eliminar (o chamado `lgpd` segue o pedido: 5 anos, em cascata) | Art. 16; art. 6º X | Job mensal (`expurgar_chamados`, `svc-1`) | Gestor de TI |

## 4. Anonimização do candidato

A anonimização precisa impedir a reidentificação por meios razoáveis (art. 12; risco R-23). Com o volume previsto
(cerca de 300 candidatos por ano, P-02), a combinação de cargo, experiência e habilidades pode ser única. Por isso os
campos que ficam são **generalizados**, e as estatísticas só são mostradas em **grupos de 5 ou mais**.

| Campo | Obrigatório no banco? | Ação |
|---|---|---|
| `nome` | Sim | Sobrescrever por `"Candidato anonimizado"` |
| `email` | Sim | Sobrescrever por `"anonimizado-<id>@invalid"` (domínio reservado `.invalid`, RFC 2606): preenche o campo obrigatório sem identificar a pessoa. A saída da API aceita qualquer texto (`CandidatoSaida.email: str`), e o domínio `.invalid` garante que nenhum e-mail seja enviado |
| `curriculo_texto` | Não | Apagar (`NULL`) |
| `resumo` | Não | Apagar (`NULL`), porque o resumo cita nome e trajetória |
| `cargo` | Não | Manter só se estiver na lista controlada de cargos do NLP (`CARGOS_BASE`); senão, `NULL` |
| `habilidades` | Sim | Manter só os termos da lista controlada (`HABILIDADES_BASE`) |
| `experiencia_anos` | Sim | Generalizar em faixa: 0–2 → 1; 3–5 → 4; 6–10 → 8; acima de 10 → 12 |
| `coletado_em` | Sim (novo) | Truncar para o primeiro dia do mês |
| `retencao_ate`, `consentimento_banco_talentos_em` | — | Manter como prova de prazo e consentimento, **truncados para o primeiro dia do mês** (v1.2): o dia exato revelaria a data da coleta (coleta + 6/12 meses; consentimento = instante da coleta) e anularia a generalização de `coletado_em` (R-23) |
| `base_legal` | — | Manter, como prova de que o tratamento teve base |
| `anonimizado_em` | — | Preencher com a data da anonimização |
| Decisão humana (OT-13) | — | Manter a decisão e a vaga; tirar a justificativa em texto livre (**implementado**, `priv-7`: `anonimizar_candidato` apaga `justificativa` de `decisoes_candidato`) |
| Trilha de auditoria | — | Não muda: ela guarda o id e os nomes dos campos, nunca os valores (**implementado** no `aud-2`, com teste que procura os valores na trilha) |

**Regra de exibição**: indicadores e relatórios sobre candidatos anonimizados só mostram grupos com pelo menos
**5 registros**. Grupos menores entram como "outros".

## 5. Eliminação a pedido do titular

| Pedido (art. 18) | Atendimento | Exceção |
|---|---|---|
| Eliminação (VI) ou revogação do consentimento (IX) | Anonimizar em até 15 dias (meta interna: 1 dia útil). **Implementado** (`priv-6`): `DELETE /rh/candidatos/{id}` anonimiza (evento `eliminacao_titular`); `POST /rh/candidatos/{id}/revogar-consentimento` (evento `revogacao_titular`) | Processo seletivo em andamento com base no art. 7º V: a revogação só tira o consentimento e volta o prazo para coleta + 6 meses (anonimiza na hora se esse prazo já passou); a eliminação a pedido equivale a desistir da candidatura e anonimiza na hora |
| Correção (III) | Corrigir e registrar na trilha. **Implementado** (`priv-6`): `PUT /rh/candidatos/{id}` (nome, e-mail, cargo, experiência, habilidades; o resumo é refeito); 409 para anonimizado | — |
| Acesso e portabilidade (II, V) | Exportação em JSON. **Implementado** (`priv-6`): `GET /rh/candidatos/{id}/exportar` (anexo, sem cache; evento `exportou_dados`) | — |
| Revisão de decisão automatizada (art. 20) | Nova análise humana registrada. **Implementado** (`priv-7`): `POST /rh/vagas/{v}/candidatos/{c}/decisao` com `revisao_de_id` apontando para a decisão atual | — |

O atendimento segue `06-atendimento-titular.md` e é registrado como chamado do tipo `lgpd` (implementado no `svc-1`, 25/11/2026).

## 6. Backups

1. Dados anonimizados ou eliminados **continuam nos backups** até a rotação, por no máximo cerca de 35 dias. Isso é informado na política de privacidade (`04`).
2. Os backups têm o mesmo controle de acesso do banco e não são usados para consulta.
3. **Depois de qualquer restauração**, o job de retenção roda antes de liberar o sistema aos usuários. Assim, dados que já tinham sido descartados não voltam. Essa etapa entra no runbook de continuidade (`gov-10`).
4. Os backups nativos do Neon seguem a janela do plano contratado (a confirmar no painel). O backup próprio
   (`ops-2`) é criptografado, roda a rotação 7 + 4 e **reaplica o job de retenção** em toda restauração
   (`scripts/backup/restaurar.sh`; `docs/operacao/backup-restauracao.md`).

## 7. Procedimento e evidências

| Rotina | Frequência | Quem | Evidência |
|---|---|---|---|
| Job de retenção de candidatos | Diário, às 03:00 | Automático (`priv-5`) | Log com a quantidade anonimizada (sem nomes); indicador L-02 = 0 |
| Expurgo da trilha de auditoria | Mensal (dia 1, 04:00) e a cada subida do app | Automático (`aud-2`, `expurgar_auditoria`) | Log com a quantidade eliminada |
| Revisão de contas desativadas | Semestral | Gestor | Ata do comitê |
| Revisão de fornecedores, obras e atendimentos | Anual | Donos de processo e encarregado | Ata do comitê |
| Teste de restauração com reaplicação do job | Trimestral | Equipe de TI | Registro no chamado; T-10 (`11-infra-continuidade.md` §8) |

## 8. Especificação técnica para `priv-4` e `priv-5`

### 8.1 Campos novos em `candidatos` (`priv-4`, com migração Alembic) — **implementado em 24/11/2026**

> Migração `b7e4c2a91d05` (`backend/alembic/versions/20261124_b7e4c2a91d05_base_legal_retencao_candidatos.py`);
> regras em `backend/app/services/privacidade.py` (`somar_meses`, `calcular_retencao`, `registrar_tratamento`).
> Datas na **data de Brasília** (UTC−3), a mesma na API, no valor padrão do modelo e na migração.
> O consentimento é informado no cadastro (`consentimento_banco_talentos`, JSON ou formulário do upload).
> A troca para `base_legal = consentimento` no fim do processo fica com o `priv-5`.
> A prova do consentimento (quem registrou e qual termo) depende da trilha de auditoria (`aud-2`).

| Campo | Tipo | Regra |
|---|---|---|
| `coletado_em` | date, obrigatório | Data do cadastro ou upload |
| `base_legal` | enum `procedimento_preliminar` \| `consentimento`, obrigatório | Padrão `procedimento_preliminar` (art. 7º V) |
| `consentimento_banco_talentos_em` | datetime, opcional | Preenchido quando o candidato consente; se preenchido, `base_legal = consentimento` depois do fim do processo |
| `retencao_ate` | date, obrigatório | `coletado_em + 6 meses`, ou `consentimento + 12 meses` |
| `anonimizado_em` | datetime, opcional | Preenchido pelo job |

**Migração dos registros existentes**: hoje só há dados fictícios (parecer do RIPD). A migração preenche
`coletado_em` com a data da própria migração, `base_legal = procedimento_preliminar` e `retencao_ate` com 6 meses
depois. Isso fica registrado na nota da rodada.

### 8.2 Job de retenção (`priv-5`) — **implementado em 24/11/2026**

> Em `backend/app/services/privacidade.py`: `anonimizar_candidato(candidato, agora=None)` (sem `db`: não faz commit,
> quem chama decide a transação; exige `id`) e `aplicar_retencao(db, hoje)`. Job `aplicar_retencao_diario` às 03:00
> (America/Sao_Paulo) em `backend/app/jobs.py`, também executado na inicialização do app (no plano free do Render a
> instância dorme e o cron pode não disparar). O mesmo job troca a base para `consentimento` quando termina a janela
> do processo (coleta + 6 meses) de quem consentiu. Candidatos anonimizados não entram no ranking.
> Pendentes: ~~tirar a justificativa da decisão humana~~ (feito no `priv-7`) e a regra de grupos ≥ 5 (`svc-4`).

- Função `aplicar_retencao(db, hoje)` em `services/privacidade.py`: anonimiza todo candidato com `retencao_ate < hoje` e `anonimizado_em` nulo, seguindo a §4. É idempotente.
- Função `anonimizar_candidato(candidato, agora)`, reaproveitada pela exclusão a pedido do titular (`priv-6`).
- Agendamento no mesmo APScheduler de `jobs.py`, uma vez por dia.
- Testes obrigatórios:
  - candidato vencido é anonimizado e candidato no prazo não é;
  - rodar duas vezes não muda o resultado;
  - os campos da §4 recebem os valores esperados;
  - o e-mail anonimizado não colide com o de outro candidato;
  - a listagem e o ranking continuam funcionando com registros anonimizados.

## 9. Premissas

| ID | Premissa |
|---|---|
| P-12 | 6 meses bastam para concluir os processos seletivos da construtora |
| P-13 | 12 meses de banco de talentos atendem ao ritmo de obras |
| P-14 | 2 anos de conta desativada cobrem eventuais investigações sobre ações do usuário |
| P-15 | 5 anos para fornecedores e atendimentos (prova documental e fiscal) |
| P-16 | 5 anos após a conclusão da obra, alinhados à garantia do art. 618 do Código Civil |

## Referências

- BRASIL. *Lei nº 13.709/2018 (LGPD)*: arts. 6º, 7º, 8º §5º, 12, 15, 16, 18, 20, 46.
- BRASIL. *Lei nº 10.406/2002 (Código Civil)*: art. 618.
- BRASIL. *Lei nº 5.172/1966 (Código Tributário Nacional)*: arts. 173 e 174.
- BRASIL. *Lei nº 12.965/2014 (Marco Civil da Internet)*: art. 15.
- ABNT. *NBR ISO/IEC 27002:2022*: controle 8.10 (exclusão de informações).
- IETF. *RFC 2606 — Reserved Top Level DNS Names* (`.invalid`).

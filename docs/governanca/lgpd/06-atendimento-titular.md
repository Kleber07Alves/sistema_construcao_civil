# LGPD 06 — Procedimento de Atendimento ao Titular

**Sistema de Gestão para Construção Civil** · Programa de Privacidade
Disciplina: Gestão e Governança de TI (ITI-020) — FATEC Carapicuíba, ADS
Versão 1.0 · 25/11/2026 · LGPD arts. 18, 19 e 20 · Res. CD/ANPD nº 2/2022 · ISO/IEC 27701 7.3 · COBIT APO14, DSS02, MEA03
Achado: A-19 · Riscos: R-06 (titular sem canal), R-04 (decisão sem revisão humana) · Base: `04-politica-privacidade.md` §7

> **Cenário simulado.** O sistema hoje usa **só dados fictícios** (D-11). Nomes da construtora, do encarregado e o
> endereço `privacidade@construtora.test` são do cenário e precisam ser preenchidos e aprovados pelo controlador
> (§12). Prazos marcados como "meta interna" são decisão do programa (D-08), não exigência legal.

---

## 1. Objetivo e alcance

Este procedimento diz **quem faz o quê, em quanto tempo e com que evidência** quando uma pessoa pede para exercer
um direito sobre os seus dados. Ele vale para todos os titulares do inventário (`02-inventario-dados.md`):

- candidatos;
- funcionários que usam o sistema;
- contatos de fornecedores;
- qualquer outra pessoa.

Ele cobre os direitos do art. 18, a revisão de decisão automatizada (art. 20) e os pedidos de informação.

Fora do alcance: incidente de segurança com dados pessoais (`07-resposta-incidentes-dados.md`) e pedidos da ANPD ou do
Judiciário, que vão direto ao encarregado e à diretoria.

## 2. Papéis

| Papel | Quem (cenário) | Responsabilidade |
|---|---|---|
| **Encarregado** | Sócio-gestor (indicado voluntariamente, D-08) | Dono do processo. Decide casos duvidosos, recusas e pedidos de terceiros; assina a resposta; responde à ANPD |
| **Atendente** | Analista de RH (perfil `rh`) ou gestor (perfil `gestor`) | Faz a triagem, confirma a identidade, executa no sistema e redige a resposta |
| **Gestor de TI** | Equipe de TI contratada (operador) | Apoio técnico: dados fora das telas (funcionário, fornecedor), backups, correções no sistema |
| **Titular** | Quem fez o pedido | Informa o pedido e, se preciso, confirma a identidade |

RACI resumida (R executa · A aprova · C consultado · I informado):

| Etapa | Encarregado | Atendente | Gestor de TI |
|---|---|---|---|
| Triagem e identidade | A | R | — |
| Execução no sistema | I | R | C |
| Recusa ou caso duvidoso | A/R | C | C |
| Resposta ao titular | A | R | — |
| Indicador mensal (L-01) | A | I | R |

## 3. Canais de entrada

| Canal | Como entra no sistema |
|---|---|
| Página pública **`/privacidade`** (qualquer pessoa, sem login) | Automático. O pedido recebe **protocolo** (`LGPD-AAAA-NNNNNN`) e **data-limite**, e abre um chamado `lgpd` na Central de Serviços (`priv-8`, `svc-1`) |
| E-mail `privacidade@construtora.test` | O atendente registra o pedido pela própria página `/privacidade`, em nome do titular, no mesmo dia, e responde ao e-mail com o protocolo |
| Pessoalmente, telefone ou carta | Mesmo caminho do e-mail: o atendente registra pela página e informa o protocolo ao titular |

Regras:
- **Nenhum pedido fica fora do sistema.** O protocolo é a prova de recebimento e marca o início do prazo.
- O atendimento é **gratuito** (art. 18, § 5º).
- A página já cumpre a **confirmação simplificada e imediata** (art. 19, I): mostra o protocolo e a data-limite na hora.
  Ela não repete os dados enviados.

## 4. Prazos

| Marco | Prazo | Base |
|---|---|---|
| Registro do pedido recebido fora da página | No mesmo dia útil | Meta interna |
| Triagem (tipo, titular, identidade) | 2 dias úteis | Meta interna |
| **Resposta completa ao titular** | **15 dias corridos** a partir do protocolo, **para todos os tipos de pedido** | Art. 19, II (acesso); para os demais tipos a lei não fixa prazo, e o programa adota o mesmo (D-08) |
| Eliminação ou revogação depois de confirmada | 1 dia útil | Meta interna (`05-retencao-descarte.md` §5) |

No sistema:
- A data-limite fica em `prazo_resposta`, e o chamado `lgpd` tem SLA até o fim desse dia.
- O job horário de SLA (`svc-2`) avisa o gestor por e-mail quando o prazo vence com o pedido ainda aberto.
- O indicador **L-01** (pedidos respondidos no prazo; meta 100%) aparece no Painel de Governança (`svc-5`).

## 5. Fluxo geral

```mermaid
flowchart TD
    A[Pedido recebido<br/>/privacidade ou registrado pelo atendente] --> B[Protocolo e prazo<br/>chamado lgpd aberto]
    B --> C{Triagem<br/>2 dias úteis}
    C -->|identidade não confirmada| D[Pedir confirmação ao titular<br/>status: em_atendimento]
    D -->|confirmada| E
    D -->|sem retorno até o prazo| R[Recusar com motivo]
    C -->|confirmada| E[Executar conforme o tipo §7]
    C -->|não somos o controlador<br/>ou pedido fora da LGPD| R
    E --> F[Redigir resposta §10<br/>enviar ao e-mail confirmado]
    F --> G[Encerrar como atendida<br/>chamado resolvido]
    R --> H[Encerrar como recusada<br/>resposta obrigatória]
```

Passo a passo na tela **Central de Serviços → Pedidos do titular (LGPD)** (`/chamados`, perfis gestor e rh):

1. Abrir o pedido e mudar o status para **Em atendimento**. O chamado `lgpd` acompanha o status.
2. Fazer a triagem: conferir o tipo escolhido pelo titular com a mensagem (o titular pode ter escolhido errado) e
   localizar o titular no sistema.
3. Confirmar a identidade (§6).
4. Executar a ação do tipo (§7).
5. Registrar a resposta no campo **Resposta** e encerrar como **Atendida** ou **Recusada**. O sistema exige resposta
   para recusar e não reabre pedido encerrado; um pedido novo recebe outro protocolo.
6. Enviar a resposta ao titular pelo e-mail `privacidade@` (o sistema ainda não envia e-mail ao titular; Backlog).

## 6. Confirmação de identidade

O objetivo é não entregar nem alterar dados da pessoa errada, **sem pedir mais dados do que o necessário**
(art. 6º, III). A verificação é proporcional ao que o pedido expõe:

| Situação | O que basta |
|---|---|
| Pedido de informação geral (com quem compartilhamos, como funciona o ranking) | Nada: a resposta é a mesma para qualquer pessoa |
| E-mail do pedido **igual** ao cadastrado no sistema | Responder **para esse e-mail** pedindo uma confirmação simples (responder à mensagem). Quem controla a caixa de e-mail é o titular |
| E-mail **diferente** do cadastrado | Pedir um dado que só o titular saberia e que já está no sistema (por exemplo, a vaga para a qual se candidatou e o mês aproximado do envio). **Nunca** enviar dados para o e-mail não cadastrado |
| Pedido feito por **outra pessoa** (representante, advogado) | Pedir procuração ou documento de representação. Na dúvida, levar ao encarregado |
| Titular não encontrado no sistema | Responder que **não há dados** sobre a pessoa (também é uma resposta ao art. 19) |

Não pedir cópia de documento de identidade como regra. Se for indispensável num caso excepcional, o encarregado
decide, a cópia não entra no sistema e é descartada ao encerrar o pedido.

## 7. Procedimento por tipo de pedido

Os tipos são os do formulário (`TipoSolicitacao`). Todas as rotas abaixo são do perfil gestor ou rh e ficam
registradas na trilha de auditoria (`aud-2`, `aud-3`), que o gestor consulta em `/auditoria` (`aud-4`).

| Tipo | Titular | Como executar | Evidência na trilha |
|---|---|---|---|
| **Acesso** (art. 18, I e II) | Candidato | `GET /rh/candidatos/{id}/exportar`: devolve um JSON com tudo o que o sistema guarda (dados, resumo, base legal, prazos, decisões) | `exportou_dados` |
| | Funcionário | O Gestor de TI extrai o cadastro (nome, e-mail, perfil, situação) e os eventos da trilha do próprio usuário (`/auditoria`, filtro por id do usuário). Não há rota pronta (Backlog) | `consultou_auditoria` |
| | Contato de fornecedor | O Gestor de TI extrai o campo `contato` do fornecedor | — |
| **Portabilidade** (V) | Candidato | O mesmo JSON do acesso, em formato legível por máquina | `exportou_dados` |
| **Correção** (III) | Candidato | `PUT /rh/candidatos/{id}`. O resumo é refeito com os dados corretos | `alterar` (só nomes dos campos) |
| | Funcionário | O gestor corrige o cadastro por `PUT /core/usuarios/{id}` (não há tela de usuários; Backlog) | `alterar` |
| **Eliminação** (IV e VI) | Candidato | `DELETE /rh/candidatos/{id}` **anonimiza** (não apaga a linha) e retira o candidato do ranking. Equivale a desistir da candidatura | `eliminacao_titular` |
| | Funcionário | Desativar o usuário (`DELETE /core/usuarios/{id}`, só gestor). O cadastro fica guardado, desativado, porque a trilha de auditoria o referencia por 24 meses (art. 16, I). A eliminação definitiva depois disso é decidida pelo encarregado (Backlog) | `alterar` |
| **Revogação do consentimento** (IX) | Candidato do banco de talentos | `POST /rh/candidatos/{id}/revogar-consentimento`. Durante uma vaga aberta só tira o consentimento e o prazo volta a coleta + 6 meses; anonimiza na hora se esse prazo já passou (`05` §5). Responde 409 se não havia consentimento | `revogacao_titular` |
| **Revisão de decisão** (art. 20) | Candidato | Uma pessoa refaz a análise com `POST /rh/vagas/{v}/candidatos/{c}/decisao`, informando `revisao_de_id` (a decisão atual) e a justificativa. **Deve ser outra pessoa**, não quem decidiu antes (regra deste procedimento; o sistema registra o autor de cada decisão, mas não bloqueia). O histórico fica em `GET /rh/candidatos/{id}/decisoes` | `criar` em `decisoes_candidato` |
| **Informação** (VII e VIII) | Qualquer | Responder com a política: provedores da §6, bases legais e o que acontece se o titular não fornecer os dados | — |
| **Outro** | Qualquer | Triagem pelo encarregado. Pode virar um dos tipos acima ou uma reclamação | — |

Cuidados:
- **Exportação**: o JSON traz o currículo. Enviar só ao e-mail confirmado (§6) e não guardar cópia fora do sistema.
- **Eliminação × guarda obrigatória**: a resposta deve dizer o que **fica** e por quê (art. 16):
  - o próprio pedido fica guardado 5 anos depois de encerrado, como prova do atendimento (`05` OT-12);
  - os eventos da trilha ficam 24 meses, só com nomes de campos e sem valores;
  - a cópia de segurança do provedor pode guardar os dados antigos até o fim da janela de restauração do Neon.
- **Comunicar a quem recebeu os dados** (art. 18, § 6º): hoje só os suboperadores (Render, Vercel, Neon) tratam os
  dados, e a correção ou eliminação feita no sistema já vale para eles. Não há outro destinatário a avisar.

## 8. Quando recusar

A recusa é sempre **por escrito e com motivo** (art. 18, § 4º). O sistema não deixa encerrar como recusada sem
resposta. Hipóteses:

| Motivo | O que dizer |
|---|---|
| A construtora não é a controladora dos dados | Indicar, se souber, quem é o agente de tratamento (art. 18, § 4º, I) |
| Identidade não confirmada até o prazo | Explicar o que faltou e que um novo pedido pode ser feito |
| Guarda obrigatória impede a eliminação | Dizer quais dados ficam, por quanto tempo e com que base (art. 16) |
| Pedido que não é sobre dados pessoais | Indicar o canal certo (por exemplo, a Central de Serviços para funcionários) |

Toda recusa passa pelo encarregado antes do envio.

## 9. Situação no sistema

| Pedido (`solicitacoes_titular`) | Chamado `lgpd` | Significado |
|---|---|---|
| `aberta` | `aberto` | Recebido, ainda sem triagem |
| `em_atendimento` | `em_atendimento` | Em triagem, aguardando o titular ou em execução |
| `atendida` | `resolvido` | Resposta enviada; direito atendido |
| `recusada` | `resolvido` | Resposta enviada com o motivo da recusa |

O pedido é a fonte da verdade. O chamado só acompanha e **não copia a resposta**, que pode ter dado pessoal.

## 10. Modelos de resposta

Sempre citar o protocolo e enviar só ao e-mail confirmado. Os textos abaixo são a base; o atendente adapta.

**Atendido (acesso ou portabilidade)**
> Olá, [nome]. Sobre o pedido [protocolo]: segue em anexo o arquivo com todos os dados que guardamos sobre você,
> em formato JSON, que pode ser aberto num editor de texto ou levado a outro serviço. Se algum dado estiver errado,
> você pode pedir a correção pela página /privacidade.

**Atendido (eliminação ou revogação)**
> Olá, [nome]. Sobre o pedido [protocolo]: seus dados de candidatura foram anonimizados em [data] e não são mais
> usados em nenhuma vaga. Por obrigação de registro, guardamos o próprio pedido por 5 anos e o registro técnico da
> operação (sem os seus dados) por 24 meses.

**Atendido (revisão de decisão)**
> Olá, [nome]. Sobre o pedido [protocolo]: uma pessoa da equipe, diferente da que fez a primeira análise, revisou a
> sua candidatura para a vaga [vaga]. Resultado: [decisão]. Motivo: [justificativa resumida].

**Confirmação de identidade**
> Olá. Recebemos o pedido [protocolo]. Para proteger os seus dados, responda a esta mensagem confirmando que foi
> você quem fez o pedido. [Se o e-mail for diferente: informe também a vaga para a qual se candidatou e o mês
> aproximado do envio do currículo.]

**Recusado**
> Olá, [nome]. Sobre o pedido [protocolo]: não foi possível atender porque [motivo]. [O que o titular pode fazer.]
> Você também pode apresentar reclamação à Autoridade Nacional de Proteção de Dados (ANPD).

## 11. Registros e indicadores

| Evidência | Onde | Por quanto tempo |
|---|---|---|
| Pedido, protocolo, prazo, resposta e data de encerramento | `solicitacoes_titular` | 5 anos depois de encerrado |
| Chamado `lgpd` com SLA | `chamados` | 24 meses |
| Quem executou e quando (`exportou_dados`, `eliminacao_titular`, `revogacao_titular`, `alterar`, `listou_solicitacoes`) | `audit_log`, consulta em `/auditoria` | 24 meses |
| Prazo cumprido | Indicador **L-01** no Painel de Governança | Mensal, pauta do comitê |

Revisão mensal (comitê, `03-modelo-governanca.md` §5.1):
- L-01;
- pedidos vencidos;
- recusas do mês.

Um L-01 abaixo de 100% em dois meses seguidos vira item do Backlog (`02-bsc.md` §8).

## 12. Limitações conhecidas e aprovação

- **Dados fictícios** até a mudança para o Brasil (D-11). O procedimento vale como desenho; o primeiro atendimento
  real deve ser acompanhado pelo encarregado.
- O sistema **não envia e-mail ao titular**: a confirmação com protocolo e a resposta saem pelo e-mail `privacidade@`
  (Backlog).
- **Acesso** de funcionário e de contato de fornecedor depende de extração manual pela TI (Backlog: rota de
  exportação).
- O limite de envios da página `/privacidade` usa o IP, que atrás do proxy do Render é o do proxy (Backlog do `aud-2`).

| Aprovação | Nome | Data |
|---|---|---|
| Encarregado | [nome do sócio-gestor] | [pendente] |
| Controlador | [razão social] | [pendente] |

## Anexo — Rastreabilidade

| Exigência | Onde está atendida |
|---|---|
| Canal do titular (art. 18; Res. CD/ANPD nº 2/2022, art. 11) | `/privacidade` (`priv-8`), §3 |
| Confirmação simplificada imediata (art. 19, I) | Protocolo e data-limite na página, §3 |
| Resposta completa em 15 dias (art. 19, II) | §4; `prazo_resposta`; job de SLA (`svc-2`); L-01 |
| Direitos do art. 18 | §7; rotas de `priv-6` |
| Revisão de decisão automatizada (art. 20) | §7; decisão humana encadeada (`priv-7`) |
| Recusa motivada (art. 18, § 4º) | §8; resposta obrigatória no sistema |
| Gratuidade (art. 18, § 5º) | §3 |
| Evidência do atendimento (art. 6º, X; COBIT MEA03) | §11; trilha (`aud-1`..`aud-4`) |

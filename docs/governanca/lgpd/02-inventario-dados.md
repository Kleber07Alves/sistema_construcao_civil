# LGPD 02 — Inventário de Dados Pessoais (Registro das Operações de Tratamento)

**Sistema de Gestão para Construção Civil** · Programa de Privacidade
Disciplina: Gestão e Governança de TI (ITI-020) — FATEC Carapicuíba, ADS
Versão 1.10 · 25/11/2026 (OT-12 com procedimento, `lgpd-6`; Central de Serviços, OT-14, `svc-1`; canal do titular, `priv-8`; OT-05 corrigido: `sub` = id; política de privacidade, `lgpd-4`; decisão humana, `priv-7`; direitos do titular, `priv-6`; campos de base legal e retenção, `priv-4`; anonimização, `priv-5`; trilha de auditoria, `aud-2`; registro de leitura, `aud-3`) · Base: commit `220888e` · Achados relacionados: A-02, A-14, A-15, A-18, A-20

> **Cenário simulado.** Volumes e prazos de negócio são **premissas**. As bases legais foram propostas pelo operador e
> **aprovadas pelo controlador em 24/11/2026** (decisão D-07 do projeto). Papéis e enquadramento: `01-papeis-e-escopo.md`.

---

## 1. Objetivo e método

Este documento cumpre o **registro das operações de tratamento** (LGPD, art. 37), em formato compatível com o registro
simplificado previsto para agentes de pequeno porte (Res. CD/ANPD nº 2/2022, art. 9º). Ele é a fonte de verdade para:
- os campos de base legal e retenção do passo `priv-4`;
- o RIPD do módulo de RH (`03`);
- a política de retenção (`05`) e a política de privacidade (`04`).

**Método.** Leitura de todos os modelos de dados (`backend/app/models/`), da emissão do token (`backend/app/auth.py`),
do armazenamento no navegador (`frontend/contexts/AuthContext.tsx`, `frontend/lib/api.ts`), dos logs
(`logger.*` em `backend/app/`), dos e-mails de alerta (`backend/app/services/notifications.py`) e da configuração de
hospedagem (`render.yaml`). Cada campo tem a referência `arquivo:linha` no commit auditado.

**Legenda de bases legais (art. 7º)**: I consentimento · II obrigação legal ou regulatória · V execução de contrato ou
procedimentos preliminares a pedido do titular · IX legítimo interesse do controlador ou de terceiro.

## 2. Visão geral

| ID | Operação de tratamento | Titular | Base legal (aprovada) | Situação |
|---|---|---|---|---|
| OT-01 | Recebimento e triagem de candidatos | Candidato | V | em uso |
| OT-02 | Ranking automatizado de candidatos por vaga | Candidato | V (+ garantias do art. 20) | em uso |
| OT-03 | Banco de talentos (após encerrar a vaga) | Candidato | I | **em uso**: consentimento e prazo registrados (`priv-4`); troca de base e anonimização automáticas (`priv-5`) |
| OT-04 | Gestão de contas e autenticação | Usuário | V | em uso |
| OT-05 | Sessão no navegador | Usuário | V | em uso |
| OT-06 | Cadastro de fornecedores (contato) | Contato de fornecedor | IX | em uso |
| OT-07 | Registros operacionais com texto livre e endereço de obra | Terceiros eventuais | V / IX | em uso |
| OT-08 | Logs de aplicação e de hospedagem | Usuário, candidato (indiretamente) | IX | em uso |
| OT-09 | Backups do banco | Todos | mesma base da origem | em uso (Neon) |
| OT-10 | Alertas logísticos por e-mail | Usuário destinatário | V | em uso (simulado; SMTP opcional) |
| OT-11 | Trilha de auditoria | Usuário; candidato (como objeto do acesso) | IX + art. 6º X | **em uso**: escrita e login (`aud-2`); leitura de currículo, listagem e ranking (`aud-3`). Limitação: listagem e ranking registram o acesso genérico (sem os ids de cada candidato exibido); só o detalhe registra o candidato lido |
| OT-12 | Atendimento a solicitações de titulares | Candidato, usuário, contato | II | **em uso**: pedido pela página `/privacidade` (tabela `solicitacoes_titular`, protocolo e prazo; `priv-8`); atendimento pela API (`priv-6`); chamado `lgpd` com SLA (`svc-1`, `svc-2`); procedimento de atendimento em `06-atendimento-titular.md` (`lgpd-6`) |
| OT-13 | Registro da decisão humana sobre candidato | Candidato; usuário que decide | V + art. 20 | **em uso** (`priv-7`): tabela `decisoes_candidato` (decisão, score do momento, justificativa, responsável, data, revisão) |
| OT-14 | Central de Serviços (chamados de incidente, requisição e dúvida) | Usuário (solicitante e responsável) | V (contrato de trabalho) + IX (registro e prestação de contas) | **em uso** (`svc-1`): tabela `chamados`; chamado `lgpd` sem dado do titular |

**Volume estimado (premissa P-02)**: até cerca de 300 candidatos por ano, 10 usuários, 30 fornecedores. Pequena escala, uma cidade.

## 3. Operações em uso

### OT-01 — Recebimento e triagem de candidatos

| Item | Registro |
|---|---|
| Titular | Candidato a vaga (pessoa externa, **não usuária** do sistema) |
| Dados | `nome` (`models/rh.py:34`), `email` (`:35`), `cargo` (`:36`), `experiencia_anos` (`:37`), `habilidades` (`:38`), `curriculo_texto` — texto integral do PDF (`:39`), `resumo` gerado (`:40`) |
| Dados sensíveis | **Não pretendidos**, mas podem vir no currículo (saúde, religião, filiação sindical, origem racial) e hoje são guardados sem filtro (**A-15**). Não há base do art. 11 para eles: devem ser mascarados (`priv-3`) |
| Outros identificadores possíveis no texto | CPF, RG, data de nascimento, estado civil, endereço, telefone, foto (a imagem não é extraída) |
| Finalidade | Avaliar a aderência do candidato às vagas abertas e contatá-lo durante o processo seletivo |
| Base legal | **Art. 7º, V**: procedimentos preliminares a um contrato de trabalho, a pedido do titular (que envia o currículo) |
| Origem | O próprio titular entrega o currículo, e o RH cadastra manualmente (`POST /rh/candidatos`) ou por upload de PDF (`POST /rh/candidatos/upload`, `routers/rh.py:148-186`) |
| Quem acessa hoje | Gestor e RH (desde `priv-1`; antes, todo usuário autenticado — **A-02**). Desde `priv-2`, a listagem não traz o currículo; ele só sai no detalhe `GET /rh/candidatos/{id}` |
| Quem deve acessar | Gestor e RH (`priv-1`); currículo completo só na tela de detalhe (`priv-2`) |
| Compartilhamento | Nenhum terceiro além dos suboperadores de hospedagem |
| Transferência internacional | Sim: API no Render (EUA) e banco no Neon (região a confirmar). Ver `08` |
| Retenção proposta | Durante o processo seletivo e até **6 meses após o encerramento da vaga**; depois, anonimização. O texto bruto do currículo é descartado logo após a extração dos campos estruturados (`05`, `priv-3`, `priv-5`) |
| Medidas atuais | Autenticação JWT; HTTPS na hospedagem; limite de 5 MB no upload |
| Lacunas | A-02, A-14, A-15, A-18; sem data de coleta nem prazo no registro |

### OT-02 — Ranking automatizado de candidatos por vaga

| Item | Registro |
|---|---|
| Titular | Candidato |
| Dados | `habilidades` e `experiencia_anos` do candidato, comparados aos requisitos da vaga. Resultado: `score` e `motivos`, **calculados a cada consulta e não armazenados** (`services/rh_nlp.py:359-384`, `routers/rh.py:217-244`) |
| Natureza | **Perfilamento e apoio à decisão** sobre acesso a emprego. Tratamento de **alto risco** até o passo `priv-7` (decisão D-08; `01`, §4.2) |
| Finalidade | Priorizar a análise humana dos candidatos mais aderentes |
| Base legal | **Art. 7º, V**, a mesma da OT-01, com as garantias do **art. 20**: explicação dos critérios (`motivos`) e revisão humana |
| Quem acessa hoje | Gestor e RH (desde `priv-1`); a resposta traz só id, nome, cargo, experiência, score e motivos (desde `priv-2`; antes, o currículo inteiro — **A-14**) |
| Quem deve acessar | Gestor e RH, com resposta resumida (id, nome, cargo, experiência, score, motivos) |
| Retenção proposta | Não se aplica ao score, que não é armazenado; a decisão humana registrada segue a OT-13 |
| Lacunas | A-16 (sem revisão humana registrada); a interface destaca em vermelho scores abaixo de 40, o que pode induzir ao descarte automático |

### OT-04 — Gestão de contas e autenticação

| Item | Registro |
|---|---|
| Titular | Usuário (funcionário: gestor, operador, RH) |
| Dados | `nome` (`models/core.py:38`), `email` (`:39`, único), `senha_hash` PBKDF2-SHA256 (`:40`), `perfil` (`:41`), `ativo` (`:42`) |
| Finalidade | Identificar quem usa o sistema e limitar cada pessoa às funções do seu cargo |
| Base legal | **Art. 7º, V**: execução do contrato de trabalho (a ferramenta faz parte da função) |
| Origem | O gestor cadastra (`POST /core/usuarios`, só gestor) |
| Quem acessa | Gestor (CRUD de usuários); cada usuário vê o próprio nome |
| Retenção proposta | Enquanto durar o vínculo. Depois de desativada, a conta é mantida por **2 anos** para manter a trilha de auditoria coerente e então anonimizada (`05`) |
| Medidas atuais | Senha com hash e comparação em tempo constante (`auth.py:20-42`); desativação lógica (`ativo=False`) |
| Lacunas | Senha mínima de 6 caracteres e sem limite de tentativas (A-06); usuários de demonstração em produção (A-01) |

### OT-05 — Sessão no navegador

| Item | Registro |
|---|---|
| Titular | Usuário |
| Dados | Token JWT cujo campo `sub` é o **id** do usuário (`backend/app/auth.py`), no cookie **`sessao`** `HttpOnly` gravado pela API; cookie **`sessao_ativa`** = `1` (não secreto) no domínio do frontend; `nome` e `perfil` só em memória, lidos de `GET /auth/sessao` (A-20) |
| Finalidade | Manter o usuário autenticado entre páginas |
| Base legal | **Art. 7º, V** (necessário à execução da OT-04) |
| Armazenamento | Navegador do usuário: `sessao` no domínio da API (em produção `Secure; SameSite=None; Partitioned`); `sessao_ativa` lido pelo `frontend/proxy.ts` só para o redirecionamento. Nada em `localStorage` |
| Retenção | Até o logout (os dois cookies são apagados) ou a expiração do token (padrão de 480 minutos, `config.py`) |
| Cookies e consentimento | Os dois cookies são **estritamente necessários** e dispensam banner de consentimento; descritos na política (`04` §9) |
| Lacunas | A-20 **resolvido no código** (rodada 57): o token não é acessível por JavaScript. Resta: o logout não revoga no servidor um token copiado antes (Backlog) |

### OT-06 — Cadastro de fornecedores (contato)

| Item | Registro |
|---|---|
| Titular | Representante do fornecedor (quando o contato é de pessoa física) |
| Dados | `contato` (`models/logistico.py:30`, texto livre: nome, telefone e/ou e-mail); `observacao` (`:35`, texto livre) |
| Finalidade | Contatar o fornecedor sobre pedidos e atrasos |
| Base legal | **Art. 7º, IX**: legítimo interesse do controlador em manter a relação comercial (o titular representa a empresa contratada). Exige teste de balanceamento simples (seção 5) |
| Quem acessa | Todos os perfis leem; gestor e operador editam |
| Retenção proposta | Enquanto o fornecedor estiver ativo, mais **5 anos** (premissa: guarda de documentos fiscais e comerciais), depois anonimização do contato |
| Lacunas | Campo livre sem orientação: pode acumular dados além do necessário (ver OT-07) |

### OT-07 — Registros operacionais com texto livre e endereço de obra

| Item | Registro |
|---|---|
| Titular | Terceiros eventuais (cliente da obra, motorista, funcionário citado) |
| Dados | `Obra.endereco` (`models/core.py:50`): pode ser a residência de um cliente pessoa física, o que o torna dado pessoal indireto. `Pedido.observacao` (`models/logistico.py:71`) e `Fornecedor.observacao` (`:35`): texto livre |
| Finalidade | Localizar a obra e registrar informações operacionais do pedido |
| Base legal | **Art. 7º, V** para o endereço (execução do contrato de obra com o cliente); **art. 7º, IX** para observações operacionais |
| Retenção proposta | Igual à da obra ou do pedido (premissa: 5 anos após a conclusão da obra) |
| Medida recomendada | Orientar na interface ("não registre dados pessoais neste campo") e incluir o tema no treinamento dos usuários. Não é necessária mudança no modelo |

### OT-08 — Logs de aplicação e de hospedagem

| Item | Registro |
|---|---|
| Titular | Usuário (IP, horário, rota acessada); candidato só indiretamente |
| Dados | Logs da aplicação: hoje **não contêm dados pessoais**. As mensagens de `logger.*` registram apenas eventos técnicos (seed, NLP, SMTP), e o log de acesso do uvicorn está em `WARNING` (`main.py:35`). Logs de plataforma (Render, Vercel) registram IP, user agent e URL de cada requisição |
| Finalidade | Segurança, diagnóstico de falhas e detecção de abuso |
| Base legal | **Art. 7º, IX**: legítimo interesse em segurança da informação (art. 6º VII e VIII). Exige teste de balanceamento (seção 5) |
| Retenção | Logs de plataforma: conforme a política de cada fornecedor (a verificar em `08`). Logs da aplicação: proposta de **6 meses** quando os logs de requisição forem ativados (`ops-1`) |
| Regra para o futuro | Nunca registrar conteúdo de currículo, senha, token ou e-mail de candidato (item P5 do checklist de privacidade) |

### OT-09 — Backups do banco

| Item | Registro |
|---|---|
| Titular | Todos os titulares do banco |
| Dados | Cópia integral do PostgreSQL |
| Finalidade | Continuidade e recuperação de desastres |
| Base legal | **A mesma da operação de origem** (o backup é meio de cumprir o dever de segurança, art. 46) |
| Onde | Neon (recuperação nativa do plano gratuito) e backup próprio **criptografado** (AES-256) em armazenamento controlado pela TI (`scripts/backup/`, `ops-2`); cópia em nuvem de terceiros depende de decisão (`gov-10`, transferência internacional) |
| Retenção | Janela do provedor (a confirmar) e rotação própria de 7 diários + 4 semanais (`ops-2`, `05` OT-09). Dados anonimizados na base de produção **continuam nos backups** até a rotação, o que deve ser declarado em `05` |

### OT-10 — Alertas logísticos por e-mail

| Item | Registro |
|---|---|
| Titular | Usuário destinatário (endereço fixo `smtp_destinatario_padrao`) |
| Dados | O corpo do e-mail contém obra, fornecedor (pessoa jurídica), insumo, previsão e probabilidade (`services/notifications.py:14-40`), e **nenhum dado de candidato ou de contato pessoal** |
| Finalidade | Avisar o responsável sobre pedidos em risco |
| Base legal | **Art. 7º, V** (execução das funções do contrato de trabalho) |
| Compartilhamento | Provedor SMTP, quando configurado (suboperador condicional) |
| Retenção | Na caixa do destinatário, conforme a política de e-mail da empresa |

## 4. Operações planejadas

O inventário deve ser atualizado quando cada passo for implementado.

| ID | Passo | Dados previstos | Base legal | Retenção proposta |
|---|---|---|---|---|
| OT-03 Banco de talentos | ~~`priv-4`~~, ~~`priv-5`~~ (implementados em 24/11/2026) | Campos de OT-01, mais `base_legal`, `consentimento_banco_talentos_em`, `coletado_em`, `retencao_ate`, `anonimizado_em` | **I**: consentimento específico, revogável a qualquer momento (art. 8º, § 5º) | 12 meses, renováveis com novo consentimento |
| OT-11 Trilha de auditoria | ~~`aud-2`~~, ~~`aud-3`~~ (tabela `audit_log`, 24/11/2026) | Usuário, ação, entidade, id do registro, campos alterados (**sem o conteúdo do currículo**), IP, data e hora | **IX**, com a prestação de contas do art. 6º X | 2 anos |
| OT-12 Atendimento ao titular | `priv-6`, `priv-8`, `svc-1` | Nome, e-mail de contato, tipo do pedido, mensagem, resposta, prazos | **II**: cumprimento dos arts. 18 e 19 da LGPD | 5 anos após o encerramento (premissa: prova de atendimento) |
| OT-13 Decisão humana | ~~`priv-7`~~ (24/11/2026) | Candidato, vaga, decisão (aprovado ou reprovado), responsável, data, justificativa | **V**, com as garantias do art. 20 | Igual à OT-01 |

## 5. Legítimo interesse — teste de balanceamento

O art. 10 da LGPD exige avaliar o legítimo interesse antes de usá-lo. Avaliação resumida, a detalhar no RIPD (`03`) se o controlador pedir:

| Operação | Interesse legítimo | Necessidade (menor dado possível) | Expectativa do titular e salvaguardas | Resultado |
|---|---|---|---|---|
| OT-06 Contato de fornecedor | Comunicar-se sobre pedidos e atrasos | Só nome e um meio de contato | O representante espera ser contatado sobre os pedidos; transparência pela política (`04`) | **Favorável** |
| OT-07 Observações | Registrar informações operacionais | Orientar a não incluir dados pessoais | Uso restrito a usuários internos | **Favorável, com orientação** |
| OT-08 Logs | Segurança e diagnóstico | IP, data e rota, sem conteúdo | Prática esperada em sistemas web; retenção curta | **Favorável** |
| OT-11 Auditoria | Rastrear acessos e alterações; prestação de contas | Sem conteúdo de currículo | Protege o próprio titular; acesso só do gestor | **Favorável** |

## 6. Verificação de cobertura

Todo campo que pode conter dado pessoal no banco e no navegador tem operação e base legal:

| Tabela ou local | Campos com dado pessoal | Operação |
|---|---|---|
| `candidatos` | nome, email, cargo, experiencia_anos, habilidades, curriculo_texto, resumo; controle (não são dados pessoais novos): coletado_em, base_legal, consentimento_banco_talentos_em, retencao_ate, anonimizado_em | OT-01, OT-02, OT-03 |
| `usuarios` | nome, email, senha_hash, perfil, ativo | OT-04 |
| `audit_log` | usuario_id, ip, ocorrido_em (dados do funcionário); registro_id (objeto, pode ser candidato); campos = só nomes. **Limitação**: em produção o IP é o do proxy do Render até o uvicorn confiar no cabeçalho do proxy (Backlog) | OT-11 |
| `solicitacoes_titular` | nome, email, relacao, tipo, mensagem, resposta (solicitante); IP do envio fica na `audit_log` | OT-12 |
| `chamados` | solicitante_id, responsavel_id; titulo, descricao e solucao em texto livre (orientação: sem dados pessoais) | OT-14 |
| colunas `criado_por_id`, `atualizado_por_id` (todas as tabelas de negócio, `aud-1`) | id do funcionário autor | OT-11 |
| `fornecedores` | contato, observacao | OT-06, OT-07 |
| `obras` | endereco | OT-07 |
| `pedidos` | observacao | OT-07 |
| `vagas`, `historico_entregas` | nenhum (dados de negócio) | — |
| Navegador | cookie `sessao` HttpOnly (token, sub = id); cookie `sessao_ativa` = 1 | OT-05 |
| Logs e backups | IP, user agent; cópia do banco | OT-08, OT-09 |
| E-mail de alerta | endereço do destinatário | OT-10 |

## 7. Achados e pendências deste inventário

| ID | Item | Encaminhamento |
|---|---|---|
| A-20 (novo) | Token JWT (com o e-mail do usuário no `sub`), nome e perfil ficam no `localStorage` e num cookie sem `HttpOnly`, acessíveis por JavaScript | Severidade média. Avaliar cookie `HttpOnly` + `Secure` e trocar o `sub` pelo id do usuário; passo a definir (Backlog) |
| Pend-03 | Confirmar a retenção de logs do Render e da Vercel e a janela de backup do Neon — ação do controlador listada em `08` §8 | `08`, `ops-2` |
| Pend-04 | Orientação de "não registrar dados pessoais" nos campos de observação | Backlog do frontend |
| ~~Pend-05~~ | Bases legais propostas — **aprovadas** pelo controlador em 24/11/2026 (D-07) | — |

## Referências

- BRASIL. *Lei nº 13.709/2018 (LGPD)*: arts. 5º, 6º, 7º, 8º, 10, 11, 18–20, 37, 46.
- ANPD. *Resolução CD/ANPD nº 2/2022*, art. 9º (registro simplificado).
- ANPD. *Guia orientativo — Hipóteses legais de tratamento de dados pessoais: legítimo interesse* (2024).
- ISACA. *COBIT 2019*: APO14 (gerenciar dados), MEA03 (conformidade com requisitos externos).

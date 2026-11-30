# Política de Segurança da Informação

**Sistema de Gestão para Construção Civil**
Disciplina: Gestão e Governança de TI (ITI-020) — FATEC Carapicuíba, ADS
Versão 1.16 · 25/11/2026 (8.32 com o processo de mudanças, `gov-11`; 5.29/5.30 parcial com `gov-10`; 8.8: Node 24, containers sem root e `/docs` fechado, `ops-5`; 8.32: template de PR e CHANGELOG, `ops-4`; 8.8: A-26 corrigido; 8.32 parcial com `ops-3`; 8.13 parcial com `ops-2`; 8.15: logs sem dado pessoal, A-25; 8.16 parcial com `ops-1`; 5.24–5.28 parcial com `lgpd-7`; 5.19/5.23 avaliados, `lgpd-8`; 8.10 implementado com `priv-5` e `priv-6`; 8.15 implementado com `aud-1`..`aud-4`) · Objetivos COBIT: APO13, DSS05 · Referência: ABNT NBR ISO/IEC 27002:2022
Formato: política simplificada de agente de tratamento de pequeno porte (Res. CD/ANPD nº 2/2022, art. 13)

> **Cenário simulado.** A política vale para a construtora (controladora) e para a equipe de TI terceirizada
> (operadora). A coluna "Situação" foi conferida no código no estado atual do projeto (branch `feature/ggti-gov-1`).

---

## 1. Objetivo

Proteger a **confidencialidade**, a **integridade** e a **disponibilidade** das informações da construtora e garantir
a **privacidade** dos titulares (candidatos, usuários e contatos de fornecedores). Isso atende ao dever de segurança
da LGPD (art. 46) e à boa prática de governança (art. 50).

## 2. Escopo e público

- **Escopo**: o Sistema de Gestão (API, frontend, banco), a hospedagem em nuvem (Render, Vercel, Neon), o repositório
  de código, os backups e os logs. O inventário de dados pessoais está em `lgpd/02-inventario-dados.md`.
- **Público**: diretoria, usuários do sistema (gestor, operador, RH), encarregado e equipe de TI.
- **Fora do escopo**: estações de trabalho e celulares pessoais. Os usuários seguem só as regras de uso da §7.

## 3. Princípios

1. **Menor privilégio e necessidade**: cada perfil acessa apenas o que sua função exige (LGPD, art. 6º III).
2. **Segurança desde a concepção**: toda mudança de código passa por testes e por revisão independente com checklist de privacidade.
3. **Defesa em profundidade**: controles no backend, no frontend e na infraestrutura; nenhum controle depende de um único ponto.
4. **Rastreabilidade**: ações relevantes deixam registro (trilha de auditoria, passo `aud-2`).
5. **Proporcionalidade**: os controles seguem o porte da empresa e o risco do tratamento (o RH é tratado como alto risco: decisão D-08, mantida pela D-10 em 25/11/2026 até a tela de registro da decisão e a política de privacidade, `lgpd-4`).

## 4. Papéis

Matriz completa: `03-modelo-governanca.md`, §7 (linhas APO13 e DSS05).

| Papel | Responsabilidade em segurança |
|---|---|
| Diretoria | Aprova esta política e as exceções; responde como controladora |
| Gestor de TI | Mantém a política, os controles técnicos e o registro de exceções |
| Equipe de TI | Implementa os controles; revisa mudanças; responde tecnicamente a incidentes |
| Encarregado | Orienta sobre dados pessoais; conduz incidentes com dados (comunicação à ANPD) |
| Donos de processo | Aprovam os acessos do seu setor e revisam esses acessos todo trimestre |
| Usuários | Seguem as regras de uso (§7) e reportam incidentes |

## 5. Classificação da informação

| Nível | Exemplos no sistema | Quem acessa | Regras |
|---|---|---|---|
| **Pública** | Política de privacidade, nome da empresa | Qualquer pessoa | — |
| **Interna** | Obras, pedidos, fornecedores, alertas, vagas | Usuários autenticados, conforme o perfil | Não divulgar fora da empresa |
| **Confidencial** | Indicadores de governança, trilha de auditoria, configuração e segredos da infraestrutura | Gestor e equipe de TI | Segredos só em variáveis de ambiente, nunca no repositório |
| **Pessoal** | Nome e e-mail de usuários, contato de fornecedor | Conforme a operação de tratamento (`lgpd/02`) | Base legal registrada; minimização |
| **Pessoal sensível ou de alto risco** | Currículo de candidato, ranking, decisão sobre candidato | Gestor e RH (`priv-1`) | Detalhe só por id; acesso registrado (`aud-3`); dados sensíveis mascarados (`priv-3`); retenção definida (`lgpd-5`) |

## 6. Diretrizes e controles

Situação: **I** implementado · **P** parcial · **N** planejado (passo indicado).

### 6.1 Organização e ativos

| Controle ISO 27002:2022 | Diretriz | Situação e evidência | Lacuna e passo |
|---|---|---|---|
| 5.1 Políticas de segurança | Esta política, aprovada pela diretoria e revisada todo ano | **I** — este documento | Aprovação formal no comitê |
| 5.2 Papéis e responsabilidades | Papéis da §4 e RACI | **I** — `03-modelo-governanca.md` | Definir o gestor de TI (Pend-06) |
| 5.9 Inventário de ativos | Ativos de informação e de TI inventariados | **P** — dados pessoais em `lgpd/02`; infraestrutura no PETI §8.2 | Inventário único de ativos em `gov-10` |
| 5.12 Classificação | Níveis da §5 | **I** — este documento | — |
| 5.19 / 5.23 Fornecedores e nuvem | Provedores avaliados quanto a contrato, país e mecanismo de transferência | **P** — avaliação feita (`lgpd/08`): Render (EUA) e Neon com DPA de cláusulas europeias, Vercel sem DPA no plano gratuito; nenhum mecanismo válido pela LGPD; decisão do controlador pendente (dados no Brasil ou cláusulas da ANPD) | `lgpd/08` §7 |
| 5.31 / 5.34 Requisitos legais e privacidade | LGPD como requisito; programa de privacidade | **P** — papéis, inventário, bases legais aprovadas; RIPD e retenção pendentes | `lgpd-3`..`lgpd-9` |

### 6.2 Controle de acesso e autenticação

| Controle | Diretriz | Situação e evidência | Lacuna e passo |
|---|---|---|---|
| 5.15 / 8.3 Controle de acesso e restrição | RBAC por perfil, menor privilégio | **I** — `exigir_perfis` em todas as rotas; candidatos só para gestor e RH (`priv-1`); 137 testes de permissão (`test_rbac.py`) | Perfil `ti` separado (Pend-07) |
| 5.16 / 5.18 Identidade e direitos de acesso | Uma conta por pessoa; desativar no desligamento; revisão trimestral | **P** — desativação lógica (`ativo=False`) bloqueia token válido (`test_token.py`); revisão trimestral ainda não praticada | Rito no comitê (`03`, §5.1) |
| 5.17 / 8.5 Autenticação | Senha mínima de 12 caracteres; bloqueio após 5 tentativas em 15 min; token com expiração | **I** — `TAMANHO_MIN_SENHA = 12` (`schemas/core.py:16`); `limite_login.py` (reserva atômica); JWT com `exp` obrigatório, 480 min (`config.py:40`); sessão do navegador em cookie `HttpOnly` (em produção `Secure; SameSite=None; Partitioned`), token fora do alcance do JavaScript, escrita pelo cookie exige `X-Requisicao` contra CSRF, `POST /auth/logout` (A-20) | Revogação de token no logout (Backlog) |
| 5.17 Armazenamento de senhas | Hash com sal e função lenta | **P** — PBKDF2-SHA256 com sal; **120 mil iterações** (`auth.py:34`), abaixo das 600 mil recomendadas pela OWASP para PBKDF2-SHA256 | Novo achado **A-24**: aumentar as iterações com rehash no login |
| 8.2 Acesso privilegiado | Gestor só para quem administra; primeiro gestor criado fora da API | **I** — sem usuários de demonstração em produção (`seg-1`); comando `criar_gestor` | Desativar as contas demo em produção (A-01, ação da diretoria) |

### 6.3 Proteção de dados e da aplicação

| Controle | Diretriz | Situação e evidência | Lacuna e passo |
|---|---|---|---|
| 8.7 Proteção contra malware | Só PDF real e até 5 MB no upload | **I** — assinatura `%PDF-` e leitura com limite (`seg-6`) | Limite de corpo no proxy (Backlog) |
| 8.10 Exclusão de informação | Anonimizar em vez de apagar sem registro; prazos de retenção | **I** — retenção com anonimização diária (`priv-4`, `priv-5`); eliminação a pedido como anonimização auditada (`priv-6`); expurgo da trilha em 24 meses (`aud-2`) | — |
| 8.11 Mascaramento de dados | Mascarar CPF, RG, data de nascimento e dados sensíveis no currículo | **N** — texto integral salvo (A-15) | `priv-3` |
| 8.12 / minimização | Respostas só com o necessário | **I** — lista e ranking sem currículo (`priv-2`); token sem e-mail (`seg-5`) | — |
| 8.24 Criptografia | HTTPS em todo o tráfego; JWT assinado com segredo forte; segredos fora do código | **P** — HTTPS fornecido pelas plataformas (não verificado em produção); só HMAC permitido (`auth.py:16`); `JWT_SECRET` gerado pelo Render (`render.yaml:22`) e validado no startup (`config.py`); `.env` no `.gitignore` | Confirmar HTTPS e cabeçalhos de segurança (HSTS) em produção (Backlog) |
| 8.26 Requisitos de segurança da aplicação | Validação de entrada com os tamanhos das colunas; redirect só interno | **I** — `CandidatoCriar` (`seg-6`); `destinoSeguro` (`seg-7`) | Validar campos de vaga (Backlog) |

### 6.4 Operação, registro e continuidade

| Controle | Diretriz | Situação e evidência | Lacuna e passo |
|---|---|---|---|
| 8.8 Vulnerabilidades técnicas | Dependências e runtimes suportados; versões fixadas; revisão a cada ciclo | **P** — `python-jose` trocado por PyJWT (`seg-5`); dependências do backend fixadas; varredura semanal no CI (`pip-audit`, `npm audit`; `ops-3`); vulnerabilidades da 1ª varredura corrigidas em 25/11/2026 (A-26: Next.js 16.4.6, FastAPI 0.165/Starlette 1.10, PyJWT 2.15.1, python-multipart 0.0.34); frontend em Node 24 LTS (`ops-5`, A-23 resolvido no código); containers sem root, `requirements-dev.txt` separado e `/docs` fechado em produção (`ops-5`, A-13) | validação das imagens no CI (1º push) |
| 8.9 Gestão de configuração | Containers sem root; dependências de teste fora da imagem; documentação da API fechada em produção | **N** — Dockerfiles sem `USER`; `pytest` na imagem; `/docs` aberto (A-13) | `ops-5` |
| 8.13 Backup | Backup diário e restauração testada todo trimestre | **P** — scripts de backup criptografado com rotação 7+4, restauração com retenção reaplicada e teste automático (`ops-2`, `docs/operacao/backup-restauracao.md`). Falta agendar o backup real | agendamento (responsável técnico); `gov-10` |
| 8.15 Registro (logging) | Registrar autenticação, alterações e acesso a dado pessoal, sem gravar o conteúdo pessoal | **I** — bloqueio de login sem e-mail (`seg-4`); data e autor nos registros (`aud-1`); trilha `audit_log` com escrita, exclusão, login e falha de login, 24 meses (`aud-2`); leitura de currículo, listagem e ranking (`aud-3`); consulta pelo gestor em `/auditoria`, somente leitura, com cada consulta registrada na própria trilha (`aud-4`); logs de aplicação sem dado pessoal: erros só com tipo e local, com guarda automática nos testes (A-25). IP do cliente atrás do proxy do Render pelo `True-Client-IP`, aceito só de conexões da rede do proxy (A-28) | `aud-4` (tela) |
| 8.16 Monitoramento | Disponibilidade monitorada; health check que testa o banco | **P** — `/health/pronto` testa o banco; log de requisições sem dado pessoal; erros sem mensagem; SQL com `hide_parameters` (`ops-1`, `docs/operacao/monitoramento.md`). Falta ligar o monitor externo | monitor externo (ação do responsável técnico) |
| 5.24–5.28 Incidentes | Registrar, classificar, responder e aprender; incidente com dado pessoal comunicado em 3 dias úteis | **P** — chamado `incidente` crítico com SLA (`svc-1`) e plano de resposta e comunicação (`lgpd/07-resposta-incidentes-dados.md`, `lgpd-7`: fases, critérios de risco relevante, 3 dias úteis, registro por 5 anos). Falta aprovação e o primeiro exercício | exercício anual (Backlog) |
| 5.29 / 5.30 Continuidade | RTO/RPO definidos e plano testado | **P** — plano de continuidade com BIA, RTO/RPO por serviço, 9 cenários e programa de testes (`11-infra-continuidade.md`, `gov-10`); teste de restauração no CI. Falta o primeiro exercício de mesa e a aprovação | exercício semestral; cópia fora do local (`11` §7) |

### 6.5 Desenvolvimento e mudanças

| Controle | Diretriz | Situação e evidência | Lacuna e passo |
|---|---|---|---|
| 8.25 / 8.28 Ciclo e codificação seguros | Mudança em branch; revisão independente com checklist P1–P9; testes antes da revisão | **I** — praticado em 9 rodadas de código (`seg-1`..`seg-7`, `priv-1`, `priv-2`), com revisões registradas | Template de PR (`ops-4`) |
| 8.29 Testes de segurança | Testes de permissão, token, upload, limite de login e redirect | **I** — 277 testes no backend e 28 no frontend | Cobertura no CI (`ops-3`) |
| 8.32 Gestão de mudanças | Nada vai para produção sem CI verde | **P** — CI com backend, frontend e teste de restauração; Render só publica com os checks verdes (`autoDeployTrigger: checksPass`) (`ops-3`, `docs/operacao/integracao-continua.md`). Template de PR com checklist de privacidade e `CHANGELOG.md` (`ops-4`). Processo de mudanças com tipos, aprovação, janela e emergência (`12-gestao-mudancas.md`, `gov-11`). Falta a proteção da branch `main` no GitHub | proteção de branch e 1º CI verde (responsável pelo repositório) |

## 7. Regras de uso para os usuários

1. A conta é pessoal: não compartilhe senha nem deixe o sistema aberto em computador de uso coletivo.
2. Use senha de pelo menos 12 caracteres e não a reutilize em outros serviços.
3. Não registre dados pessoais nos campos de observação de pedidos e fornecedores.
4. Não copie currículos ou dados de candidatos para fora do sistema (planilhas, aplicativos de mensagem).
5. Comunique na hora qualquer suspeita de acesso indevido, perda de dados ou mensagem de phishing que use o nome do sistema.
6. Ao sair da empresa ou mudar de função, o acesso é desativado ou ajustado pelo dono do processo.

## 8. Regras de desenvolvimento seguro (equipe de TI)

1. Toda mudança em branch `feature/*`; nada direto na `main`.
2. Nenhum segredo, senha real ou dado pessoal real no repositório, em testes ou na documentação.
3. Testes e lint antes da revisão; a revisão independente aplica o checklist de privacidade P1–P9.
4. Rota nova exige regra de perfil (o teste `test_matriz_cobre_todas_as_rotas_protegidas` impede esquecer).
5. Achado de revisão crítico ou alto é corrigido antes do registro da rodada; médios e baixos vão para o backlog.
6. Mudança que toca mais de 5 arquivos de código, ou que cria migração, é planejada e aprovada antes.

## 9. Exceções, descumprimento e revisão

- **Exceções**: pedidas ao gestor de TI e aprovadas pela diretoria, com prazo e risco aceito registrados como decisão do comitê.
- **Descumprimento**: tratado pela diretoria conforme o contrato de trabalho ou de prestação de serviço. Incidente com dado pessoal segue `lgpd/07-resposta-incidentes-dados.md`.
- **Revisão**: anual, ou após incidente relevante, mudança de provedor ou reauditoria com achado crítico.
- **Aprovação**: diretoria, na primeira reunião do comitê de TI e Privacidade.

## 10. Resumo da situação dos controles

| Situação | Quantidade | Controles |
|---|---|---|
| Implementado (I) | 13 | 5.1, 5.2, 5.12, 5.15/8.3, 5.17/8.5, 8.2, 8.7, 8.10, 8.12, 8.15, 8.26, 8.25/8.28, 8.29 |
| Parcial (P) | 12 | 5.9, 5.19/5.23, 5.24–5.28, 5.29/5.30, 8.13, 8.16, 8.32, 5.31/5.34, 5.16/5.18, 5.17 (senhas), 8.24, 8.8 |
| Planejado (N) | 2 | 8.11, 8.9 |

## Referências

- ABNT. *NBR ISO/IEC 27002:2022 — Segurança da informação, segurança cibernética e proteção à privacidade — Controles de segurança da informação*.
- ABNT. *NBR ISO/IEC 27001:2022 — Sistemas de gestão da segurança da informação — Requisitos*.
- ANPD. *Resolução CD/ANPD nº 2/2022*, art. 13 (política simplificada de segurança).
- BRASIL. *Lei nº 13.709/2018 (LGPD)*, arts. 6º, 46, 48, 50.
- OWASP. *Password Storage Cheat Sheet* (iterações recomendadas para PBKDF2-HMAC-SHA256).
- ISACA. *COBIT 2019* — APO13, DSS05.

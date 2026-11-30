# Relatório de Auditoria de Sistemas — Auditoria Inicial

**Sistema de Gestão para Construção Civil**
Disciplina: Gestão e Governança de Tecnologia da Informação (ITI-020) — FATEC Carapicuíba, ADS
Equipe: Kleber Kauã, Gustavo Borges, Kevin Torquato e Amanda Ribeiro
Data de emissão: 24/11/2026 · Versão 1.1 (reauditoria em 25/11/2026, §11) · Tipo: auditoria inicial (*baseline*) e reauditoria

---

## 1. Identificação

| Item | Valor |
|---|---|
| Objeto auditado | Repositório `Kleber07Alves/sistema_construcao_civil`, branch `main`, commit `220888e` |
| Componentes | API FastAPI (`backend/`), frontend Next.js (`frontend/`), infraestrutura (`docker-compose.yml`, `render.yaml`, Dockerfiles) |
| Ambiente de produção | Frontend na Vercel, API no Render (região `oregon`, EUA), banco PostgreSQL no Neon (plano gratuito) |
| Auditados (papéis) | Controlador: construtora (cenário simulado). Operador e área de TI: equipe do projeto |
| Auditores | Equipe do projeto, atuando como auditoria interna de TI |

## 2. Objetivo

Avaliar o sistema quanto a **segurança da informação**, **proteção de dados pessoais (LGPD)**, **confiabilidade
das informações gerenciais**, **continuidade** e **gestão de mudanças**. O resultado serve de linha de base
(*as-is*) para o plano de governança de TI da disciplina e será comparado com a reauditoria final (seção 10).

## 3. Escopo e limitações

**Dentro do escopo**
- Código-fonte do backend e do frontend, modelos de dados e migrações.
- Configuração de implantação (`render.yaml`, Dockerfiles, `docker-compose.yml`, `.env.example`).
- Testes automatizados (`backend/tests/`) e documentação (`README.md`, `docs/`).
- Tratamento de dados pessoais de candidatos, usuários e contatos de fornecedores.

**Fora do escopo / limitações**
- **Cenário simulado.** Não há acesso à construtora. Processos de negócio e números operacionais vêm da documentação
  original do projeto, e não de entrevistas novas.
- **Sem acesso à produção.** Não foram inspecionados o banco no Neon, os painéis do Render e da Vercel nem os logs
  reais. Os achados de produção são inferidos da configuração versionada.
- **Sem teste de intrusão.** A avaliação é por inspeção de código e configuração (análise estática manual), sem
  exploração ativa.
- Dependências foram avaliadas pela versão declarada, sem varredura automatizada de CVE.

## 4. Metodologia

1. **Levantamento**: leitura da documentação do projeto e do PPC; mapeamento da arquitetura, dos perfis de acesso e
   dos dados tratados.
2. **Inspeção de código e configuração**: revisão de cada módulo (`core`, `logistico`, `rh`, `notificacoes`, `auth`)
   e dos arquivos de infraestrutura, comparando com os critérios da seção 5.
3. **Revisão de privacidade**: aplicação de um checklist de *privacy by design* (minimização, base legal, retenção,
   vazamento lateral, controle de acesso, terceiros, decisão automatizada, dados de teste) aos fluxos com dados pessoais.
   O checklist foi validado por um revisor independente sobre os endpoints de candidatos.
4. **Registro**: cada achado tem identificador (A-xx), evidência (`arquivo:linha`), critério violado, causa provável,
   efeito, recomendação e classificação de severidade.

**Escala de severidade**

| Severidade | Definição |
|---|---|
| Crítica | Permite comprometimento imediato do sistema ou dos dados em produção |
| Alta | Falha real em fluxo comum, violação de LGPD ou de controle de acesso, ou perda de informação gerencial |
| Média | Falha em caso de borda, ausência de controle preventivo ou de teste importante |
| Baixa | Endurecimento, boas práticas, legibilidade |

## 5. Critérios de auditoria

| Referência | Uso |
|---|---|
| **ISO/IEC 27002:2022** | Controles de segurança: 5.17 (autenticação), 5.34 (privacidade e PII), 8.5 (autenticação segura), 8.7 (malware), 8.8 (vulnerabilidades técnicas), 8.9 (configuração), 8.10 (exclusão), 8.11 (mascaramento), 8.13 (backup), 8.15 (logging) |
| **LGPD — Lei 13.709/2018** | arts. 5º, 6º, 7º, 9º, 11, 15–20, 33–38, 41, 46 e 48 |
| **Resoluções da ANPD** | CD/ANPD nº 2/2022 (agentes de pequeno porte), nº 15/2024 (comunicação de incidente), nº 19/2024 (transferência internacional) |
| **COBIT 2019** | APO13, APO14, BAI06, DSS01, DSS04, DSS05, MEA01, MEA03 |
| **OWASP Top 10 (2021)** | A01 controle de acesso, A04 design inseguro, A06 componentes vulneráveis, A07 falhas de autenticação |

## 6. Sumário executivo

Foram identificados **19 achados**: **1 crítico**, **9 altos**, **8 médios** e **1 baixo**.

| Severidade | Qtde | Achados |
|---|---|---|
| Crítica | 1 | A-01 |
| Alta | 9 | A-02, A-03, A-04, A-10, A-14, A-15, A-16, A-18, A-19 |
| Média | 8 | A-05, A-06, A-07, A-08, A-09, A-11, A-12, A-17 |
| Baixa | 1 | A-13 |

| Domínio | Achados |
|---|---|
| Segurança da informação | A-01, A-06, A-07, A-08, A-09, A-13 |
| Proteção de dados pessoais (LGPD) | A-02, A-14, A-15, A-16, A-17, A-18, A-19 |
| Confiabilidade da informação gerencial | A-03 |
| Rastreabilidade e monitoramento | A-04, A-11 |
| Continuidade | A-10 |
| Gestão de mudanças e qualidade | A-05, A-12 |

**Principais conclusões**
1. **Credenciais padrão em produção (A-01)** é o risco mais urgente: qualquer leitor do README pode entrar como gestor
   num banco recém-criado.
2. **O módulo de RH concentra o risco de privacidade.** Ele trata currículos de pessoas externas, que não usam o
   sistema, e os ranqueia automaticamente. Hoje o acesso não é restrito por perfil (A-02), as respostas trazem mais
   dados do que o necessário (A-14), o texto é guardado sem filtrar dados sensíveis (A-15), não há prazo de retenção
   (A-18), não há revisão humana registrada do ranking (A-16) e o titular não tem canal de contato (A-19).
3. **Não existe trilha de auditoria (A-04).** O sistema não consegue responder "quem fez o quê e quando". Isso
   inviabiliza auditorias futuras e a prestação de contas exigida pela LGPD (art. 6º X).
4. **O indicador central do módulo logístico tem um defeito (A-03).** Pedidos com risco relevante aparecem como
   "verde", o que ataca diretamente o problema de negócio que o sistema existe para resolver.
5. **Faltam processos de TI básicos**: integração contínua e controle de mudanças (A-12), backup testado (A-10) e
   monitoramento (A-11).

## 7. Matriz de achados

| ID | Título | Severidade | COBIT | Critério principal |
|---|---|---|---|---|
| A-01 | Usuários de demonstração com senha fraca criados em produção | Crítica | DSS05 | ISO 27002 5.17; OWASP A07 |
| A-02 | Dados de candidatos acessíveis ao perfil operador | Alta | APO13 | LGPD art. 6º III, 46; OWASP A01 |
| A-03 | Faixas de classificação de alerta com lacuna | Alta | MEA01 | Requisito funcional do módulo logístico |
| A-04 | Sem trilha de auditoria nem registro de data e autor | Alta | MEA01, DSS05 | ISO 27002 8.15; LGPD art. 6º X |
| A-05 | Testes não cobrem o controle de acesso por perfil | Média | BAI06 | COBIT BAI06/BAI07 |
| A-06 | Login sem limite de tentativas | Média | DSS05 | ISO 27002 8.5; OWASP A07 |
| A-07 | Biblioteca JWT com vulnerabilidades conhecidas | Média | DSS05 | ISO 27002 8.8; OWASP A06 |
| A-08 | Upload valida só a extensão do arquivo | Média | DSS05 | ISO 27002 8.7; OWASP A04 |
| A-09 | Redirecionamento aberto no login | Média | DSS05 | OWASP A01 |
| A-10 | Sem backup e restauração documentados | Alta | DSS04 | ISO 27002 8.13 |
| A-11 | Monitoramento mínimo; health check não testa o banco | Média | DSS01 | COBIT DSS01, MEA01 |
| A-12 | Sem integração contínua nem processo de mudança | Média | BAI06 | COBIT BAI06; ITIL habilitação de mudanças |
| A-13 | Containers como root, dependências de teste em produção, documentação da API pública | Baixa | DSS05 | ISO 27002 8.9 |
| A-14 | Listas e ranking devolvem o currículo inteiro | Alta | APO14 | LGPD art. 6º III |
| A-15 | Currículo salvo sem filtro de dados pessoais e sensíveis | Alta | APO13 | LGPD arts. 5º II, 11; ISO 27002 8.11 |
| A-16 | Ranking é decisão automatizada sem aviso nem revisão humana | Alta | MEA03 | LGPD art. 20 |
| A-17 | Transferência internacional de dados não documentada | Média | MEA03 | LGPD arts. 33–36; Res. CD/ANPD 19/2024 |
| A-18 | Sem retenção nem descarte de dados de candidatos | Alta | APO14 | LGPD arts. 15–16, 37 |
| A-19 | Sem canal do titular, política de privacidade nem plano de incidente | Alta | MEA03 | LGPD arts. 9º, 18, 41, 48; Res. CD/ANPD 2/2022 e 15/2024 |

## 8. Detalhamento dos achados

Formato: **Condição** (o que foi encontrado) · **Critério** (o que deveria ser) · **Causa** · **Efeito** · **Recomendação**.

### A-01 — Usuários de demonstração com senha fraca criados em produção · Crítica
- **Condição**: `backend/app/seed.py:58-74` cria os usuários gestor, operador e rh com senha `123456`. A função é chamada em todo startup (`backend/app/main.py:75`), sem distinguir o ambiente, sempre que o banco não tem usuários. `README.md:273-279` publica as três credenciais ao lado da URL de produção.
- **Critério**: ISO 27002 5.17. Informações de autenticação não podem ser padrão, previsíveis ou públicas.
- **Causa**: o seed foi pensado para demonstração acadêmica e reaproveitado no deploy.
- **Efeito**: em qualquer recriação do banco de produção (por exemplo, migração para outro Neon), o sistema nasce com um gestor acessível a qualquer pessoa, com acesso total, inclusive aos currículos.
- **Recomendação**: executar o seed só fora de produção, retirar as senhas do README e trocar as senhas existentes em produção.

### A-02 — Dados de candidatos acessíveis ao perfil operador · Alta
- **Condição**: `GET /rh/candidatos` (`backend/app/routers/rh.py:118-123`) e `GET /rh/vagas/{id}/ranking` (`rh.py:217-221`) exigem apenas usuário autenticado (`usuario_atual`). Já as rotas de escrita do mesmo módulo exigem gestor ou rh. No frontend, o link de RH aparece para todos os perfis.
- **Critério**: LGPD art. 6º III (necessidade) e art. 46 (medidas de segurança); OWASP A01.
- **Causa**: o perfil foi verificado só nas operações de escrita.
- **Efeito**: o operador de logística lê nome, e-mail e currículo completo de pessoas externas, sem necessidade.
- **Recomendação**: restringir leitura de candidatos e ranking a gestor e rh, no backend e no frontend, com testes de acesso negado.

### A-03 — Faixas de classificação de alerta com lacuna · Alta
- **Condição**: em `backend/app/services/logistico_ml.py:184-193`, a faixa amarela é `0,40 ≤ p ≤ 0,64` e a vermelha começa em `0,65` só com prioridade alta, ou em `0,85` para qualquer prioridade. Um pedido de **prioridade média** com probabilidade entre **0,65 e 0,84** é classificado como **verde**. Valores entre 0,64 e 0,65 também caem em verde.
- **Critério**: o requisito do módulo logístico (alerta proporcional ao risco) e a confiabilidade do indicador (COBIT MEA01).
- **Causa**: faixas fechadas com limites discretos, sem teste de borda. Os 4 testes existentes não cobrem esse intervalo.
- **Efeito**: o gestor deixa de agir sobre pedidos com alta chance de atraso, justamente o problema que o sistema existe para evitar (parada de obra).
- **Recomendação**: usar faixas contínuas (`≥` / `<`) e adicionar testes de borda.

### A-04 — Sem trilha de auditoria nem registro de data e autor · Alta
- **Condição**: nenhum modelo em `backend/app/models/` tem `created_at`, `updated_at` ou `created_by`, e não há tabela de auditoria. Exclusões de candidatos, obras e pedidos não deixam registro. Uma docstring em `routers/core.py` cita trilha de auditoria, que não existe.
- **Critério**: ISO 27002 8.15 (logging); LGPD art. 6º X (responsabilização e prestação de contas); COBIT MEA01.
- **Causa**: o MVP priorizou funcionalidade.
- **Efeito**: não é possível investigar incidentes, provar conformidade nem auditar acessos a dados pessoais.
- **Recomendação**: registrar data e autor nos modelos e criar um log de auditoria das operações de escrita, do login e do acesso a dados pessoais, consultável pelo gestor e sem guardar o conteúdo do currículo.

### A-05 — Testes não cobrem o controle de acesso por perfil · Média
- **Condição**: `backend/tests/conftest.py` faz um único login como gestor, reutilizado nos 45 testes. Nenhum teste verifica a resposta 403 para operador ou rh.
- **Critério**: COBIT BAI06/BAI07 (testes de mudanças).
- **Causa**: fixture única por simplicidade.
- **Efeito**: regressões de permissão, como a do A-02, passam despercebidas.
- **Recomendação**: fixtures por perfil e testes de acesso negado para cada rota restrita.

### A-06 — Login sem limite de tentativas · Média
- **Condição**: `POST /auth/login` (`backend/app/routers/auth.py:12-17`) não limita tentativas nem bloqueia temporariamente. A senha mínima tem 6 caracteres (`backend/app/schemas/core.py:22`).
- **Critério**: ISO 27002 8.5; OWASP A07.
- **Efeito**: ataques de força bruta ou de *credential stuffing* contra contas com acesso a dados pessoais.
- **Recomendação**: limite por e-mail e IP, com bloqueio temporário, e revisão da política de senha.

### A-07 — Biblioteca JWT com vulnerabilidades conhecidas · Média
- **Condição**: `backend/requirements.txt:8` declara `python-jose[cryptography]==3.3.0`, versão com CVEs publicadas e projeto com manutenção reduzida.
- **Critério**: ISO 27002 8.8; OWASP A06.
- **Recomendação**: migrar para PyJWT e incluir verificação de dependências na integração contínua (A-12).

### A-08 — Upload valida só a extensão do arquivo · Média
- **Condição**: `backend/app/routers/rh.py:156-160` aceita qualquer arquivo cujo nome termine em `.pdf` e lê o conteúdo inteiro para a memória antes de checar o limite de 5 MB.
- **Critério**: ISO 27002 8.7; OWASP A04.
- **Efeito**: arquivos não-PDF chegam ao parser, e há consumo de memória com arquivos grandes.
- **Recomendação**: validar a assinatura `%PDF-` e ler em blocos até o limite.

### A-09 — Redirecionamento aberto no login · Média
- **Condição**: `frontend/app/login/page.tsx:44-45` passa o parâmetro `?redirect=` diretamente a `router.replace`.
- **Critério**: OWASP A01 (redirecionamentos não validados).
- **Efeito**: links de phishing que usam o domínio legítimo do sistema.
- **Recomendação**: aceitar só caminhos relativos que começam com `/` (e não com `//`).

### A-10 — Sem backup e restauração documentados · Alta
- **Condição**: não há script, rotina nem procedimento de backup ou restauração no repositório. A continuidade depende só dos recursos do plano gratuito do Neon, sem RTO/RPO definidos nem teste de restauração.
- **Critério**: ISO 27002 8.13; COBIT DSS04.
- **Efeito**: perda do histórico de fornecedores e entregas, que é a base do cálculo de risco.
- **Recomendação**: definir RTO/RPO, criar scripts de dump e restauração, testar a restauração e escrever um runbook.

### A-11 — Monitoramento mínimo; health check não testa o banco · Média
- **Condição**: `/health` (`backend/app/main.py:110-112`) retorna `ok` sem consultar o banco. O log de acesso do uvicorn está em `WARNING` (`main.py:35`), então requisições não são registradas.
- **Critério**: COBIT DSS01, MEA01.
- **Efeito**: o Render considera a API saudável mesmo com o banco fora do ar; falhas não são detectadas.
- **Recomendação**: health check com `SELECT 1`, log de requisições sem dados pessoais e monitor externo de disponibilidade.

### A-12 — Sem integração contínua nem processo de mudança · Média
- **Condição**: não existe `.github/workflows`. O Render faz deploy automático a cada push (`render.yaml:10`, `autoDeploy: true`), sem nenhuma barreira de testes.
- **Critério**: COBIT BAI06; ITIL 4 (habilitação de mudanças).
- **Efeito**: código que quebra testes pode chegar à produção.
- **Recomendação**: pipeline de CI (testes, lint, build), template de PR com checklist, CHANGELOG e versionamento.

### A-13 — Containers como root, dependências de teste em produção, documentação da API pública · Baixa
- **Condição**: `backend/Dockerfile` e `frontend/Dockerfile` não definem `USER`; `pytest` e `httpx` estão em `backend/requirements.txt:16-17` e vão para a imagem de produção; `/docs` e `/redoc` ficam abertos em produção.
- **Critério**: ISO 27002 8.9.
- **Recomendação**: usuário não-root, `requirements-dev.txt` separado, documentação da API desligada ou protegida em produção.

### A-14 — Listas e ranking devolvem o currículo inteiro · Alta
- **Condição**: `CandidatoSaida` (`backend/app/schemas/rh.py:45-61`) inclui `curriculo_texto` e é usado na listagem e dentro de `RankingCandidato` (`schemas/rh.py:68-71`). A tela de RH usa só nome, cargo e experiência no ranking, e nunca exibe o currículo.
- **Critério**: LGPD art. 6º III (minimização); COBIT APO14.
- **Efeito**: a cada carga da página, o texto integral de todos os currículos vai duas vezes para o navegador, ampliando a superfície de vazamento (cache, extensões, ferramentas do desenvolvedor).
- **Recomendação**: schema resumido para listas e ranking; detalhe só por id, com registro de acesso.

### A-15 — Currículo salvo sem filtro de dados pessoais e sensíveis · Alta
- **Condição**: o texto extraído do PDF é gravado integralmente em `curriculo_texto` (`backend/app/routers/rh.py:179`; cadastro manual em `:139`). Currículos costumam conter CPF, RG, data de nascimento, estado civil, endereço e, às vezes, dados sensíveis (saúde, religião, filiação sindical).
- **Critério**: LGPD arts. 5º II e 11 (dados sensíveis) e 6º III; ISO 27002 8.11 (mascaramento).
- **Causa**: a extração foi desenhada para obter habilidades; o resto do texto foi mantido por conveniência.
- **Efeito**: acúmulo desnecessário de dados de alto risco e possibilidade de discriminação na seleção.
- **Recomendação**: mascarar esses padrões antes de salvar e não manter o texto bruto após a extração.

### A-16 — Ranking é decisão automatizada sem aviso nem revisão humana · Alta
- **Condição**: `calcular_score` (`backend/app/services/rh_nlp.py:359`) gera a pontuação e `ranking_vaga` (`routers/rh.py:217`) ordena os candidatos. Os motivos são calculados, mas não há aviso de que o resultado é só apoio à decisão nem registro da decisão humana. A tela destaca em vermelho scores abaixo de 40.
- **Critério**: LGPD art. 20 (direito de revisão de decisões tomadas só com base em tratamento automatizado).
- **Efeito**: candidatos descartados apenas pelo score, sem como pedir revisão; viés do algoritmo sem controle.
- **Recomendação**: exibir os motivos e um aviso de apoio à decisão, e registrar a decisão humana (responsável, data, justificativa).

### A-17 — Transferência internacional de dados não documentada · Média
- **Condição**: a API roda no Render em `region: oregon`, EUA (`render.yaml:8`); o frontend, na Vercel; o banco, no Neon (região não confirmada). Não há registro do mecanismo legal da transferência nem menção a ela para o titular.
- **Critério**: LGPD arts. 33–36; Resolução CD/ANPD nº 19/2024 (cláusulas-padrão contratuais).
- **Recomendação**: documentar país e mecanismo por fornecedor, avaliar hospedagem no Brasil e informar a transferência na política de privacidade.

### A-18 — Sem retenção nem descarte de dados de candidatos · Alta
- **Condição**: o modelo `Candidato` (`backend/app/models/rh.py`) não tem data de coleta, base legal nem prazo de retenção. A exclusão (`routers/rh.py:188-210`) é física e não deixa registro.
- **Critério**: LGPD arts. 15–16 (término do tratamento) e 37 (registro das operações).
- **Efeito**: currículos guardados indefinidamente; exclusões sem prova.
- **Recomendação**: registrar base legal e prazo, anonimizar automaticamente quando o prazo vencer e trocar a exclusão física por anonimização auditada.

### A-19 — Sem canal do titular, política de privacidade nem plano de incidente · Alta
- **Condição**: o frontend não tem página de privacidade, e não há procedimento de atendimento a titulares nem de resposta a incidentes. O candidato não é usuário do sistema e não tem como exercer seus direitos.
- **Critério**: LGPD arts. 9º (transparência), 18 (direitos), 41 (encarregado e canal), 48 (incidentes); Resolução CD/ANPD nº 2/2022 (o agente de pequeno porte é dispensado de encarregado, mas não do canal) e nº 15/2024 (comunicação de incidente em 3 dias úteis).
- **Recomendação**: política de privacidade pública; formulário que abre uma solicitação com prazo de 15 dias (art. 19); runbook de resposta a incidentes.

## 9. Plano de ação

Cada recomendação foi convertida em um ou mais passos do plano de governança (`docs/governanca/` e roadmap do projeto).

| Achado | Passos | Entrega | Prazo |
|---|---|---|---|
| A-01 | `seg-1` | Seed só fora de produção; README sem senhas | 01/12/2026 |
| A-02 | `priv-1` | Leitura de candidatos e ranking só para gestor e rh | 04/12/2026 |
| A-03 | `seg-2` | Faixas contínuas e testes de borda | 02/12/2026 |
| A-04 | `aud-1`, `aud-2`, `aud-4` | Data/autor nos modelos, log de auditoria, tela de consulta | 23/12/2026 a 08/01/2027 |
| A-05 | `seg-3` | Fixtures por perfil e testes de acesso negado | 03/12/2026 |
| A-06 | `seg-4` | Limite de tentativas no login | 08/12/2026 |
| A-07 | `seg-5` | Migração para PyJWT | 09/12/2026 |
| A-08 | `seg-6` | Validação da assinatura PDF e leitura limitada | 10/12/2026 |
| A-09 | `seg-7` | Validação do parâmetro de redirecionamento | 11/12/2026 |
| A-10 | `ops-2`, `gov-10` | Scripts de backup/restauração; plano de continuidade | 14 a 17/01/2027 |
| A-11 | `ops-1` | Health check com banco; logs de requisição | 14/01/2027 |
| A-12 | `ops-3`, `ops-4`, `gov-11` | CI, template de PR, CHANGELOG, processo de mudança | 15 a 18/01/2027 |
| A-13 | `ops-5` | Containers não-root; dependências de desenvolvimento separadas; `/docs` fechado | 16/01/2027 |
| A-14 | `priv-2`, `aud-3` | Schema resumido; detalhe por id com registro de acesso | 05/12 e 26/12/2026 |
| A-15 | `priv-3` | Mascaramento de dados pessoais e sensíveis | 19/12/2026 |
| A-16 | `priv-7` | Aviso de apoio à decisão e registro da decisão humana | 28/12/2026 |
| A-17 | `lgpd-8` | Avaliação de transferência internacional | 28/12/2026 |
| A-18 | `lgpd-5`, `priv-4`, `priv-5`, `priv-6` | Política de retenção, campos, job de anonimização, direitos do titular | 18 a 27/12/2026 |
| A-19 | `lgpd-4`, `lgpd-6`, `lgpd-7`, `priv-8` | Política de privacidade, atendimento ao titular, plano de incidentes, página pública | 30/12/2026 a 12/01/2027 |

**Prioridade de tratamento**: (1) A-01 e A-02, pela exposição imediata; (2) A-03 e A-14, que são correções baratas
de alto impacto; (3) os achados que exigem decisão de governança antes do código (A-18, A-16, A-17), tratados depois
do inventário de dados e do RIPD; (4) os achados de processo e operação (A-10 a A-13).

## 10. Parecer

Na data desta auditoria, o sistema **cumpre seu objetivo funcional**, mas **não atende aos requisitos mínimos de
segurança e de proteção de dados** para operar em produção com dados reais de candidatos. A combinação de
credenciais padrão (A-01), ausência de trilha de auditoria (A-04) e tratamento de currículos sem controles de
necessidade, retenção e transparência (A-02, A-14 a A-19) caracteriza um **nível de controle inicial**. A
classificação de capacidade por objetivo COBIT será feita em `04-cobit-maturidade.md`.

Recomenda-se não carregar dados reais de candidatos no ambiente de produção até a conclusão dos passos `seg-1`,
`priv-1`, `priv-2` e `priv-3`.

## 11. Reauditoria (25/11/2026, passo `gov-12`)

**Como foi feita.**
- Feita por um **verificador independente**, que não implementou as correções (agente de auditoria em modo só leitura).
- Cobriu os 26 achados: os 20 desta auditoria e os 6 registrados depois.
- Para cada achado, o verificador releu a recomendação, conferiu código, configuração e documentos, rodou as suítes
  de teste e classificou em: **resolvido**, **parcialmente resolvido** (dizendo o que falta e se é código ou ação
  externa), **pendente** ou **risco aceito**.
- Base: árvore de trabalho da branch `feature/ggti-gov-1`. **Nada foi commitado nem implantado** desde a auditoria, e o
  CI nunca rodou.

### 11.1 Status por achado

| Achado | Sev. | Status | Evidência principal | O que falta |
|---|---|---|---|---|
| A-01 | Crítica | Parcial | Seed só fora de produção e aviso no log se houver conta demo ativa (`main.py`); `criar_gestor`; README sem senha; `test_seed.py` | **Ação externa**: desativar as contas demo no banco de produção |
| A-02 | Alta | **Resolvido** | Candidatos e ranking só para gestor e rh (`routers/rh.py`); link de RH condicionado ao perfil; matriz RBAC em `test_rbac.py` | — |
| A-03 | Alta | **Resolvido** | Faixas contínuas (`logistico_ml.py`); testes de borda em `test_logistico.py` | — |
| A-04 | Alta | **Resolvido** | Data e autor (`rastreio.py`), `AuditLog` sem valores, login e leitura de dado pessoal registrados, consulta só do gestor (`/auditoria`); 42 testes | Ressalva: IP do proxy (A-28) |
| A-05 | Média | **Resolvido** | Fixtures por perfil; matriz endpoint × perfil com teste de cobertura de todas as rotas | — |
| A-06 | Média | Parcial | 5 tentativas em 15 min por e-mail, reserva antes do PBKDF2, senha mínima de 12; `test_limite_login.py` | **Código**: limite por IP, que a recomendação pede (depende do A-28) |
| A-07 | Média | **Resolvido** | PyJWT 2.15.1, sem `jose`, lista de algoritmos aceitos; `test_token.py` | — |
| A-08 | Média | **Resolvido** | Leitura em blocos com corte em 5 MB, assinatura `%PDF-`; `test_upload.py` | — |
| A-09 | Média | **Resolvido** | `lib/redirecionamento.ts` só aceita caminho interno; testes de unidade | — |
| A-10 | Alta | Parcial | RPO/RTO (`11`), scripts e runbook de backup, job de restauração no CI. O teste de restauração rodou **localmente** em PostgreSQL 17 descartável nas rodadas 46 e 47 (registro no vault), mas nunca no CI | **Ação externa**: agendar o backup diário real; cópia fora do local; CI rodando |
| A-11 | Média | Parcial | `/health/pronto` com banco; log de requisições sem dado pessoal; `test_observabilidade.py` | **Ação externa**: ligar o monitor externo |
| A-12 | Média | Parcial | `ci.yml` (4 jobs), template de PR, `CHANGELOG.md`, `12-gestao-mudancas.md`, `checksPass` | **Ação externa**: push, 1º CI e proteção da `main`. **Código**: o CI vai falhar por causa do A-27 |
| A-13 | Baixa | **Resolvido** | `USER app` e `USER node`; `requirements-dev.txt`; `/docs` desligado em produção; `test_docs_producao.py` | Ressalva: o job de imagens ainda não rodou |
| A-14 | Alta | **Resolvido** | Listagem sem currículo; ranking só com id, nome, cargo e experiência; leitura do detalhe registrada | — |
| A-15 | Alta | **Resolvido** | Mascaramento antes de salvar nos dois caminhos; `test_mascaramento.py` | Registros antigos não remascarados (A-29) |
| A-16 | Alta | **Resolvido** | Aviso e motivos na tela; `X-Apoio-Decisao`; decisão humana com justificativa e cadeia de revisão; `test_decisao_humana.py` | — |
| A-17 | Média | **Risco aceito** | Avaliação por provedor e decisão D-11 (`lgpd/08` §7): só dados fictícios até levar os dados ao Brasil | **Ação externa**: executar a opção A antes do primeiro dado real |
| A-18 | Alta | **Resolvido** | Base legal, prazo, anonimização diária e na subida; exclusão vira anonimização auditada; 50 testes | — |
| A-19 | Alta | Parcial | `/privacidade` com protocolo e prazo; `lgpd/04`, `lgpd/06`, `lgpd/07`; `test_solicitacoes_titular.py` | **Ação externa**: deploy e dados do controlador. **Código**: limite do formulário vira global atrás do proxy (A-28) |
| A-20 | Média | Parcial | `sub` = id (sem e-mail no token) | **Código**: cookie `HttpOnly` + `Secure` no lugar do `localStorage` |
| A-21 | Média | **Pendente** | Fallback `spacy.blank("pt")` sem sentencizer quebra o cadastro (E030), reproduzido | **Código** |
| A-22 | Baixa | **Pendente** | Login retorna antes do PBKDF2 para e-mail inexistente | **Código** |
| A-23 | Média | **Resolvido** | `node:24-alpine`, `engines` 24.x, CI em Node 24 | Efeito em produção após o deploy |
| A-24 | Baixa | **Pendente** | PBKDF2 com 120 mil iterações, sem rehash | **Código** |
| A-25 | Média | **Resolvido** | `descrever_erro`; nenhum `exc_info`/`logger.exception`; guarda estática em `test_logs_sem_dados.py` | — |
| A-26 | Crítica | Parcial | Versões corrigidas fixadas (next 16.4.6, fastapi 0.165, starlette 1.10, PyJWT 2.15.1, python-multipart 0.0.34); varredura semanal no CI | **Ação externa**: deploy (a produção ainda roda as versões antigas) e 1ª execução da varredura |

### 11.2 Achados novos da reauditoria

| Achado | Sev. | Condição | Recomendação |
|---|---|---|---|
| **A-27** | Média | O job Backend do CI não baixa o modelo `pt_core_news_sm`. Com o fallback do A-21, a 1ª execução fica vermelha (simulado: 12 falhas e 6 erros), e com `checksPass` **todo deploy fica travado**. O `Dockerfile` também mascara a falha do download | Corrigir o A-21 (fallback com sentencizer ou regex); baixar o modelo no CI; build que falha sem o modelo |
| **A-28** | Média | O `start.sh` não configura o uvicorn para confiar no proxy do Render. O IP visto é o do proxy, o que tem três efeitos: o limite de 5 envios por hora do formulário do titular vira **global** (qualquer pessoa trava o canal do art. 18); a trilha grava o IP errado; o limite por IP do A-06 fica inviável | `--proxy-headers --forwarded-allow-ips` com a faixa do proxy, com teste de cabeçalho confiável e não confiável |
| **A-29** | Baixa | Não há remascaramento dos currículos gravados antes do `priv-3` | Migração ou script de remascaramento antes de dados reais (a D-11 atenua o risco) |
| **A-30** | Baixa | A imagem final do backend mantém `build-essential` (compilador) | Imagem multi-stage ou só com wheels, validada no job "Imagens Docker" |

A reauditoria também apontou uma inconsistência entre documentos: `lgpd/04` ainda chamava a transferência
internacional de "decisão pendente", embora a D-11 já tivesse sido tomada. Corrigido na mesma rodada.

### 11.3 Testes na reauditoria

- **Backend**: 711 passed, em Python 3.12 **com** o modelo spaCy instalado. Sem o modelo, como no CI e na imagem, o
  subconjunto upload, mascaramento, integração e minimização teve 12 falhas e 6 erros (A-21, A-27).
- **Frontend**: 98 testes passando; lint sem erros.
- **Migrações**: `alembic heads` com uma única head.

### 11.4 Contagem

| Status | Quantidade | Achados |
|---|---|---|
| Resolvido | **14** | A-02, A-03, A-04, A-05, A-07, A-08, A-09, A-13, A-14, A-15, A-16, A-18, A-23, A-25 |
| Parcialmente resolvido | **8** | A-01, A-06, A-10, A-11, A-12, A-19, A-20, A-26 |
| Pendente | **3** | A-21, A-22, A-24 |
| Risco aceito | **1** | A-17 (D-11) |
| Novos | **4** | A-27, A-28 (médios); A-29, A-30 (baixos) |

Dos **11 achados críticos e altos** (10 da auditoria inicial e o A-26), **7 estão resolvidos** (A-02, A-03, A-04, A-14,
A-15, A-16 e A-18). Os outros 4 são parciais: A-01, A-10, A-19 e A-26. Três deles dependem principalmente de **ação externa** (deploy, configuração, agendamento). O A-19 depende
também de código (A-28).

### 11.5 Novo parecer

O desenho dos controles saiu do **nível inicial** (§10) para um nível **gerenciado, ainda não comprovado em
operação**. Estão implementados e testados:
- RBAC com matriz exaustiva;
- minimização e mascaramento;
- trilha de auditoria completa;
- retenção com anonimização;
- decisão humana registrada;
- canal do titular;
- logs sem dado pessoal;
- imagens endurecidas.

A comprovação em operação ainda falta. Nada foi commitado, o CI não rodou e a produção roda o código antigo,
inclusive as dependências do A-26 e possivelmente as contas demo do A-01.

**Recomendação mantida e reforçada pela D-11.** Nenhum dado real de candidato entra até:
1. o commit, o CI verde e o deploy, o que exige corrigir antes o **A-27/A-21**;
2. a desativação das contas demo em produção (A-01);
3. a correção do A-28, para o canal do titular não ser derrubado;
4. a migração dos dados para o Brasil (opção A da D-11).

### 11.6 Correções depois da reauditoria

As linhas acima registram o estado de 25/11/2026, na reauditoria, e não são reescritas. As correções posteriores
ficam aqui, e só são consideradas resolvidas depois de confirmadas no CI.

| Achado | Correção | Evidência | Situação |
|---|---|---|---|
| A-21 | `blank("pt")` com `sentencizer`; cargo pelas 3 primeiras linhas sem segmentação; falha do NLP cai na regex (log com `descrever_erro`) | `tests/test_nlp_fallback.py` (8 testes: sem modelo, sem spaCy, modelo incompatível, falha do NLP, cadastro e upload); suíte completa com e sem o modelo: 719 passed | **Resolvido no código** |
| A-28 | `ip_da_requisicao` lê `IP_CABECALHO_CLIENTE` (`true-client-ip`) só quando o par direto está em `IP_PROXIES_CONFIAVEIS` (`10.0.0.0/8`) e o valor é um IP válido; `--no-proxy-headers` no uvicorn; `X-Forwarded-For` não é usado, porque o proxy do Render não limpa o valor do cliente | `tests/test_ip_cliente.py` (23 testes: cabeçalho forjado, valor inválido e IPv6 com zone id, limite do titular por cliente, IP na trilha do login e de escrita autenticada) | **Resolvido no código**; falta conferir em produção que o `True-Client-IP` chega **e que um valor forjado é descartado** (`monitoramento.md`, passos 2 a 4) |
| A-20 | Cookie `sessao` `HttpOnly` gravado pela API (produção: `Secure; SameSite=None; Partitioned`, montado à mão porque o Starlette só aceita `Partitioned` no Python 3.14); frontend sem `localStorage` nem token legível, com `credentials: "include"`; escrita pelo cookie exige `X-Requisicao` (CSRF); `POST /auth/logout`, `GET /auth/sessao` | `tests/test_sessao_cookie.py` (33 testes), `lib/api.test.mjs` (10); navegador local: `document.cookie` só com `sessao_ativa=1`, `localStorage` vazio, 403 sem o cabeçalho e 201 com ele, sessão mantida no recarregamento, logout com 401 depois | **Resolvido no código**; falta conferir o cookie entre sites em produção (Chrome, Firefox, Safari) |
| A-27 | Passo "Modelo de NLP" no job Backend do `ci.yml`, com a versão fixa 3.8.0, a mesma da imagem; `Dockerfile` sem `\|\| echo` e com verificação do carregamento | YAML válido; o job roda no 1º push | **Resolvido no código**, falta a 1ª execução do CI |

---

**Referências**
- ABNT. *NBR ISO/IEC 27002:2022 — Segurança da informação, segurança cibernética e proteção à privacidade — Controles de segurança da informação*.
- BRASIL. *Lei nº 13.709, de 14 de agosto de 2018 (Lei Geral de Proteção de Dados Pessoais)*.
- ANPD. *Resoluções CD/ANPD nº 2/2022, nº 15/2024 e nº 19/2024*.
- ISACA. *COBIT 2019 Framework: Governance and Management Objectives*. ISACA, 2018.
- FERNANDES, A. A.; ABREU, V. F. *Governança Digital 4.0*. Brasport, 2019.
- MOLINARO, C. R. *Gestão de tecnologia da informação – Governança de TI*. LTC, 2010.
- OWASP Foundation. *OWASP Top 10 — 2021*.

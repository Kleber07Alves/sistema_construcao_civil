# Runbook — Monitoramento de disponibilidade e logs

**Sistema de Gestão para Construção Civil** · Operação · passo `ops-1` · achado A-11 · COBIT DSS01, MEA01 ·
ISO/IEC 27002:2022 8.15, 8.16 · indicador **T-05** (`docs/governanca/02-bsc.md`; meta em `05-catalogo-servicos-sla.md` §5.3)

## 1. Os dois endpoints de saúde

| Rota | Pergunta que responde | Toca o banco? | Quem usa |
|---|---|---|---|
| `GET /health` | O processo da API responde? | Não | Render (`healthCheckPath` no `render.yaml`) e Docker: reiniciam o serviço se falhar |
| `GET /health/pronto` | A API responde **e** o banco aceita consulta? | Sim (`SELECT 1`) | **Monitor externo** de disponibilidade (T-05) |

- `/health/pronto` responde `200 {"status":"ok","banco":"ok"}` ou `503 {"status":"indisponivel","banco":"falha"}`,
  sem detalhes do erro. O log da API registra só o tipo do erro.
- O `/health` do Render **não** usa o banco de propósito: banco fora do ar não se resolve reiniciando a API, e
  reinícios em sequência só piorariam.

## 2. Configurar o monitor externo (ação do responsável técnico)

O sistema não traz monitor próprio. Use um serviço externo com plano gratuito: a conta é criada pelo responsável
técnico, com o e-mail da TI e nunca com dados de titulares.

| Item | Valor |
|---|---|
| URL monitorada | `https://<api-em-produção>/health/pronto` |
| Tipo | HTTP(S), espera status 200 |
| Intervalo | 5 minutos |
| Tempo limite | 60 segundos. A primeira chamada depois de inatividade "acorda" a API do Render e o banco do Neon, e demora |
| Janela | **Só em horário comercial** (segunda a sexta, 8h às 18h), que é o período da meta do T-05. Fora dela, desligar ou pausar o monitor |
| Alerta | E-mail para o responsável técnico e para o gestor depois de **2 falhas seguidas**. Uma falha isolada pode ser só a API acordando |
| Página de status pública | **Não** publicar: expõe o endereço da API |

**Atenção à cota do plano gratuito.** Um monitor chamando `/health/pronto` a cada 5 minutos mantém a API e o banco
**acordados** o tempo todo em que está ligado. Isso consome as horas de computação gratuitas do Neon e do Render.
Por isso o monitor fica só em horário comercial. Conferir a cota atual no painel de cada provedor antes de ligar e no
primeiro mês de uso. Se a cota não bastar, a decisão (plano pago ou intervalo maior) vai ao comitê e entra no TCO
(`gov-9`).

## 3. Como medir o T-05

`T-05 = 1 − (minutos indisponível / minutos do horário comercial do mês)`.

- **Indisponível**: `/health/pronto` falhou (status diferente de 200 ou sem resposta no tempo limite) em **2
  verificações seguidas**. O período começa na primeira falha e termina na primeira verificação bem-sucedida.
- A fonte é o relatório mensal do serviço de monitoramento. O gestor de TI leva o número ao comitê junto com o T-03
  (`05` §8).
- Janela de manutenção avisada (`05` §4) não conta como indisponibilidade.

## 4. Log de requisições

Cada requisição gera **uma linha** no log da API (logger `app.requisicoes`):

```text
2026-11-25T17:05:41 [INFO] app.requisicoes: req id=124ef47f... metodo=GET rota=/rh/candidatos/{candidato_id} status=200 ms=30
```

| Campo | O que é |
|---|---|
| `id` | Id da requisição; também volta ao cliente no cabeçalho `X-Request-ID`. Um id recebido do proxy só é reaproveitado se tiver 8 a 64 letras, números ou hífens |
| `rota` | **Modelo** da rota, com os parâmetros no lugar dos valores; `-` quando nenhuma rota existe (404) |
| `status`, `ms` | Status HTTP e duração |

**Fica fora do log, de propósito** (minimização, LGPD art. 6º III):
- o caminho real (ids de candidatos e de usuários) e a query string;
- o IP;
- o corpo, os cabeçalhos e os cookies.

O IP de eventos que precisam dele (login, leitura de currículo, alterações) já está na **trilha de auditoria**, com
acesso restrito ao gestor e retenção de 24 meses (`aud-2`..`aud-4`).

Outras regras:
- O access log do uvicorn fica desligado (nível WARNING em `app/main.py`), porque ele grava IP e caminho completo.
- `/health` e `/health/pronto` com sucesso **não** geram linha, para o monitor não encher o log. Falhas geram.
- **Erro não tratado**: a linha `erro id=... tipo=<NomeDaExceção> em=<arquivo>:<linha>:<função>` diz onde o erro
  aconteceu, mas não traz a mensagem, que pode citar valores. O usuário recebe `500 {"detail": "Erro interno...", "request_id": "..."}` e informa esse código no chamado.
  A TI acha a linha pelo id.
- **Erro de SQL**: o engine usa `hide_parameters=True`, que tira os parâmetros da consulta da mensagem. **Limite**:
  a mensagem do próprio Postgres (por exemplo, `DETAIL: Key (email)=(...)`) continua na exceção. Por isso nenhum log
  deve registrar a mensagem de erro de banco.
- **Regra para todo log da aplicação** (correção do A-25): erro é registrado com `descrever_erro(exc)`
  (`app/observabilidade.py`), que dá o tipo e o `arquivo:linha:função`, nunca a mensagem. É proibido usar
  `logger.exception`, `exc_info=` e passar a exceção crua. Também é proibido registrar e-mail, nome ou texto de
  arquivo enviado. A guarda `backend/tests/test_logs_sem_dados.py` quebra o teste se a regra for violada.

## 5. Onde ver os logs

| Ambiente | Onde | Retenção |
|---|---|---|
| Produção (API) | Painel do Render → serviço `construcao-civil-api` → Logs | Curta no plano gratuito: salvar no primeiro dia em caso de incidente (`lgpd/07` §5.5) |
| Produção (frontend) | Painel da Vercel → projeto → Logs | Curta no plano gratuito |
| Local | Saída do `uvicorn` / `docker compose logs backend` | — |

## 6. Quando o monitor alerta

1. Abrir chamado `incidente` na Central de Serviços. A prioridade segue a matriz do `05` §5.1: sistema todo fora em
   horário comercial é **crítica**.
2. Ver qual parte caiu:
   - se `/health` responde e `/health/pronto` não, o problema está no banco (painel do Neon);
   - se nenhum dos dois responde, está na API (painel do Render: deploy recente? cota esgotada?).
3. Procurar no log as linhas `status=5xx` e `erro id=` do período.
4. Se houver qualquer indício de dado pessoal afetado, seguir `docs/governanca/lgpd/07-resposta-incidentes-dados.md`.
5. Ao resolver, registrar a causa no chamado e, se repetir, levar ao comitê.

## IP do cliente atrás do proxy (A-28)

Configuração no Render (`render.yaml`): `IP_CABECALHO_CLIENTE=true-client-ip` e `IP_PROXIES_CONFIAVEIS=10.0.0.0/8`.
O cabeçalho só é aceito quando a conexão vem dessa rede; fora dela, vale o IP da conexão. Valor inválido em
`IP_PROXIES_CONFIAVEIS` impede a API de subir.

**Conferência depois de cada deploy que mude a hospedagem** (o Render não documenta o cabeçalho oficialmente):
1. Entrar como gestor e abrir `/auditoria`.
2. No registro do próprio login, conferir que o IP é o da sua conexão (o que um site de "qual é meu IP" mostra), e
   não um endereço `10.x.x.x`.
3. Se aparecer `10.x.x.x`, o cabeçalho não está chegando: abrir um chamado de prioridade alta (o limite do canal do
   titular fica global) e avaliar `cf-connecting-ip` em `IP_CABECALHO_CLIENTE`. A API também avisa no log, uma vez
   por processo: "Proxy confiável sem ... válido".
4. **Conferir que um valor forjado é descartado** (a segurança depende de a Cloudflare sobrescrever o cabeçalho):
   ```bash
   curl -s -o /dev/null -w "%{http_code}\n" -H "True-Client-IP: 203.0.113.250" \
     -H "Content-Type: application/json" -d '{"email":"nao.existe@example.com","senha":"x"}' \
     https://<api>/auth/login
   ```
   Em `/auditoria`, o `login_falhou` desse teste **não pode** ter o IP `203.0.113.250`. Se tiver, o cabeçalho é
   forjável: deixar `IP_CABECALHO_CLIENTE` vazio no Render (volta ao IP do proxy, que é errado mas não é forjável),
   repetir o teste com `cf-connecting-ip` e reabrir o A-28.

Premissa: `IP_PROXIES_CONFIAVEIS=10.0.0.0/8` cobre a rede privada do Render inteira, inclusive outros serviços da
mesma conta. Hoje o backend é o único serviço nela; se outro serviço for criado, restringir a faixa à do proxy.

Nunca usar `X-Forwarded-For` aqui: o proxy do Render acrescenta ao valor enviado pelo cliente sem limpá-lo, e o
primeiro item pode ser forjado.

## Sessão em cookie entre sites (A-20)

O frontend (`vercel.app`) e a API (`onrender.com`) são sites diferentes: o cookie `sessao` é de terceiro, com
`Secure; SameSite=None; Partitioned` (CHIPS, suportado desde dez/2025 nos navegadores atuais).

**Conferência depois do 1º deploy**, em Chrome, Firefox e Safari:
1. Entrar no sistema e recarregar a página: deve continuar logado.
2. Nas ferramentas do navegador (Application/Storage → Cookies), o cookie `sessao` do domínio da API aparece como
   `HttpOnly`, `Secure` e particionado; no console, `document.cookie` **não** mostra o token, e o `localStorage`
   está vazio.
3. Sair: o próximo acesso a uma página protegida leva ao login.

Se um navegador não mantiver a sessão (bloqueio de cookie de terceiro sem suporte a `Partitioned`), o caminho é
servir frontend e API no **mesmo site** (domínio próprio, `app.` e `api.`) e definir
`COOKIE_SESSAO_ENTRE_SITES=false`. Não usar rewrite do Vercel para a API: o Render passaria a ver o IP do Vercel,
desfazendo o A-28.

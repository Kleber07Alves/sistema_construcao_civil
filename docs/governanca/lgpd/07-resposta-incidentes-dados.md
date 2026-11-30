# LGPD 07 — Plano de Resposta a Incidentes com Dados Pessoais

**Sistema de Gestão para Construção Civil** · Programa de Privacidade
Disciplina: Gestão e Governança de TI (ITI-020) — FATEC Carapicuíba, ADS
Versão 1.0 · 25/11/2026 · LGPD arts. 46, 48 e 50 · Res. CD/ANPD nº 15/2024 (comunicação de incidente) · ISO/IEC 27002:2022 5.24–5.28 · COBIT DSS02, DSS05, APO12
Achado: A-19 · Riscos: R-06 (incidente sem resposta no prazo), R-02 (acesso indevido), R-08 (perda de dados) · Base: `06-politica-seguranca.md`

> **Cenário simulado.** O sistema usa **só dados fictícios** (D-11). Os prazos legais vêm da Res. CD/ANPD nº 15/2024,
> conferidos em fontes públicas em 25/11/2026. **Antes do primeiro uso real, o encarregado confere a redação literal
> no Diário Oficial** (publicação de 26/04/2024), em especial os critérios de risco relevante do art. 5º.

---

## 1. Objetivo e alcance

Este plano diz o que fazer quando há **suspeita ou confirmação de incidente de segurança com dados pessoais**:
- acesso não autorizado;
- vazamento;
- alteração ou destruição indevida;
- perda de disponibilidade.

Ele vale para os dados de todas as operações do inventário (`02-inventario-dados.md`), no sistema e nos provedores
(Render, Vercel, Neon).

Um incidente **sem** dado pessoal (por exemplo, a API fora do ar sem perda de dados) segue só o fluxo de incidente da
Central de Serviços (`svc-1`). Se surgir indício de dado pessoal afetado, passa a seguir este plano.

## 2. Papéis

| Papel | Quem (cenário) | Responsabilidade |
|---|---|---|
| **Coordenador do incidente** | Encarregado (sócio-gestor, D-08) | Declara o incidente, decide a comunicação à ANPD e aos titulares, assina as comunicações |
| **Responsável técnico** | Gestor de TI (equipe contratada, operador) | Contém, investiga, preserva evidências, restaura, corrige a causa |
| **Diretoria** | Sócios da construtora (controlador) | Aprova comunicação externa e gastos; é informada de toda decisão |
| **Quem detecta** | Qualquer usuário, provedor ou titular | Reporta na hora (§4) e não tenta investigar sozinho |

Como a equipe de TI atua como **operadora**, ela deve avisar o controlador **sem demora** sobre qualquer incidente que
perceber. A comunicação à ANPD é dever do **controlador**.

## 3. Prazos

| Marco | Prazo | Base |
|---|---|---|
| Reportar a suspeita ao responsável técnico e ao encarregado | Imediato (até 1 hora depois de perceber) | Meta interna |
| Conter (parar o vazamento ou o acesso) | Assim que possível; chamado `incidente` **crítico**, SLA 8 h (`05` §5.2) | Meta interna |
| Avaliar se há risco ou dano relevante (§6) | Em até 1 dia útil da confirmação de que há dado pessoal afetado | Meta interna (deixa folga para o prazo legal) |
| **Comunicar a ANPD** (se houver risco ou dano relevante) | **3 dias úteis** desde que o controlador soube que o incidente afetou dados pessoais | Res. 15/2024, art. 6º |
| **Comunicar os titulares afetados** | **3 dias úteis**, no mesmo critério | Res. 15/2024, art. 9º |
| Complementar a comunicação à ANPD | Até 20 dias úteis da comunicação inicial, de forma justificada | Res. 15/2024, art. 6º |
| **Registrar** o incidente, comunicado ou não | Na abertura; guarda por **no mínimo 5 anos** | Res. 15/2024, art. 10 |

O regulamento conta os prazos **em dobro** para agentes de pequeno porte. Este plano **não usa a dobra**, porque o
módulo de RH foi enquadrado como tratamento de alto risco (D-08, mantido na D-10), e o alto risco tira o agente do
regime de pequeno porte.

## 4. Gatilhos: como um incidente chega

| Origem | Exemplo | Por onde entra |
|---|---|---|
| Usuário | "Vi dados de candidato que não deveria ver"; "recebi e-mail estranho pedindo a senha" | Chamado `incidente` na Central de Serviços (`/chamados`), prioridade **crítica**, sem dado pessoal na descrição |
| Trilha de auditoria | Muitos `visualizou_curriculo` de um usuário; `login_falhou` em sequência; ação fora do horário | Gestor revisando `/auditoria` (`aud-4`) ou o indicador **L-04** fora da meta no painel (`svc-5`) |
| Provedor | Aviso de incidente do Render, Vercel ou Neon | E-mail do provedor → responsável técnico abre o chamado |
| Titular | "Recebi um e-mail com o meu currículo de outra pessoa" | Página `/privacidade` (tipo "outro") ou e-mail de privacidade → atendente abre o chamado |
| Equipe de TI | Segredo publicado no repositório; dependência com falha grave | Responsável técnico abre o chamado |

A descrição do chamado leva **só o necessário para agir**: o que aconteceu, onde e quando. **Nunca** copiar
currículos, e-mails ou listas de titulares para o chamado; as evidências ficam no registro do incidente (§8), com
acesso restrito.

## 5. Fases da resposta

```mermaid
flowchart LR
    A[1. Detectar<br/>e reportar] --> B[2. Conter]
    B --> C[3. Avaliar<br/>dado pessoal? risco relevante?]
    C -->|sim| D[4. Comunicar<br/>ANPD e titulares<br/>3 dias úteis]
    C -->|não| E[Registrar a<br/>justificativa]
    D --> F[5. Erradicar<br/>e recuperar]
    E --> F
    F --> G[6. Lições aprendidas<br/>em até 10 dias úteis]
```

### 5.1 Detectar e reportar
1. Quem percebe abre o chamado `incidente` **crítico** e avisa o responsável técnico e o encarregado por telefone ou
   mensagem.
2. O encarregado anota a **data e a hora em que soube** de que dados pessoais foram afetados: é o início do prazo.

### 5.2 Conter
Ações disponíveis hoje, da mais leve para a mais forte:

| Situação | Ação | Como |
|---|---|---|
| Conta de usuário comprometida | Desativar o usuário | `DELETE /core/usuarios/{id}` (gestor; mantém o registro para a trilha) |
| Senha de usuário vazada | Trocar a senha e desativar até confirmar | `PUT /core/usuarios/{id}` |
| Sessões possivelmente roubadas (vários usuários) | **Trocar o `JWT_SECRET`** no painel do Render: invalida todas as sessões na hora e obriga todos a entrar de novo | Variável de ambiente do serviço `construcao-civil-api`; redeploy |
| Chave de provedor exposta (banco, SMTP, IA) | Revogar a chave no provedor e cadastrar outra | Painel do Neon, do SMTP ou do provedor de IA; variáveis do Render |
| Falha numa rota | Retirar a rota ou o módulo do ar até corrigir | Correção com teste e revisão independente, como em toda mudança; em último caso, suspender o serviço no Render |
| Ataque ao formulário público | Limite de 5 envios por IP por hora (`priv-8`); se não bastar, retirar a rota | — |

Antes de apagar ou alterar qualquer coisa, **preservar evidências** (§5.5).

### 5.3 Avaliar
Responder, nesta ordem, e registrar cada resposta:

1. **Há dado pessoal afetado?** Use o inventário (`02`) para saber quais dados existem em cada tabela. Se não houver,
   o fluxo segue como incidente comum.
2. **Quais titulares e quantos?** A trilha de auditoria (`/auditoria`, filtros por entidade, registro e usuário)
   mostra quem leu ou alterou o quê e quando. Ela guarda só nomes de campos, então o volume sai de lá e o
   conteúdo, do banco.
3. **Há risco ou dano relevante?** Critérios da §6.
4. **A situação está contida?**

### 5.4 Comunicar
Se houver risco ou dano relevante, comunicar a ANPD e os titulares (§7) no prazo. Se não houver, o registro guarda a
**justificativa** da decisão de não comunicar.

### 5.5 Preservar evidências
- Exportar os eventos da trilha do período (consulta em `/auditoria`; a exportação em arquivo está no Backlog do `aud-4`).
- Guardar os registros (logs) do Render e da Vercel do período: eles têm retenção curta no plano atual, então
  devem ser salvos **no primeiro dia**.
- Anotar horários, quem fez o quê e as decisões. Nada disso entra no chamado; fica no registro (§8).

### 5.6 Erradicar e recuperar
- Corrigir a causa (código, configuração, permissão) com o mesmo processo de mudança e revisão de toda rodada.
- Se houve perda ou alteração indevida de dados, restaurar pela **restauração para um momento anterior do Neon**,
  dentro da janela do plano. O procedimento testado de backup próprio é do passo `ops-2` (R-08).
- Confirmar que a contenção pode ser desfeita: reativar usuários e reabrir rotas.

### 5.7 Lições aprendidas
Em até 10 dias úteis depois de encerrado, uma reunião curta (encarregado, TI, diretoria):
- o que houve;
- por que os controles falharam;
- o que muda.

Cada ação vira item do Backlog com responsável e prazo. O resumo entra na pauta do comitê (`03-modelo-governanca.md`
§5.1), e a análise de riscos (`07`) é revisada.

## 6. Quando o risco ou dano é relevante

O art. 48 manda comunicar quando o incidente **pode acarretar risco ou dano relevante** aos titulares. A
Res. 15/2024 (art. 5º) considera relevante o incidente que puder **afetar significativamente interesses e direitos
fundamentais** dos titulares **e** envolver ao menos um destes critérios:
- dados sensíveis;
- dados de crianças, adolescentes ou idosos;
- dados financeiros;
- dados de autenticação;
- dados protegidos por sigilo;
- dados em larga escala.

Aplicação a este sistema (orientação; a decisão é do encarregado, caso a caso):

| Dado afetado | Exemplo | Tendência |
|---|---|---|
| Currículo, resumo e score de candidato | Acesso indevido ao texto do currículo | **Comunicar**: afeta o acesso a emprego (direito fundamental). O currículo pode conter dado sensível que escapou do mascaramento (`priv-3`, resíduo conhecido) |
| Senha (hash) de usuários ou o `JWT_SECRET` | Vazamento do banco ou da variável | **Comunicar**: dado de autenticação |
| E-mail e nome de usuários | Lista de funcionários exposta | Avaliar volume e uso (phishing); em geral comunicar os titulares |
| Pedido do titular (`solicitacoes_titular`) | Mensagem do pedido exposta | Avaliar o conteúdo: a mensagem é texto livre e pode ter dado sensível |
| Contato de fornecedor | Nome ou e-mail comercial exposto | Em geral não relevante; registrar a justificativa |
| Indisponibilidade sem perda | API fora do ar algumas horas | Não relevante; registrar |
| Qualquer dado, com dados **fictícios** (D-11) | Teste ou demonstração | Não há titular real; registrar como exercício |

## 7. Comunicação

### 7.1 À ANPD
Feita pelo encarregado, em nome do controlador, pelo **formulário de comunicação de incidente no site da ANPD**
(peticionamento eletrônico). Conteúdo mínimo (art. 48, § 1º):
- descrição da natureza dos dados afetados;
- titulares envolvidos;
- medidas técnicas e de segurança usadas;
- riscos;
- motivos da demora, se houver;
- medidas tomadas ou previstas.

Se ainda faltar informação no prazo, comunicar o que se sabe e **complementar** depois (até 20 dias úteis).

### 7.2 Aos titulares
Por e-mail, ao endereço cadastrado de cada titular afetado, em linguagem simples, com:
- o que aconteceu e quando;
- quais dados;
- o que a construtora fez;
- o que a pessoa pode fazer;
- o contato do encarregado.

Se não houver como falar com cada um, a comunicação pode ser pública (por exemplo, aviso na página `/privacidade`),
como o regulamento admite.

### 7.3 Modelos

**Aos titulares**
> Assunto: Aviso sobre incidente de segurança com os seus dados
>
> Olá, [nome]. Em [data], identificamos [descrição simples: por exemplo, "que uma pessoa sem autorização acessou
> currículos enviados para as nossas vagas"]. Entre os dados afetados estão [dados]. Já [medidas: "bloqueamos o
> acesso e trocamos as credenciais"]. Recomendamos [o que fazer: "desconfiar de mensagens que peçam dados em nome da
> construtora"]. Comunicamos o caso à Autoridade Nacional de Proteção de Dados. Dúvidas:
> privacidade@construtora.test ou a página /privacidade.

**Interna (diretoria)**
> Incidente [número do chamado] — [data/hora da ciência]. Situação: [contido/em contenção]. Dados pessoais:
> [sim/não; quais]. Titulares: [quantidade]. Risco relevante: [sim/não/em avaliação]. Prazo ANPD: [data-limite].
> Próxima decisão: [o quê, quem, quando].

## 8. Registro de incidentes

**Todo** incidente com dado pessoal é registrado, **comunicado ou não** (Res. 15/2024, art. 10), e o registro é
guardado por **no mínimo 5 anos**. O registro fica em planilha ou documento do encarregado, fora do sistema, com acesso
só do encarregado e da diretoria. Campos mínimos:

| Campo | Conteúdo |
|---|---|
| Número | O do chamado `incidente` (`CH-AAAA-NNNNNN`) |
| Ciência | Data e hora em que o controlador soube que havia dado pessoal afetado |
| Descrição | Circunstâncias gerais, causa (quando conhecida) |
| Dados e titulares | Categorias de dados, categorias e quantidade de titulares |
| Avaliação de risco | Relevante ou não, com a **justificativa** (§6) |
| Comunicações | Datas e protocolos à ANPD e aos titulares, ou o motivo de não comunicar |
| Medidas | Contenção, correção e prevenção, com datas |
| Lições | Resumo da reunião (§5.7) e itens do Backlog gerados |

O chamado na Central de Serviços é só o **acompanhamento operacional**: tem SLA e é expurgado em 24 meses, por
isso não substitui o registro.

## 9. Indicador e exercício

- **L-06** (incidentes comunicados no prazo ÷ incidentes comunicáveis; meta 100%) passa a ser medido a partir deste
  plano. É indicador **manual**, apresentado no comitê (`02-bsc.md` §7).
- **Exercício anual**: simular um incidente (por exemplo, "conta de RH comprometida" com dados fictícios). Medir o
  tempo de cada fase e corrigir o plano. O primeiro exercício entra no Backlog.

## 10. Limitações conhecidas e aprovação

- **Dados fictícios** até a mudança para o Brasil (D-11). O plano vale como desenho; nenhum incidente real é
  possível hoje.
- O IP registrado na trilha é o do proxy do Render até o ajuste do `start.sh` (Backlog do `aud-2`). Isso limita a
  investigação de origem.
- Não há exportação da trilha em arquivo nem alerta automático de anomalia (L-04 é revisado no painel). Ambos estão
  no Backlog.
- A retenção de logs do Render e da Vercel no plano gratuito é curta: preservar no primeiro dia (§5.5).
- Backup próprio e restauração testada ainda dependem do `ops-2`.

| Aprovação | Nome | Data |
|---|---|---|
| Encarregado | [nome do sócio-gestor] | [pendente] |
| Controlador | [razão social] | [pendente] |

## Anexo — Rastreabilidade

| Exigência | Onde está atendida |
|---|---|
| Comunicar ANPD e titulares em caso de risco ou dano relevante (art. 48; Res. 15/2024, arts. 5º, 6º e 9º) | §3, §6, §7 |
| Conteúdo mínimo da comunicação (art. 48, § 1º) | §7.1 |
| Registro de todo incidente por 5 anos (Res. 15/2024, art. 10) | §8 |
| Dever do operador de avisar o controlador | §2 |
| Gestão de incidentes (ISO 27002 5.24–5.28) | §4–§5 (planejar, avaliar, responder, aprender, coletar evidências) |
| Incidentes e requisições (COBIT DSS02) | Chamado `incidente` crítico, §4–§5 |
| Boas práticas e governança (art. 50) | §9 (indicador e exercício) |

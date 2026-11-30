# LGPD 01 — Papéis e Escopo do Tratamento de Dados Pessoais

**Sistema de Gestão para Construção Civil** · Programa de Privacidade
Disciplina: Gestão e Governança de TI (ITI-020) — FATEC Carapicuíba, ADS
Versão 1.0 · 24/11/2026 · Achados relacionados: A-17, A-19 (ver `../09-relatorio-auditoria.md`)

> **Cenário simulado.** A construtora não participa diretamente da disciplina. Os dados da empresa (porte,
> faturamento, número de candidatos) são **premissas** explícitas, marcadas como tal neste documento.

---

## 1. Objetivo

Definir **quem decide, quem executa e quem responde** pelo tratamento de dados pessoais no sistema; delimitar o
**escopo** do programa de privacidade; e avaliar o **enquadramento da construtora** perante a ANPD (porte e risco).
Os demais documentos do programa partem deste: inventário de dados (`02`), RIPD (`03`), política de privacidade
(`04`), retenção (`05`), atendimento ao titular (`06`), incidentes (`07`) e transferência internacional (`08`).

## 2. Escopo

### 2.1 Dentro do escopo

| Elemento | Descrição |
|---|---|
| Sistema | API FastAPI, frontend Next.js, banco PostgreSQL, jobs agendados (APScheduler) e envio de alertas por e-mail (SMTP, quando configurado) |
| Ambientes | Produção (Vercel, Render, Neon) e desenvolvimento local (Docker); o ambiente de testes usa apenas dados fictícios |
| Processos de negócio | **Recrutamento e seleção** (módulo RH), **gestão de acesso** ao sistema (usuários e perfis), **compras e logística** (contato de fornecedores) |
| Artefatos derivados | Logs da aplicação e da hospedagem, futuros logs de auditoria, backups do banco |

### 2.2 Titulares de dados

| Titular | Relação com a construtora | Usa o sistema? | Dados (resumo) |
|---|---|---|---|
| **Candidato** | Pessoa externa que se candidata a uma vaga | **Não** | nome, e-mail, cargo, experiência, habilidades, texto do currículo, resumo, pontuação no ranking |
| **Usuário** | Funcionário da construtora (gestor, operador, RH) | Sim | nome, e-mail, hash de senha, perfil, situação (ativo); IP e horário de acesso nos logs |
| **Contato de fornecedor** | Representante de empresa fornecedora (pode ser pessoa física) | Não | nome e telefone/e-mail no campo `contato` |

O detalhamento por campo, finalidade e base legal fica no inventário (`02-inventario-dados.md`).

### 2.3 Fora do escopo

- Documentos em papel, planilhas e conversas por aplicativo de mensagens fora do sistema (premissa: a construtora
  passará a centralizar o recrutamento no sistema).
- Folha de pagamento, saúde ocupacional e demais dados de RH pós-contratação (não tratados pelo sistema).
- Código-fonte no GitHub: não contém dados pessoais reais (o seed usa dados fictícios).

## 3. Agentes de tratamento e responsabilidades

| Papel (LGPD) | Quem | Fundamento | Responsabilidades no sistema |
|---|---|---|---|
| **Controlador** | Construtora (empresa familiar de Belo Horizonte) | art. 5º VI | Decide finalidades e meios: abrir vagas, aceitar currículos, definir quem acessa e por quanto tempo os dados ficam guardados. Aprova este programa, o RIPD e a política de privacidade. Responde ao titular e à ANPD (arts. 18 e 42) |
| **Operador** | Equipe de TI do projeto (Kleber Kauã, Gustavo Borges, Kevin Torquato, Amanda Ribeiro) | art. 5º VII; art. 39 | Desenvolve, opera e mantém o sistema **seguindo as instruções do controlador**. Implementa medidas de segurança (art. 46), mantém o registro das operações (art. 37), comunica incidentes ao controlador e não usa os dados para finalidade própria |
| **Suboperador** | Render Inc. — hospedagem da API | contrato de serviço | Processa requisições com dados pessoais em servidores nos **EUA** (`region: oregon`) |
| **Suboperador** | Vercel Inc. — hospedagem do frontend | contrato de serviço | Entrega a interface; registra IP e metadados de acesso; a camada de borda lê o cookie de sessão |
| **Suboperador** | Neon Inc. — banco PostgreSQL | contrato de serviço | Armazena todos os dados pessoais e os backups automáticos (região **a confirmar**) |
| **Suboperador (condicional)** | Provedor SMTP | contrato de serviço | Só se o envio real de e-mail for configurado; hoje os alertas não contêm dados de candidatos |
| **Não contratado** | Provedor de LLM (Anthropic/OpenAI) | — | Configuração existe no código, mas **não é usada**; uso futuro depende do RIPD (`03`), da avaliação de transferência (`08`) e de nova decisão do controlador |
| **Titular** | Candidatos, usuários, contatos | art. 5º V | Exerce os direitos do art. 18 pelo canal da seção 5 |
| **Autoridade** | ANPD | art. 5º XIX | Fiscaliza; recebe comunicação de incidentes (art. 48) |

**Observações**
- A equipe é **operadora**, e não parte do controlador, porque no cenário presta serviço de TI à construtora, como
  uma empresa contratada. Se os integrantes fossem funcionários da construtora, atuariam em nome do controlador.
- Os contratos padrão dos suboperadores (termos de serviço e DPA de cada fornecedor) devem ser verificados no passo
  `lgpd-8`. O operador só pode subcontratar com conhecimento do controlador.

```mermaid
flowchart LR
    T[Titulares<br/>candidatos · usuários · contatos] -- dados --> C[Controlador<br/>construtora]
    C -- instruções --> O[Operador<br/>equipe de TI]
    O --> R[Render · EUA]
    O --> V[Vercel]
    O --> N[Neon · região a confirmar]
    T -. direitos art. 18 .-> K[Canal do titular]
    K --> C
    C -. incidentes art. 48 .-> A[ANPD]
```

## 4. Enquadramento perante a ANPD

### 4.1 Agente de pequeno porte

A Resolução CD/ANPD nº 2/2022 (art. 2º) considera agentes de pequeno porte, entre outros, as **microempresas e
empresas de pequeno porte** nos termos da LC 123/2006.

- **Premissa P-01**: a construtora é empresa familiar com faturamento dentro do limite de EPP da LC 123/2006 e não
  pertence a grupo econômico que ultrapasse esse limite (art. 3º, II e III).

Se valer apenas o porte, a construtora teria o **regime diferenciado**:
- dispensa de indicar encarregado, desde que mantenha um **canal de comunicação** com o titular (art. 11, § 1º);
- registro das operações simplificado (art. 9º);
- política simplificada de segurança (art. 13);
- **prazos em dobro** para atender titulares e comunicar incidentes (art. 14).

### 4.2 Avaliação de tratamento de alto risco

O regime diferenciado **não se aplica** a quem realiza tratamento de alto risco (art. 3º, I). Alto risco exige, ao
mesmo tempo, **um critério geral e um critério específico** (art. 4º).

| Critério (art. 4º) | Avaliação no sistema | Atende? |
|---|---|---|
| Geral — larga escala | Premissa P-02: dezenas a poucas centenas de candidatos por ano, uma cidade | Não |
| Geral — afetar significativamente interesses e direitos fundamentais | O ranking influencia o acesso a **emprego** | **Sim** |
| Específico — tecnologias emergentes ou inovadoras | Extração por NLP (spaCy) e pontuação por regras; tecnologia consolidada | Discutível |
| Específico — vigilância de zonas acessíveis ao público | Não há | Não |
| Específico — decisões **unicamente** automatizadas, inclusive de perfil | **Hoje**, o ranking ordena e destaca candidatos sem revisão humana registrada (A-16) | **Sim, hoje** |
| Específico — dados sensíveis, de crianças, adolescentes ou idosos | **Hoje**, o currículo é salvo sem filtro e pode conter dados sensíveis (A-15) | **Possível, hoje** |

**Conclusão**
1. **Situação atual**: o tratamento do módulo de RH **provavelmente é de alto risco**. Há um critério geral (impacto
   no acesso a emprego) e pelo menos um específico (decisão automatizada sem revisão humana). Nessa condição, a
   construtora **não pode contar com o regime diferenciado**: precisa indicar encarregado e seguir os prazos normais.
2. **Situação planejada**: depois dos passos `priv-7` (decisão humana obrigatória e registrada, de modo que a decisão
   deixa de ser "unicamente" automatizada) e `priv-3` (não guardar dados sensíveis), nenhum critério específico
   permanece atendido. O tratamento deixa de ser de alto risco, e o regime de pequeno porte volta a ser aplicável.
3. **Recomendação ao controlador**: **indicar um encarregado de forma voluntária**, mesmo depois das correções. A
   própria Resolução trata essa indicação como boa prática de governança (art. 11, § 2º). O custo é baixo, porque pode
   ser um sócio ou o gestor administrativo, e elimina a incerteza do item 1. A ANPD também pode exigir obrigações
   dispensadas conforme o risco (art. 16).
4. Mesmo com o regime diferenciado, o **RIPD do módulo de RH (`03`) será elaborado**, porque o tratamento envolve
   decisão automatizada sobre pessoas.
5. O enquadramento deve ser comprovável à ANPD em até 15 dias, se solicitado (art. 5º). A documentação deste programa
   serve de evidência.

## 5. Encarregado e canal do titular

| Item | Definição proposta |
|---|---|
| Encarregado | **Sócio-gestor da construtora**, indicado voluntariamente (recomendação 4.2.3), com apoio técnico do operador |
| Canal do titular | Página pública `/privacidade` **implementada** (`priv-8`, 25/11/2026): resumo da política, aviso de coleta e formulário; cada pedido recebe protocolo `LGPD-AAAA-NNNNNN` e prazo de 15 dias. E-mail dedicado: `privacidade@construtora.test` (fictício neste cenário). A página só fica acessível ao público depois do deploy |
| Divulgação | Identidade e contato do encarregado na política de privacidade (`04`), conforme art. 41, § 1º |
| Prazo de resposta | Até 15 dias para declaração completa (art. 19, II). Se o regime diferenciado for aplicável, o prazo é dobrado (art. 14); **adota-se o prazo simples como meta interna** |
| Registro | Cada solicitação vira um chamado do tipo `lgpd` na Central de Serviços (**implementado**, `svc-1`, 25/11/2026), com o prazo legal de 15 dias e trilha de auditoria; o chamado não guarda dados do titular, só o protocolo |

## 6. Responsabilidades por atividade (resumo)

R = executa · A = aprova/responde · C = consultado · I = informado. A matriz completa fica em `../03-modelo-governanca.md` (passo `gov-2`).

| Atividade | Controlador | Encarregado | Operador (TI) | RH / Gestor (usuários) |
|---|---|---|---|---|
| Definir finalidades e bases legais | A | C | C | I |
| Manter o inventário de dados (ROPA) | A | C | R | C |
| Elaborar e aprovar o RIPD | A | R | R | C |
| Atender solicitações de titulares | A | R | C (extrai os dados) | C |
| Aplicar retenção e anonimização | A | I | R (job automático) | I |
| Revisar decisão do ranking | I | I | — | R/A (rh e gestor) |
| Responder a incidentes | A (comunica a ANPD) | R | R (contenção técnica) | I |
| Contratar ou trocar suboperadores | A | C | R | — |

## 7. Premissas e pendências

| ID | Premissa ou pendência | Tratada em |
|---|---|---|
| P-01 | Construtora com faturamento de EPP, fora de grupo econômico acima do limite | este documento |
| P-02 | Volume de candidatos de pequena escala (dezenas a centenas por ano) | `02-inventario-dados.md` |
| P-03 | A equipe atua como operadora contratada | este documento |
| Pend-01 | Confirmar a região do banco no Neon e o DPA de cada suboperador — **DPAs avaliados** em 25/11/2026 (`08` §4); a região do Neon e o plano da Vercel dependem do console de produção (ação do controlador, `08` §8) | `08-transferencia-internacional.md` |
| ~~Pend-02~~ | Indicação voluntária de encarregado e tratamento do RH como alto risco até `priv-7`/`priv-3` — **aprovada** em 24/11/2026 (decisão D-08) | — |
| Pend-05 | Revisão do alto risco do RH depois do `priv-3` e do `priv-7` — **mantido** em 25/11/2026 (decisão D-10); rever quando houver tela de registro da decisão, política de privacidade (`lgpd-4`) e R-04/R-21 fora das faixas alta e média | Comitê |

## Referências

- BRASIL. *Lei nº 13.709/2018 (LGPD)*: arts. 5º, 18, 19, 37, 39, 41, 42, 46, 48.
- ANPD. *Resolução CD/ANPD nº 2, de 27 de janeiro de 2022*: regulamento para agentes de tratamento de pequeno porte (texto consolidado no gov.br, com alteração da Res. CD/ANPD nº 15/2024): arts. 2º, 3º, 4º, 5º, 9º, 11, 13, 14 e 16.
- ANPD. *Resolução CD/ANPD nº 15, de abril de 2024*: regulamento de comunicação de incidente de segurança.
- ISACA. *COBIT 2019*: objetivos APO01 (estrutura de gestão de TI) e MEA03 (conformidade com requisitos externos).

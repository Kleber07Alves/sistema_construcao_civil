# Roteiro da Apresentação Final

**Sistema de Gestão para Construção Civil** · Gestão e Governança de TI (ITI-020) · FATEC Carapicuíba, ADS
Equipe: Kleber Kauã, Gustavo Borges, Kevin Torquato e Amanda Ribeiro · Versão 1.0 · 25/11/2026 · Passo `gov-12`

**Duração**: 15 minutos + 5 de perguntas · **12 slides** · base: `13-relatorio-final.md`.

| Bloco | Slides | Tempo |
|---|---|---|
| Problema e diagnóstico | 1–4 | 4 min |
| O que fizemos | 5–8 | 6 min |
| Resultados e próximos passos | 9–12 | 5 min |

---

### Slide 1 — Título
- **Mensagem**: governança de TI aplicada a um sistema real, em que cada documento gerou uma melhoria no código.
- **Conteúdo**: nome do sistema, disciplina, equipe.
- **Fala** (20 s): "Pegamos o MVP de Engenharia de Software III e atuamos como a área de TI da construtora."

### Slide 2 — O negócio e o sistema
- **Mensagem**: o sistema resolve dois problemas reais: atraso de material e falta de mão de obra.
- **Conteúdo**: os dois módulos (Logística com alertas; RH com ranking); a pilha (FastAPI, Next.js, PostgreSQL); o
  cenário simulado (D-03).
- **Visual**: diagrama de arquitetura (`11` §2).
- **Fala** (40 s): funciona, mas foi feito para funcionar, não para ser governado.

### Slide 3 — Diagnóstico: auditoria inicial
- **Mensagem**: nível de controle **inicial**.
- **Conteúdo**: 20 achados (1 crítico, 9 altos); os três piores: senha demo em produção (A-01), nenhuma trilha
  (A-04), currículos sem controle (A-02, A-14..A-19).
- **Visual**: tabela de severidade (`09` §6).
- **Fala** (60 s): "Não dava para colocar dado real de candidato aqui."

### Slide 4 — Diagnóstico: COBIT as-is e riscos
- **Mensagem**: capacidade média de **0,50**; 6 riscos altos.
- **Conteúdo**: 16 objetivos selecionados pelos fatores de desenho; DSS e MEA zerados.
- **Visual**: gráfico de barras por domínio (`04` §4.1); mapa de calor inerente (`07`).
- **Fala** (60 s): a meta foi definida como moderada (2,19) de propósito, porque a TI é de suporte e a empresa é
  pequena.

### Slide 5 — Direção: PETI, BSC e modelo de governança
- **Mensagem**: primeiro alinhar, depois controlar.
- **Conteúdo**: cascata ON → OTI (`01`); 26 indicadores com perspectiva de conformidade (`02`); comitê, RACI e três
  linhas (`03`); RBAC derivado da RACI.
- **Fala** (90 s): mostrar uma linha da cascata, de ON-03 (LGPD) até OTI-04 (titular no prazo) e o indicador L-01.

### Slide 6 — Controles: segurança e LGPD
- **Mensagem**: a LGPD como eixo transversal puxou a segurança junto.
- **Conteúdo**:
  - política ISO 27002, com 13 controles implementados e 12 parciais;
  - programa LGPD com 8 documentos;
  - no código: minimização, mascaramento, retenção automática, direitos do titular, decisão humana, canal
    `/privacidade`.
- **Visual**: antes e depois da resposta do ranking (currículo completo → id, nome, cargo, experiência).
- **Fala** (90 s): o ranking virou apoio à decisão, e a decisão é de uma pessoa, com justificativa (art. 20).

### Slide 7 — Serviços, auditoria e operação
- **Mensagem**: ITIL e COBIT viraram telas e jobs.
- **Conteúdo**:
  - Central de Serviços com SLA e aviso de violação;
  - trilha de auditoria com consulta pelo gestor;
  - Painel de Governança com 15 indicadores;
  - `/health/pronto`, backup criptografado com restauração testada, plano de continuidade.
- **Visual**: capturas de `/governanca`, `/chamados` e `/auditoria`.
- **Fala** (90 s): demonstração rápida ou capturas.

### Slide 8 — Processo: como mudamos sem quebrar
- **Mensagem**: toda mudança com teste, revisão independente e registro.
- **Conteúdo**:
  - 54 rodadas registradas;
  - testes de 45 para **711 + 98**;
  - revisão independente em toda rodada com código;
  - CI com 4 checks, template de PR com P1–P9, CHANGELOG, processo de mudança (`12`).
- **Exemplo**: a revisão pegou dois erros de CI que só apareceriam no runner Linux.
- **Fala** (60 s).

### Slide 9 — Resultados
- **Mensagem**: a capacidade média mais que triplicou: de 0,50 para **1,81**.
- **Conteúdo**:
  - 10 de 16 objetivos na meta, e o APO14 em nível 3;
  - riscos altos de 6 para **0**;
  - achados: **14 resolvidos**, 8 parciais, 1 risco aceito, 3 pendentes (reauditoria independente).
- **Visual**: barras base × final × meta (`04` §8.1).
- **Fala** (60 s).

### Slide 10 — Custos
- **Mensagem**: pessoas são cerca de 90% do custo; levar os dados ao Brasil custa cerca de R$ 1,1 mil por ano em
  hospedagem.
- **Conteúdo**: TCO A, B e C (R$ 40,6 mil, R$ 44,6 mil, R$ 54,5 mil); F-02 de 0,56%; orçamento recomendado = B.
- **Fala** (45 s).

### Slide 11 — O que falta e por quê
- **Mensagem**: o desenho está pronto; falta pôr em operação.
- **Conteúdo**:
  - os 4 pré-requisitos para dados reais: corrigir o A-21/A-27 e ligar o CI; deploy com desativação das contas
    demo; proxy (A-28); dados no Brasil (D-11);
  - aprovações e a primeira reunião do comitê.
- **Fala** (45 s): ser honesto: documento sem prática não conta como maturidade, e foi assim que avaliamos.

### Slide 12 — Lições e encerramento
- **Mensagem**: governança é um ciclo: diagnosticar, dirigir, controlar, verificar.
- **Conteúdo**: as 5 lições do `13` §7. Agradecimento e perguntas.
- **Fala** (30 s).

---

## Perguntas prováveis

| Pergunta | Resposta curta | Onde está |
|---|---|---|
| Por que a meta COBIT é só 2,19? | A TI é de suporte numa empresa pequena; nível 3 só onde há automação que padroniza | `04` §5 |
| Por que 6 objetivos não atingiram a meta? | Dependem de reunião, aprovação ou deploy; a regra impede contar documento como prática | `04` §8.2 |
| Os dados de candidatos estão seguros? | O desenho sim; dados reais só depois dos pré-requisitos e da migração para o Brasil (D-11) | `09` §11.5 |
| Quanto custa? | Cerca de R$ 44,6 mil no 1º ano no cenário B, 0,56% do faturamento premissa | `10` §7 |
| Quem garantiu a qualidade das correções? | Revisão independente em cada rodada e reauditoria por verificador que não implementou | `09` §11 |
| Por que não usar IA para resumir currículos? | Exige RIPD aprovado e decisão; hoje é vedado (D-05) | `lgpd/03`, Decisões |

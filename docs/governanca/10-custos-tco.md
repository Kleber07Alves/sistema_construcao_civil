# Custos de TI e TCO (Custo Total de Propriedade)

**Sistema de Gestão para Construção Civil**
Disciplina: Gestão e Governança de TI (ITI-020) — FATEC Carapicuíba, ADS
Equipe: Kleber Kauã, Gustavo Borges, Kevin Torquato e Amanda Ribeiro
Versão 1.0 · 25/11/2026 · COBIT APO06 (orçamento e custos), APO05 (portfólio), EDM02 (entrega de benefícios) ·
Indicadores F-02 e T-02 (`02-bsc.md`) · Risco R-18 · Decisão D-11 · Base: `01-peti.md` §9, `11-infra-continuidade.md`

> **Cenário simulado.** Horas, valores-hora e faturamento são **premissas** (§2), a validar com a diretoria. Os preços
> dos provedores foram pesquisados em **25/11/2026** (§9) e mudam com frequência. Os que não puderam ser confirmados
> para a região de São Paulo estão marcados **(conferir)** e precisam ser conferidos na calculadora de cada provedor
> antes da decisão.

---

## 1. Objetivo

Mostrar quanto custa manter o sistema por 12 meses, de três formas, para a diretoria decidir com números:
- **A**: como está hoje;
- **B**: o mínimo para usar dados reais com a LGPD (D-11);
- **C**: com redundância.

O custo inclui hospedagem, **pessoas** (de longe o maior) e o **custo de conformidade com a LGPD**, que o PETI (§9)
pediu para explicitar. O cenário escolhido vira o **orçamento** que o T-02 acompanha.

## 2. Premissas

| ID | Premissa | Valor |
|---|---|---|
| P-18 | Câmbio para custos em dólar | US$ 1 = **R$ 5,80** (o dólar oscilou entre R$ 5,45 e R$ 5,87 em novembro de 2026) |
| P-19 | Manutenção da TI contratada (correções, dependências, deploys, chamados) | **16 h/mês** |
| P-20 | Valor-hora da TI contratada | **R$ 120/h** |
| P-21 | Valor-hora do sócio-gestor (encarregado) e da diretoria | **R$ 150/h** |
| P-22 | Faturamento anual da construtora (5 a 8 obras de pequeno porte, P-05) | **R$ 8 milhões** |
| P-23 | Tamanho do banco e do backup | Banco abaixo de 1 GB; backup comprimido em torno de 20 MB |

Já existentes e usadas aqui:
- P-07: provedores no plano gratuito em 2026;
- P-11: custo de TI de até 1% do faturamento.

## 3. Cenários de infraestrutura

| | **A — Manter o gratuito** | **B — Tudo no Brasil (recomendado antes de dados reais)** | **C — Com redundância** |
|---|---|---|---|
| API | Render gratuito (EUA) | Fly.io, região São Paulo (`gru`), 1 máquina | Fly.io `gru`, 2 máquinas |
| Frontend | Vercel Hobby | Imagem Docker do frontend na Fly.io `gru`, 1 máquina | Fly.io `gru`, 2 máquinas |
| Banco | Neon gratuito | Neon Launch em `aws-sa-east-1` | Neon Scale em `aws-sa-east-1` |
| Cópia fora do local (`11` §7) | Disco externo | Bucket em São Paulo + disco externo | Bucket em São Paulo + disco externo |
| Monitor | Gratuito | Gratuito | Plano pago (alertas por SMS) |
| Atende à D-11 (dados no Brasil) | **Não**: só dados fictícios | **Sim** | **Sim** |
| Contrato de tratamento (DPA) com os provedores | Não (Vercel Hobby não tem) | A conferir com cada provedor no plano pago | A conferir |
| Garantia de disponibilidade | Nenhuma; a API adormece | Sem garantia contratual; não adormece | Duas instâncias; Neon Scale |

**Observação sobre o cenário A.** Os termos da Vercel limitam o plano Hobby a **uso pessoal ou não comercial**, e
o uso interno por uma empresa é comercial. Mesmo com dados fictícios, manter o frontend no Hobby contraria os termos
do provedor. O cenário B resolve isso tirando o frontend da Vercel; manter a Vercel exigiria o plano Pro (§8).

## 4. Custo de hospedagem (mensal)

| Item | A | B | C | Base do preço (§9) |
|---|---|---|---|---|
| API | US$ 0 | US$ 3,69 | US$ 7,38 | Fly.io shared-cpu-1x, 512 MB: cerca de US$ 3,69/mês por máquina **(conferir para `gru`)** |
| Frontend | US$ 0 | US$ 3,69 | US$ 7,38 | Idem |
| Banco | US$ 0 | US$ 7,35 | US$ 40,00 | Launch: cerca de 66 CU-hora/mês × US$ 0,106 + 1 GB × US$ 0,35. Scale: mínimo maior e US$ 0,222 por CU-hora (estimativa) |
| Bucket da cópia | US$ 0 | US$ 1,00 | US$ 1,00 | Cerca de 0,7 GB (rotação de 35 backups); preço de São Paulo **(conferir)**, arredondado para cima |
| Monitor externo | US$ 0 | US$ 0 | US$ 7,00 | Plano gratuito × plano pago de entrada (estimativa) |
| **Total mensal** | **US$ 0** | **US$ 15,73** | **US$ 62,76** | |
| **Total anual (× 12 × R$ 5,80)** | **R$ 0** | **R$ 1.094,53** | **R$ 4.368,10** | |

Como se chegou aos **66 CU-hora** do banco no cenário B:
- o computador do banco (0,25 CU) fica ligado no horário comercial: 22 dias × 10 h × 0,25 = **55 CU-hora**;
- fora do horário, os jobs (alertas, retenção, SLA de hora em hora) acordam o banco por pouco tempo: cerca de
  1,5 h/dia × 30 × 0,25 = **11 CU-hora**.

O plano gratuito do Neon cobre até 100 CU-hora por projeto. O cenário B usa o Launch pela restauração estendida e pelo
suporte; essa escolha precisa ser confirmada no painel.

**Outros custos de hospedagem, iguais em todos os cenários:**
- domínio `.com.br` para o endereço de privacidade: cerca de **R$ 40/ano** **(conferir no Registro.br)**;
- e-mail transacional no plano gratuito de um provedor de SMTP: **R$ 0**.

## 5. Custos únicos (primeiro ano)

| Item | A | B | C | Conta |
|---|---|---|---|---|
| Migração para o Brasil: contas, deploy, banco, DNS, teste com o `testar_restauracao.sh` | R$ 0 | R$ 2.880 | R$ 3.840 | 24 h (B) ou 32 h (C) × R$ 120 |
| Disco externo criptografado para a cópia fora do local | R$ 400 | R$ 400 | R$ 400 | Estimativa |
| **Total** | **R$ 400** | **R$ 3.280** | **R$ 4.240** | |

## 6. Custo de pessoas e de conformidade (anual)

### 6.1 Operação e governança

| Item | A | B | C | Conta |
|---|---|---|---|---|
| Manutenção da TI contratada | R$ 23.040 | R$ 23.040 | R$ 28.800 | 16 h/mês × R$ 120 × 12; em C, 20 h/mês por haver mais peças |
| Comitê de TI e Privacidade mensal (`03` §5.1): 1 h com TI, encarregado e diretoria | R$ 5.040 | R$ 5.040 | R$ 5.040 | (R$ 120 + R$ 150 + R$ 150) × 12 |

### 6.2 Conformidade com a LGPD

É o custo de manter o programa de privacidade **funcionando**. Os documentos já foram escritos nas rodadas; o que
custa daqui em diante é praticá-los.

| Atividade | Horas por ano | Conta | Valor |
|---|---|---|---|
| Encarregado: pedidos de titulares, pareceres, comitê de privacidade (`lgpd/06`) | 24 h do encarregado | 24 × R$ 150 | R$ 3.600 |
| Revisão anual de RIPD, inventário, política e retenção (`lgpd/02` a `lgpd/05`) | 16 h de TI + 4 h do encarregado | 1.920 + 600 | R$ 2.520 |
| Exercício anual de incidente com dados (`lgpd/07` §9) | 3 h × (TI + encarregado + diretoria) | 3 × 420 | R$ 1.260 |
| Exercícios de mesa de continuidade, semestrais (`11` §8) | 2 × 1 h × (TI + encarregado + diretoria) | 2 × 420 | R$ 840 |
| Restauração trimestral do backup real (T-10) | 4 × 2 h de TI | 8 × R$ 120 | R$ 960 |
| Reauditoria anual (como o `gov-12`) | 24 h de TI | 24 × R$ 120 | R$ 2.880 |
| **Total de conformidade** | | | **R$ 12.060** |

O custo de conformidade é **o mesmo nos três cenários**: o programa é exigido de qualquer jeito. Só no B e no C ele
cobre dados reais, porque no A os dados reais ficam proibidos (D-11).

## 7. TCO de 12 meses

| Componente | A | B | C |
|---|---|---|---|
| Hospedagem (§4) | R$ 0 | R$ 1.094,53 | R$ 4.368,10 |
| Domínio | R$ 40 | R$ 40 | R$ 40 |
| Custos únicos (§5) | R$ 400 | R$ 3.280 | R$ 4.240 |
| Manutenção da TI (§6.1) | R$ 23.040 | R$ 23.040 | R$ 28.800 |
| Comitê (§6.1) | R$ 5.040 | R$ 5.040 | R$ 5.040 |
| Conformidade LGPD (§6.2) | R$ 12.060 | R$ 12.060 | R$ 12.060 |
| **TCO do 1º ano** | **R$ 40.580,00** | **R$ 44.554,53** | **R$ 54.548,10** |
| TCO a partir do 2º ano (sem custos únicos) | R$ 40.180,00 | R$ 41.274,53 | R$ 50.308,10 |
| **F-02** (TCO do 1º ano ÷ R$ 8 milhões; meta ≤ 1%) | 0,51% | 0,56% | 0,68% |

**Leitura**
- **Pessoas são cerca de 90% do custo em qualquer cenário.** A diferença entre manter o gratuito (A) e ter tudo no
  Brasil (B) é de cerca de **R$ 4 mil no primeiro ano** e **R$ 1,1 mil nos seguintes**.
- Os três cenários ficam **abaixo da meta de 1%** do faturamento (P-11).
- O cenário A sai mais barato, mas **não permite dados reais** (D-11) e contraria os termos da Vercel (§3).

## 8. Alternativa descartada e sensibilidade

**A' — Ficar nos provedores atuais, só pagando**: Render Starter, cerca de US$ 7/mês; Vercel Pro, US$ 20/mês por
membro; Neon Launch, cerca de US$ 7,35. Dá **cerca de US$ 34/mês** (cerca de R$ 2.390/ano), mais do que o B, e **não
resolve a D-11**: o Render não tem região no Brasil. Por isso foi descartada.

**Sensibilidade do cenário B** (o que mais mexe no resultado):

| Variação | Efeito no TCO do 1º ano | F-02 |
|---|---|---|
| Dólar a R$ 6,50 (em vez de R$ 5,80) | + R$ 132 | 0,56% |
| Preços de toda a hospedagem 50% acima dos de referência | + R$ 547 | 0,56% |
| **Manutenção de 32 h/mês** (em vez de 16) | **+ R$ 23.040** | 0,84% |
| **Faturamento de R$ 4 milhões** (em vez de 8) | — | **1,11%**, acima da meta |
| Os dois juntos | + R$ 23.040 | 1,69% |

O orçamento depende muito mais das **horas da equipe** e do **faturamento real** do que dos provedores. As duas
premissas são as primeiras a confirmar com a diretoria.

**Custo de não fazer.** A LGPD (art. 52, II) prevê multa de até 2% do faturamento por infração, limitada a R$ 50
milhões. Com as premissas daqui, isso daria até cerca de R$ 160 mil por infração, muito acima da diferença entre os
cenários A e B.

## 9. Fontes de preço (consultadas em 25/11/2026)

| Item | Fonte | Observação |
|---|---|---|
| Neon: US$ 0,106/CU-hora (Launch), US$ 0,222 (Scale), US$ 0,35/GB-mês; Free com 100 CU-hora por projeto | [neon.com/pricing](https://neon.com/pricing), [Activepieces, 2026](https://www.activepieces.com/blog/neon-pricing-2026-plans-free-tier-limits-and-costs) | Há fonte secundária com valores diferentes; o painel decide |
| Fly.io: shared-cpu-1x a cerca de US$ 3,69/mês com 512 MB | [fly.io/docs/about/pricing](https://fly.io/docs/about/pricing/), [temps.sh, 2026](https://temps.sh/blog/fly-io-pricing-2026) | Preço de referência fora do Brasil; conferir `gru` |
| Vercel: Pro a US$ 20/mês por membro; Hobby só para uso pessoal ou não comercial | [vercel.com/pricing](https://vercel.com/pricing), [Termos](https://vercel.com/terms), [Uso justo](https://vercel.com/docs/platform/fair-use-policy) | — |
| Render: Starter a US$ 7/mês; regiões sem Brasil | [render.com/pricing](https://render.com/pricing), [DEV Community](https://dev.to/selfhost/best-render-alternatives-in-2026-ranked-compared-1401) | A lista de regiões vem de fonte secundária |
| S3: referência de US$ 0,023/GB nos EUA; São Paulo costuma ser mais caro | [aws.amazon.com/s3/pricing](https://aws.amazon.com/s3/pricing/) | Conferir `sa-east-1` |
| Câmbio de novembro de 2026 | [Brasil 61, 04/11](https://brasil61.com/n/dolar-fecha-em-queda-de-0-64-e-e-cotado-a-r-5-45-bras2617431), [Brasil 61, 18/11](https://brasil61.com/n/dolar-fecha-em-alta-de-1-45-e-chega-a-r-5-87-bras2617492.amp) | — |

## 10. Recomendação para a diretoria

1. **Agora (dados fictícios):** continuar no cenário **A**, que custa cerca de R$ 40,6 mil no ano, quase todo em horas
   de pessoas. **Decidir** se o uso de demonstração pela empresa já exige sair do Vercel Hobby (§3). Se sim, antecipar
   só o frontend para a Fly.io, por cerca de US$ 3,69/mês.
2. **Antes do primeiro dado real:** migrar para o cenário **B**, que custa cerca de R$ 44,6 mil no primeiro ano e
   R$ 41,3 mil nos seguintes. Atende à D-11 e acaba com o "adormecer" da API (R-09).
3. **Orçamento de TI aprovado = cenário B**, R$ 45 mil no primeiro ano. É a base do **T-02**: o desvio entre o gasto
   real e o orçado é medido a cada trimestre, com tolerância de ±10%.
4. O cenário **C** só quando a disponibilidade virar exigência do negócio: mais obras ou um contrato que exija SLA.
5. Confirmar as premissas P-19 (horas) e P-22 (faturamento), que são as que mais mudam a conta (§8).

## 11. Acompanhamento

| O quê | Quando | Quem |
|---|---|---|
| Gasto real × orçado (T-02) | Trimestral, no comitê | Gestor de TI |
| F-02 (TCO ÷ faturamento) | Anual | Diretoria |
| Preços e limites dos provedores | Semestral, junto do inventário (`11` §2) | Gestor de TI |
| Revisão deste documento | Anual ou ao mudar de cenário ou de provedor | Gestor de TI |

## Anexo — Rastreabilidade

| Exigência | Onde |
|---|---|
| Custos de TI e TCO (ementa ITI-020; COBIT APO06) | §4 a §7 |
| Benefícios e decisão de investimento (EDM02, APO05) | §7, §8, §10 |
| Custo de conformidade com a LGPD (`01-peti` §9) | §6.2 |
| F-02 e T-02 (`02-bsc`) | §7, §10.3, §11 |
| R-18 (fim do plano gratuito) | §3, §8, §10 |
| D-11 (dados no Brasil antes de dados reais) | §3, §10.2 |

// frontend/lib/governanca.test.mjs — passo svc-5 (Painel de Governança).
// Roda com o test runner nativo do Node (`npm test`); importa o .ts por type stripping.
import assert from "node:assert/strict";
import { describe, it } from "node:test";

import {
  COR_SITUACAO, ROTULO_SITUACAO, agruparPorPerspectiva, formatarValor, mesAtual, periodoDoMes, resumoDetalhe,
  resumoSituacoes,
} from "./governanca.ts";

const item = (id, perspectiva, situacao = "na_meta", extra = {}) => ({
  id, nome: id, perspectiva, valor: 1, meta: "", unidade: "%", situacao,
  periodo: { inicio: "2031-03-01", fim: "2031-03-31" }, ...extra,
});

describe("formatarValor", () => {
  it("sem dados vira traço, nunca zero", () => assert.equal(formatarValor(null, "%"), "—"));
  it("zero é valor real", () => assert.equal(formatarValor(0, "candidatos"), "0 candidatos"));
  it("percentual com vírgula decimal", () => assert.equal(formatarValor(66.7, "%"), "66,7%"));
  it("decimal com unidade", () => assert.equal(formatarValor(16, "horas"), "16 horas"));
  it("decimal não inteiro", () => assert.equal(formatarValor(5.25, "dias"), "5,3 dias"));
  it("sem unidade", () => assert.equal(formatarValor(5.8, ""), "5,8"));
});

describe("periodoDoMes", () => {
  it("mês comum", () => assert.deepEqual(periodoDoMes("2031-03"), { inicio: "2031-03-01", fim: "2031-03-31" }));
  it("fevereiro bissexto", () => assert.equal(periodoDoMes("2028-02").fim, "2028-02-29"));
  it("fevereiro comum", () => assert.equal(periodoDoMes("2027-02").fim, "2027-02-28"));
  it("inválido → null", () => {
    for (const m of ["", "2031-13", "2031-3", "abc", "2031-00"]) assert.equal(periodoDoMes(m), null, m);
  });
});

describe("mesAtual", () => {
  it("usa Brasília: 01/04 02:00 UTC ainda é março", () =>
    assert.equal(mesAtual(Date.parse("2031-04-01T02:00:00Z")), "2031-03"));
  it("01/04 03:00 UTC já é abril", () => assert.equal(mesAtual(Date.parse("2031-04-01T03:00:00Z")), "2031-04"));
});

describe("agruparPorPerspectiva", () => {
  it("segue a ordem do BSC e mantém a ordem dentro do grupo", () => {
    const grupos = agruparPorPerspectiva([
      item("L-01", "Conformidade"), item("F-01", "Financeira"), item("L-02", "Conformidade"), item("X-01", "Nova"),
    ]);
    assert.deepEqual(grupos.map((g) => g.perspectiva), ["Financeira", "Conformidade", "Nova"]);
    assert.deepEqual(grupos[1].itens.map((i) => i.id), ["L-01", "L-02"]);
  });
  it("lista vazia", () => assert.deepEqual(agruparPorPerspectiva([]), []));
});

describe("resumoSituacoes", () => {
  it("conta cada situação", () =>
    assert.deepEqual(resumoSituacoes([item("a", "x"), item("b", "x", "sem_dados"), item("c", "x", "sem_dados")]),
      { na_meta: 1, fora_da_meta: 0, sem_dados: 2, acompanhamento: 0 }));
});

describe("rótulos e cores", () => {
  it("todas as situações têm rótulo e cor", () => {
    for (const s of ["na_meta", "fora_da_meta", "sem_dados", "acompanhamento"]) {
      assert.ok(ROTULO_SITUACAO[s]);
      assert.ok(s in COR_SITUACAO);
    }
  });
  it("sem dados não é verde nem vermelho", () => assert.equal(COR_SITUACAO.sem_dados, ""));
});

describe("resumoDetalhe", () => {
  it("T-04 por prioridade", () =>
    assert.equal(resumoDetalhe(item("T-04", "x", "acompanhamento", { detalhe: { por_prioridade_horas: { alta: 16, baixa: 2.5 } } })),
      "Alta: 16 h · Baixa: 2,5 h"));
  it("L-04: maior acesso, só com id do usuário", () =>
    assert.equal(resumoDetalhe(item("L-04", "x", "fora_da_meta", { detalhe: { por_usuario_id: { 3: 1, 7: 20, 9: 2 }, media: 7.7 } })),
      "3 usuário(s) · maior: 20 (usuário #7) · média: 7,7"));
  it("T-04 sem prioridades → null", () =>
    assert.equal(resumoDetalhe(item("T-04", "x", "sem_dados", { detalhe: { por_prioridade_horas: {} } })), null));
  it("prioridade desconhecida usa a chave crua", () =>
    assert.equal(resumoDetalhe(item("T-04", "x", "acompanhamento", { detalhe: { por_prioridade_horas: { urgente: 1 } } })),
      "urgente: 1 h"));
  it("sem detalhe → null", () => assert.equal(resumoDetalhe(item("F-01", "x")), null));
  it("detalhe vazio → null", () =>
    assert.equal(resumoDetalhe(item("L-04", "x", "na_meta", { detalhe: { por_usuario_id: {} } })), null));
});

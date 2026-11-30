// frontend/lib/auditoria.test.mjs — passo aud-4 (tela de auditoria).
// Roda com o test runner nativo do Node (`npm test`); importa o .ts por type stripping.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { describe, it } from "node:test";

import {
  ACOES, montarConsulta, paginacao, rotuloAcao, rotuloEntidade, ultimos30Dias,
} from "./auditoria.ts";

const FILTROS = { inicio: "2036-05-01", fim: "2036-05-31", acao: "", entidade: "", usuarioId: "", registroId: "" };

describe("ações", () => {
  it("a lista bate com AcaoAuditoria do backend", () => {
    const fonte = readFileSync(new URL("../../backend/app/models/auditoria.py", import.meta.url), "utf8");
    // corpo da classe: até a linha que deriva TODAS
    const classe = fonte.split("class AcaoAuditoria:")[1].split("AcaoAuditoria.TODAS")[0];
    const backend = [...classe.matchAll(/^\s+\w+\s*=\s*"(\w+)"/gm)].map((m) => m[1]).sort();
    assert.ok(backend.length >= 15);
    assert.deepEqual([...ACOES].sort(), backend);
  });
  it("ação desconhecida aparece crua", () => assert.equal(rotuloAcao("nova_acao"), "nova_acao"));
  it("rótulo conhecido", () => assert.equal(rotuloAcao("consultou_auditoria"), "Consultou a auditoria"));
  it("entidade desconhecida aparece crua", () => assert.equal(rotuloEntidade("x"), "x"));
  it("entidade conhecida", () => assert.equal(rotuloEntidade("solicitacoes_titular"), "Pedidos de titulares"));
});

describe("montarConsulta", () => {
  it("só período e paginação quando o resto está vazio", () =>
    assert.equal(montarConsulta(FILTROS, 1, 50), "inicio=2036-05-01&fim=2036-05-31&pagina=1&por_pagina=50"));
  it("inclui os filtros preenchidos", () => {
    const q = new URLSearchParams(montarConsulta({ ...FILTROS, acao: "excluir", entidade: "candidatos", usuarioId: " 7 ", registroId: "12" }, 2, 20));
    assert.deepEqual(Object.fromEntries(q), {
      inicio: "2036-05-01", fim: "2036-05-31", acao: "excluir", entidade: "candidatos", usuario_id: "7",
      registro_id: "12", pagina: "2", por_pagina: "20",
    });
  });
  it("ids inválidos ficam de fora", () => {
    for (const v of ["abc", "0", "-1", "1.5", "07"]) {
      const q = new URLSearchParams(montarConsulta({ ...FILTROS, usuarioId: v, registroId: v }, 1, 50));
      assert.equal(q.has("usuario_id") || q.has("registro_id"), false, v);
    }
  });
});

describe("paginacao", () => {
  it("total zero ainda é 1 página", () =>
    assert.deepEqual(paginacao(0, 1, 50), { paginas: 1, temAnterior: false, temProxima: false, texto: "Página 1 de 1" }));
  it("meio da lista", () => assert.deepEqual(paginacao(7, 2, 3), { paginas: 3, temAnterior: true, temProxima: true, texto: "Página 2 de 3" }));
  it("última página", () => assert.equal(paginacao(6, 2, 3).temProxima, false));
});

describe("ultimos30Dias", () => {
  it("30 dias contando hoje, em Brasília", () =>
    assert.deepEqual(ultimos30Dias(Date.parse("2036-06-01T02:00:00Z")), { inicio: "2036-05-02", fim: "2036-05-31" }));
  it("vira o ano", () => assert.deepEqual(ultimos30Dias(Date.parse("2037-01-10T12:00:00Z")), { inicio: "2036-12-12", fim: "2037-01-10" }));
});

// frontend/lib/rotas.test.mjs — passo priv-8 (canal do titular).
// Roda com o test runner nativo do Node (`npm test`); importa o .ts por type stripping (Node >= 22.18).
import assert from "node:assert/strict";
import { describe, it } from "node:test";

import { rotaPublica, somenteAnonimo } from "./rotas.ts";

describe("rotaPublica", () => {
  for (const caminho of ["/login", "/privacidade", "/privacidade/"]) {
    it(`${caminho} abre sem login`, () => assert.equal(rotaPublica(caminho), true));
  }
  for (const caminho of ["/", "/rh", "/obras", "/logistico", "/privacidade-falsa", "/privacidade/admin", "/loginx"]) {
    it(`${caminho} exige login`, () => assert.equal(rotaPublica(caminho), false));
  }
});

describe("somenteAnonimo", () => {
  it("/login leva quem já entrou ao Dashboard", () => assert.equal(somenteAnonimo("/login"), true));
  it("/privacidade abre também para quem está logado", () => assert.equal(somenteAnonimo("/privacidade"), false));
  it("/ não é só para anônimos", () => assert.equal(somenteAnonimo("/"), false));
});

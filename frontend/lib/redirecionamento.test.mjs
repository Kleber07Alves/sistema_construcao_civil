// frontend/lib/redirecionamento.test.mjs — achado A-09.
// Roda com o test runner nativo do Node (`npm test`), sem dependências novas.
// Arquivo .mjs (e não .ts) para não exigir allowImportingTsExtensions no build do Next;
// o Node importa o .ts diretamente (type stripping) — requer Node >= 22.18 ou >= 23.6.
import assert from "node:assert/strict";
import { describe, it } from "node:test";

import { destinoSeguro } from "./redirecionamento.ts";

describe("destinoSeguro — aceita caminhos internos", () => {
  for (const destino of ["/", "/rh", "/logistico?status=atrasado", "/obras#lista", "/%2F%2Fsite.com"]) {
    it(`mantém ${destino}`, () => {
      assert.equal(destinoSeguro(destino), destino);
    });
  }

  it("normaliza segmentos . e ..", () => {
    assert.equal(destinoSeguro("/rh/../obras"), "/obras");
  });
});

describe("destinoSeguro — recusa destinos externos ou suspeitos", () => {
  const perigosos = [
    "https://site-malicioso.com",
    "http://site-malicioso.com/rh",
    "//site-malicioso.com",
    "///site-malicioso.com",
    "/\\site-malicioso.com",
    "\\\\site-malicioso.com",
    "/\t/site-malicioso.com",
    "/\n/site-malicioso.com",
    "javascript:alert(1)",
    "data:text/html,oi",
    "rh",
    "",
    " /rh",
  ];
  for (const destino of perigosos) {
    it(`troca ${JSON.stringify(destino)} por /`, () => {
      assert.equal(destinoSeguro(destino), "/");
    });
  }

  it("trata ausência do parâmetro", () => {
    assert.equal(destinoSeguro(null), "/");
    assert.equal(destinoSeguro(undefined), "/");
  });

  for (const destino of ["/login", "/login?redirect=/rh", "/login#x", "/login/x", "/./login", "/%2e%2e/login", "/rh/../login"]) {
    it(`não volta para a tela de login (${destino})`, () => {
      assert.equal(destinoSeguro(destino), "/");
    });
  }

  it("usa o padrão informado", () => {
    assert.equal(destinoSeguro("//fora.com", "/obras"), "/obras");
  });
});

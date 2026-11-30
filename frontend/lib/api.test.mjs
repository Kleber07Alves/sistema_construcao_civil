// frontend/lib/api.test.mjs — sessão em cookie HttpOnly (achado A-20).
// Roda com o test runner nativo do Node (`npm test`); importa o .ts por type stripping.
import assert from "node:assert/strict";
import { afterEach, describe, it } from "node:test";

import { CABECALHO_CSRF, VALOR_CSRF, apiJson, encerrarSessao, montarCabecalhos } from "./api.ts";

const fetchOriginal = globalThis.fetch;
afterEach(() => {
  globalThis.fetch = fetchOriginal;
});

function capturarFetch(resposta = new Response("{}", { status: 200 })) {
  const chamadas = [];
  globalThis.fetch = async (url, init) => {
    chamadas.push({ url, init });
    return resposta;
  };
  return chamadas;
}

describe("montarCabecalhos", () => {
  it("manda o cabeçalho de CSRF e JSON", () => {
    const h = montarCabecalhos(undefined, JSON.stringify({ a: 1 }));
    assert.equal(h.get(CABECALHO_CSRF), VALOR_CSRF);
    assert.equal(h.get("Content-Type"), "application/json");
  });

  it("não define Content-Type para FormData (o navegador põe o boundary)", () => {
    const h = montarCabecalhos(undefined, new FormData());
    assert.equal(h.get("Content-Type"), null);
    assert.equal(h.get(CABECALHO_CSRF), VALOR_CSRF);
  });

  it("nunca manda Authorization, nem se a página passar um", () => {
    const h = montarCabecalhos({ Authorization: "Bearer vazado" }, undefined);
    assert.equal(h.get("Authorization"), null);
  });

  it("preserva os outros cabeçalhos", () => {
    assert.equal(montarCabecalhos({ "X-Outro": "1" }, undefined).get("X-Outro"), "1");
  });
});

describe("apiJson", () => {
  it("envia o cookie (credentials: include) e o cabeçalho de CSRF", async () => {
    const chamadas = capturarFetch();
    await apiJson("/core/obras", { method: "POST", body: "{}" });
    assert.equal(chamadas.length, 1);
    assert.equal(chamadas[0].init.credentials, "include");
    assert.equal(chamadas[0].init.headers.get(CABECALHO_CSRF), VALOR_CSRF);
    assert.equal(chamadas[0].init.headers.get("Authorization"), null);
  });

  it("não deixa a página trocar credentials", async () => {
    const chamadas = capturarFetch();
    await apiJson("/core/obras", { credentials: "omit" });
    assert.equal(chamadas[0].init.credentials, "include");
  });

  it("204 devolve undefined", async () => {
    capturarFetch(new Response(null, { status: 204 }));
    assert.equal(await apiJson("/x", { method: "DELETE" }), undefined);
  });

  it("erro com detail em texto vira a mensagem", async () => {
    capturarFetch(new Response(JSON.stringify({ detail: "Sem permissão." }), { status: 403 }));
    await assert.rejects(apiJson("/x"), /Sem permissão\./);
  });
});

describe("encerrarSessao", () => {
  it("chama POST /auth/logout com o cookie e o cabeçalho de CSRF", async () => {
    const chamadas = capturarFetch(new Response(null, { status: 204 }));
    await encerrarSessao();
    assert.match(chamadas[0].url, /\/auth\/logout$/);
    assert.equal(chamadas[0].init.method, "POST");
    assert.equal(chamadas[0].init.credentials, "include");
    assert.equal(chamadas[0].init.headers[CABECALHO_CSRF], VALOR_CSRF);
  });

  it("sem rede, não lança", async () => {
    globalThis.fetch = async () => {
      throw new TypeError("rede");
    };
    await encerrarSessao();
  });
});

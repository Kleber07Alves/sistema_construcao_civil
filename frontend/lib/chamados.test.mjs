// frontend/lib/chamados.test.mjs — passo svc-3 (tela de chamados).
// Roda com o test runner nativo do Node (`npm test`); importa o .ts por type stripping.
import assert from "node:assert/strict";
import { describe, it } from "node:test";

import {
  ROTULO_TIPO_SOLICITACAO, STATUS_FILA_ABERTA, formatarDuracao, instante, podeTratar, situacaoSla, statusDisponiveis, veFilaTitular,
} from "./chamados.ts";

const H = 3_600_000;
const PRAZO = "2026-12-10T12:00:00Z";
const T = Date.parse(PRAZO);

describe("situacaoSla", () => {
  it("cancelado fica fora do SLA", () =>
    assert.deepEqual(situacaoSla("cancelado", PRAZO, "2026-12-01T00:00:00Z", T), { texto: "Cancelado (fora do SLA)", cor: "neutro" }));
  it("resolvido antes do prazo", () =>
    assert.equal(situacaoSla("resolvido", PRAZO, "2026-12-10T11:00:00Z", T + 99 * H).cor, "verde"));
  it("resolvido depois do prazo", () =>
    assert.equal(situacaoSla("resolvido", PRAZO, "2026-12-10T13:00:00Z", T).texto, "Resolvido com atraso"));
  it("aberto e atrasado", () =>
    assert.deepEqual(situacaoSla("aberto", PRAZO, null, T + 5 * H), { texto: "Atrasado há 5 h", cor: "vermelho" }));
  it("vence nas próximas 24 h → amarelo", () =>
    assert.deepEqual(situacaoSla("em_atendimento", PRAZO, null, T - 10 * H), { texto: "Vence em 10 h", cor: "amarelo" }));
  it("prazo folgado → verde em dias", () =>
    assert.deepEqual(situacaoSla("aberto", PRAZO, null, T - 72 * H), { texto: "Vence em 3 dias", cor: "verde" }));
});

describe("formatarDuracao", () => {
  it("menos de 1 h", () => assert.equal(formatarDuracao(30 * 60_000), "menos de 1 h"));
  it("horas até 47", () => assert.equal(formatarDuracao(47 * H), "47 h"));
  it("dias a partir de 48 h", () => assert.equal(formatarDuracao(50 * H), "2 dias"));
});

describe("podeTratar (espelho da API)", () => {
  it("gestor trata qualquer tipo", () => {
    for (const tipo of ["incidente", "requisicao", "duvida", "lgpd"]) assert.equal(podeTratar("gestor", tipo), true);
  });
  it("rh trata só lgpd", () => {
    assert.equal(podeTratar("rh", "lgpd"), true);
    assert.equal(podeTratar("rh", "incidente"), false);
  });
  it("operador não trata", () => assert.equal(podeTratar("operador", "duvida"), false));
});

describe("statusDisponiveis", () => {
  it("lgpd não oferece status (segue o pedido)", () => assert.deepEqual(statusDisponiveis("lgpd"), []));
  it("demais tipos oferecem os 5 status", () => assert.equal(statusDisponiveis("incidente").length, 5));
});

describe("instante (datas da API)", () => {
  it("com Z", () => assert.equal(instante("2026-12-10T12:00:00Z"), Date.UTC(2026, 11, 10, 12)));
  it("com deslocamento", () => assert.equal(instante("2026-12-10T09:00:00-03:00"), Date.UTC(2026, 11, 10, 12)));
  it("sem fuso (SQLite local) é UTC", () => assert.equal(instante("2026-12-10T12:00:00"), Date.UTC(2026, 11, 10, 12)));
});

describe("veFilaTitular (dados pessoais do titular)", () => {
  it("gestor e rh veem", () => { assert.equal(veFilaTitular("gestor"), true); assert.equal(veFilaTitular("rh"), true); });
  it("operador não vê", () => assert.equal(veFilaTitular("operador"), false));
});

describe("rótulos da fila do titular", () => {
  it("todo tipo de pedido tem rótulo em pt-BR", () => {
    for (const t of ["acesso", "correcao", "eliminacao", "portabilidade", "revogacao_consentimento", "revisao_decisao", "informacao", "outro"]) {
      assert.ok(ROTULO_TIPO_SOLICITACAO[t] && !ROTULO_TIPO_SOLICITACAO[t].includes("_"), t);
    }
  });
  it("a fila pede só pedidos abertos", () => assert.deepEqual(STATUS_FILA_ABERTA, ["aberta", "em_atendimento"]));
});

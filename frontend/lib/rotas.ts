// frontend/lib/rotas.ts — rotas que não exigem login (priv-8).
// Usado pelo proxy.ts (camada de borda). Em arquivo próprio para ter teste (rotas.test.mjs).

/** Abertas a qualquer pessoa, logada ou não. /privacidade é o canal do titular (LGPD art. 18). */
const ROTAS_PUBLICAS = new Set(["/login", "/privacidade"]);

/** Só fazem sentido para quem não está logado: quem já entrou é levado ao Dashboard. */
const ROTAS_SO_ANONIMAS = new Set(["/login"]);

function normalizar(caminho: string): string {
  return caminho.length > 1 ? caminho.replace(/\/+$/, "") : caminho;
}

export function rotaPublica(caminho: string): boolean {
  return ROTAS_PUBLICAS.has(normalizar(caminho));
}

export function somenteAnonimo(caminho: string): boolean {
  return ROTAS_SO_ANONIMAS.has(normalizar(caminho));
}

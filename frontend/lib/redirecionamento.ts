// frontend/lib/redirecionamento.ts
// Validação do destino pós-login (?redirect=) — achado A-09 (OWASP A01).
//
// Só aceita caminhos internos da aplicação. Qualquer outra coisa (outro host,
// esquema, caracteres de controle, barra invertida) volta para o padrão, para
// que um link de phishing com o domínio legítimo não leve o usuário logado
// para um site externo.

const BASE_INTERNA = "http://destino.interno.invalido";

function temCaractereProibido(valor: string): boolean {
  for (let i = 0; i < valor.length; i++) {
    const codigo = valor.charCodeAt(i);
    // Controle (0–31, 127): o parser de URL remove TAB/CR/LF e pode transformar
    // "/\t/site.com" em "//site.com". Barra invertida vira "/" nos navegadores.
    if (codigo < 32 || codigo === 127 || valor[i] === "\\") return true;
  }
  return false;
}

/**
 * Devolve `destino` se for um caminho interno seguro; senão, `padrao`.
 * Nunca devolve /login (evita voltar para a própria tela de login).
 */
export function destinoSeguro(destino: string | null | undefined, padrao = "/"): string {
  if (!destino || temCaractereProibido(destino)) return padrao;
  // Precisa começar com uma única "/": "//host" é URL de outro host.
  if (!destino.startsWith("/") || destino.startsWith("//")) return padrao;

  let url: URL;
  try {
    url = new URL(destino, BASE_INTERNA);
  } catch {
    return padrao;
  }
  if (url.origin !== BASE_INTERNA) return padrao;
  if (url.pathname === "/login" || url.pathname.startsWith("/login/")) return padrao;

  return url.pathname + url.search + url.hash;
}

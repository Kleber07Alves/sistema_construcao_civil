// ─────────────────────────────────────────────────────────────────────────────
// Cliente HTTP para o backend FastAPI.
//
// Sessão (achado A-20): o token fica num cookie HttpOnly gravado pela API, que o
// JavaScript não lê. Este módulo nunca vê o token: só manda `credentials: "include"`
// e o cabeçalho X-Requisicao, que a API exige nas escritas autenticadas pelo cookie
// (proteção contra CSRF).

export const API_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export const CABECALHO_CSRF = "X-Requisicao";
export const VALOR_CSRF     = "app";

/**
 * Cookie NÃO secreto, do domínio do frontend, lido pelo proxy.ts só para decidir
 * o redirecionamento de rota. Quem o forjar vê a casca da página; os dados vêm da
 * API, que responde 401 sem o cookie de sessão de verdade.
 */
export const COOKIE_SESSAO_ATIVA = "sessao_ativa";
const SESSAO_MAX_AGE = 8 * 60 * 60; // alinhado com ACCESS_TOKEN_EXPIRE_MINUTES=480

// Chaves do esquema antigo (token no localStorage e cookie legível): apagadas na carga.
const CHAVES_ANTIGAS = ["token", "usuario", "perfil"];
const COOKIE_ANTIGO  = "auth_token";

// =============================================================================
// Estado local da sessão (browser-only; nunca contém o token)
// =============================================================================

export function marcarSessaoAtiva(): void {
  if (typeof document === "undefined") return;
  document.cookie = `${COOKIE_SESSAO_ATIVA}=1; path=/; max-age=${SESSAO_MAX_AGE}; SameSite=Lax`;
}

/** Apaga a marca de sessão e o que o esquema antigo deixou (token em localStorage e cookie legível). */
export function limparSessaoLocal(): void {
  if (typeof document === "undefined") return;
  document.cookie = `${COOKIE_SESSAO_ATIVA}=; path=/; max-age=0; SameSite=Lax`;
  document.cookie = `${COOKIE_ANTIGO}=; path=/; max-age=0; SameSite=Lax`;
  try {
    for (const chave of CHAVES_ANTIGAS) localStorage.removeItem(chave);
  } catch {
    // localStorage indisponível (modo privado restrito): não há o que limpar
  }
}

/** Remove só o legado do esquema antigo, sem mexer na marca de sessão atual. */
export function limparLegado(): void {
  if (typeof document === "undefined") return;
  document.cookie = `${COOKIE_ANTIGO}=; path=/; max-age=0; SameSite=Lax`;
  try {
    for (const chave of CHAVES_ANTIGAS) localStorage.removeItem(chave);
  } catch {
    // idem
  }
}

/** Encerra a sessão na API (apaga o cookie HttpOnly) e limpa o estado local. */
export async function encerrarSessao(): Promise<void> {
  try {
    await fetch(`${API_URL}/auth/logout`, {
      method: "POST",
      credentials: "include",
      headers: { [CABECALHO_CSRF]: VALOR_CSRF },
    });
  } catch {
    // sem rede: o cookie expira sozinho; o estado local é limpo de qualquer forma
  } finally {
    limparSessaoLocal();
  }
}

// =============================================================================
// Cabeçalhos e tratamento de resposta
// =============================================================================

/**
 * Cabeçalhos de toda requisição: X-Requisicao sempre; Content-Type JSON exceto para
 * FormData (upload), em que o navegador põe o boundary do multipart.
 * Nunca há Authorization: a sessão vai no cookie.
 */
export function montarCabecalhos(original: HeadersInit | undefined, corpo: unknown): Headers {
  const headers = new Headers(original ?? {});
  if (!(typeof FormData !== "undefined" && corpo instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  headers.set(CABECALHO_CSRF, VALOR_CSRF);
  headers.delete("Authorization");
  return headers;
}

async function tratarResposta<T>(res: Response): Promise<T> {
  if (res.status === 204) {
    // No Content — retorna undefined compatível com o tipo T
    return undefined as unknown as T;
  }

  if (!res.ok) {
    // ── Interceptor 401: sessão expirada ou inválida ──────────────────
    // Limpa o estado local e redireciona para /login sem depender do router
    // do Next.js (este módulo é agnóstico ao framework de rotas).
    if (res.status === 401) {
      limparSessaoLocal();
      if (typeof window !== "undefined") {
        window.location.href = "/login";
      }
      throw new Error("Sessão expirada. Faça login novamente.");
    }

    let detalhe = `Erro HTTP ${res.status}.`;
    try {
      const body = await res.json() as { detail?: unknown };
      if (Array.isArray(body.detail)) {
        // 422 de validação do FastAPI: lista de erros por campo, ilegível para quem usa a tela
        detalhe = "Dados inválidos: confira os campos preenchidos.";
      } else if (typeof body.detail === "string") {
        detalhe = body.detail;
      } else {
        detalhe = JSON.stringify(body);
      }
    } catch {
      detalhe = await res.text();
    }
    throw new Error(detalhe);
  }

  return res.json() as Promise<T>;
}

// =============================================================================
// Cliente HTTP autenticado
// =============================================================================

/**
 * Faz uma requisição autenticada ao backend, com o cookie de sessão.
 *
 * @example
 * const obras = await apiJson<Obra[]>("/core/obras");
 * await apiJson("/core/obras/1", { method: "DELETE" });
 */
export async function apiJson<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const headers = montarCabecalhos(options.headers, options.body);

  try {
    const res = await fetch(`${API_URL}${path}`, { ...options, headers, credentials: "include" });
    return await tratarResposta<T>(res);
  } catch (error) {
    // Erro de rede (Docker não está rodando, backend caído, etc.)
    if (error instanceof TypeError) {
      throw new Error(
        `Não foi possível conectar ao backend em ${API_URL}. ` +
        "Verifique se o Docker está rodando e o serviço backend está ativo.",
      );
    }
    throw error;
  }
}

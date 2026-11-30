import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

import { rotaPublica, somenteAnonimo } from "./lib/rotas";

// Cookie NÃO secreto do domínio do frontend (lib/api.ts, COOKIE_SESSAO_ATIVA). Ele só decide
// o redirecionamento: o token de verdade é um cookie HttpOnly da API, que este proxy não vê
// (outro domínio). Quem forjar este cookie vê a casca da página, e a API responde 401 (A-20).
const COOKIE_SESSAO_ATIVA = "sessao_ativa";

export function proxy(request: NextRequest): NextResponse {
  const { pathname } = request.nextUrl;
  const autenticado  = request.cookies.get(COOKIE_SESSAO_ATIVA)?.value === "1";

  // Já logado → não precisa ver /login de novo
  if (autenticado && somenteAnonimo(pathname)) {
    return NextResponse.redirect(new URL("/", request.url));
  }

  // Não autenticado em rota protegida → redireciona para /login
  if (!autenticado && !rotaPublica(pathname)) {
    const loginUrl = new URL("/login", request.url);
    if (pathname !== "/") {
      loginUrl.searchParams.set("redirect", pathname);
    }
    return NextResponse.redirect(loginUrl);
  }

  return NextResponse.next();
}

export const config = {
  matcher: [
    "/((?!_next/static|_next/image|favicon.ico|.*\\.\\w+$).*)",
  ],
};

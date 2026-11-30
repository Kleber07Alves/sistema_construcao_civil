"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import { useRouter } from "next/navigation";
import type { LoginResponse, SessaoAtual, UsuarioLogado } from "@/types";
import {
  API_URL,
  encerrarSessao,
  limparLegado,
  limparSessaoLocal,
  marcarSessaoAtiva,
} from "@/lib/api";

// Sessão (achado A-20): o token fica num cookie HttpOnly da API. Este contexto guarda
// só nome e perfil, em memória, e os recupera de GET /auth/sessao ao recarregar.

// =============================================================================
// Tipos do contexto
// =============================================================================

interface AuthContextType {
  usuario:      UsuarioLogado | null;
  loading:      boolean;
  autenticado:  boolean;
  login:        (email: string, senha: string) => Promise<void>;
  logout:       () => Promise<void>;
}

// =============================================================================
// Contexto e Provider
// =============================================================================

const AuthContext = createContext<AuthContextType | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [usuario, setUsuario] = useState<UsuarioLogado | null>(null);
  const [loading, setLoading] = useState(true);
  const router = useRouter();

  useEffect(() => {
    // Quem estava logado no esquema antigo tem o token no localStorage: apaga já.
    limparLegado();
    let ativo = true;
    // fetch direto (não apiJson): sem sessão, o 401 é esperado e não deve redirecionar
    fetch(`${API_URL}/auth/sessao`, { credentials: "include" })
      .then(async (res) => {
        if (!ativo) return;
        if (res.ok) {
          const sessao = (await res.json()) as SessaoAtual;
          setUsuario({ nome: sessao.nome, perfil: sessao.perfil });
          marcarSessaoAtiva();
        } else {
          limparSessaoLocal();
        }
      })
      .catch(() => {
        // backend fora do ar: segue como anônimo, sem apagar a marca (a próxima carga tenta de novo)
      })
      .finally(() => {
        if (ativo) setLoading(false);
      });
    return () => {
      ativo = false;
    };
  }, []);

  const login = useCallback(async (email: string, senha: string) => {
    const res = await fetch(`${API_URL}/auth/login`, {
      method: "POST",
      credentials: "include",           // recebe o cookie HttpOnly
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, senha }),
    });
    if (!res.ok) {
      const body: { detail?: string } = await res.json().catch(() => ({}));
      throw new Error(body.detail ?? `Erro ${res.status}: credenciais inválidas.`);
    }
    // O corpo também traz o token (para clientes de API); o frontend não o guarda.
    const data = (await res.json()) as LoginResponse;
    setUsuario({ nome: data.nome, perfil: data.perfil });
    marcarSessaoAtiva();
  }, []);

  const logout = useCallback(async () => {
    await encerrarSessao();
    setUsuario(null);
    router.push("/login");
  }, [router]);

  return (
    <AuthContext.Provider
      value={{ usuario, loading, autenticado: usuario !== null, login, logout }}
    >
      {children}
    </AuthContext.Provider>
  );
}

// =============================================================================
// Hook de consumo
// =============================================================================

export function useAuth(): AuthContextType {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error(
      "useAuth() deve ser usado dentro de <AuthProvider>. " +
      "Verifique se Providers.tsx está envolvendo o layout raiz.",
    );
  }
  return ctx;
}

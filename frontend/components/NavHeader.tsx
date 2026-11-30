"use client";
// ─────────────────────────────────────────────────────────────────────────────
// Barra de navegação com dados do usuário logado e botão de logout.
// Extraída do layout.tsx porque consome useAuth() (Client Component).
// ─────────────────────────────────────────────────────────────────────────────
import Link from "next/link";
import { useAuth } from "@/contexts/AuthContext";
import { usePerfil } from "@/components/ProtectedRoute";

export function NavHeader() {
  const { usuario, logout, autenticado } = useAuth();
  // RH expõe dados de candidatos: só para quem conduz a seleção (A-02).
  const veRh = usePerfil(["gestor", "rh"]);
  // Painel de Governança (svc-5): indicadores do BSC, só o gestor (a API recusa os demais).
  const veGovernanca = usePerfil(["gestor"]);

  return (
    <header className="header">
      <div className="header-content">
        <strong>Sistema de Gestão — Construção Civil</strong>

        <nav className="nav">
          <Link href="/">Dashboard</Link>
          <Link href="/obras">Obras</Link>
          <Link href="/logistico">Logística</Link>
          {veRh && <Link href="/rh">RH</Link>}
          {/* Central de Serviços (svc-3): todos os perfis logados */}
          {autenticado && <Link href="/chamados">Chamados</Link>}
          {veGovernanca && <Link href="/governanca">Governança</Link>}
          {/* Trilha de auditoria (aud-4): somente leitura, só o gestor */}
          {veGovernanca && <Link href="/auditoria">Auditoria</Link>}
          {/* Canal do titular (priv-8): visível para todos, logados ou não */}
          <Link href="/privacidade">Privacidade</Link>
        </nav>

        {autenticado && usuario && (
          <div className="nav" style={{ gap: 12, alignItems: "center" }}>
            <span className="muted" style={{ fontSize: 13 }}>
              {usuario.nome}{" "}
              <span
                style={{
                  background: "#e2e8f0",
                  borderRadius: 4,
                  padding: "2px 6px",
                  fontSize: 11,
                  textTransform: "uppercase",
                }}
              >
                {usuario.perfil}
              </span>
            </span>
            <button
              className="button secondary"
              style={{ padding: "4px 10px", fontSize: 13 }}
              onClick={logout}
            >
              Sair
            </button>
          </div>
        )}
      </div>
    </header>
  );
}
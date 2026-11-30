"use client";
// ─────────────────────────────────────────────────────────────────────────────
// Trilha de auditoria (passo aud-4; achado A-04; ISO 27001 8.15; COBIT MEA04/DSS05).
// Consulta somente leitura, só para o gestor: quem criou, alterou, excluiu, entrou ou leu dado
// pessoal, quando e de onde. A trilha guarda só NOMES de campos, nunca valores. Cada consulta feita
// aqui também é registrada na trilha pela API (routers/governanca.py).
// ─────────────────────────────────────────────────────────────────────────────
import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { apiJson } from "@/lib/api";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import {
  ACOES, ENTIDADES, type FiltrosAuditoria, montarConsulta, paginacao, rotuloAcao, rotuloEntidade, ultimos30Dias,
} from "@/lib/auditoria";
import type { PaginaAuditoria } from "@/types";

const POR_PAGINA = 50;

// No horário de Brasília, o mesmo dos filtros de data (a API usa o mesmo fuso).
function dataHora(iso: string): string {
  return new Date(iso).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "medium", timeZone: "America/Sao_Paulo" });
}

function filtrosIniciais(): FiltrosAuditoria {
  return { ...ultimos30Dias(), acao: "", entidade: "", usuarioId: "", registroId: "" };
}

export default function AuditoriaPage() {
  return (
    <ProtectedRoute perfisPermitidos={["gestor"]}>
      <AuditoriaConteudo />
    </ProtectedRoute>
  );
}

function AuditoriaConteudo() {
  const [rascunho, setRascunho] = useState<FiltrosAuditoria>(filtrosIniciais);
  const [filtros, setFiltros] = useState<FiltrosAuditoria>(rascunho);
  const [pagina, setPagina] = useState(1);
  const [dados, setDados] = useState<PaginaAuditoria | null>(null);
  const [erro, setErro] = useState("");
  const [carregando, setCarregando] = useState(false);
  // Só a última requisição vale: uma resposta antiga que chegue depois é descartada.
  const ultimaRequisicao = useRef(0);

  const carregar = useCallback(async (f: FiltrosAuditoria, p: number) => {
    const esta = ++ultimaRequisicao.current;
    setCarregando(true);
    try {
      const resposta = await apiJson<PaginaAuditoria>(`/governanca/auditoria?${montarConsulta(f, p, POR_PAGINA)}`);
      if (esta !== ultimaRequisicao.current) return;
      setDados(resposta);
      setErro("");
    } catch (e) {
      if (esta !== ultimaRequisicao.current) return;
      setDados(null);
      setErro(e instanceof Error ? e.message : "Erro ao consultar a trilha.");
    } finally {
      if (esta === ultimaRequisicao.current) setCarregando(false);
    }
  }, []);

  useEffect(() => { void carregar(filtros, pagina); }, [carregar, filtros, pagina]);

  function aplicar(e: FormEvent) {
    e.preventDefault();
    setPagina(1);
    setFiltros({ ...rascunho });
  }

  function limpar() {
    const novos = filtrosIniciais();
    setRascunho(novos);
    setPagina(1);
    setFiltros(novos);
  }

  const campo = (nome: keyof FiltrosAuditoria) => ({
    value: rascunho[nome],
    onChange: (e: { target: { value: string } }) => setRascunho((r) => ({ ...r, [nome]: e.target.value })),
  });

  const pag = dados ? paginacao(dados.total, dados.pagina, dados.por_pagina) : null;

  return (
    <main className="container">
      <h1>Trilha de auditoria</h1>
      <p className="muted">
        Somente leitura. Mostra quem criou, alterou, excluiu, entrou no sistema ou leu dados pessoais, quando e de qual
        IP. A trilha guarda só os <strong>nomes</strong> dos campos alterados, nunca os valores. Cada consulta feita
        aqui também fica registrada na própria trilha. Os eventos são guardados por 24 meses.
      </p>

      <form className="card" onSubmit={aplicar} style={{ marginBottom: 16 }} aria-label="Filtros da trilha">
        <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))", gap: 12 }}>
          <label style={{ display: "grid", gap: 4 }}>
            <span>De</span>
            <input type="date" className="input" required {...campo("inicio")} />
          </label>
          <label style={{ display: "grid", gap: 4 }}>
            <span>Até</span>
            <input type="date" className="input" required {...campo("fim")} />
          </label>
          <label style={{ display: "grid", gap: 4 }}>
            <span>Ação</span>
            <select className="input" {...campo("acao")}>
              <option value="">Todas</option>
              {ACOES.map((a) => <option key={a} value={a}>{rotuloAcao(a)}</option>)}
            </select>
          </label>
          <label style={{ display: "grid", gap: 4 }}>
            <span>Entidade</span>
            <select className="input" {...campo("entidade")}>
              <option value="">Todas</option>
              {ENTIDADES.map((e) => <option key={e} value={e}>{rotuloEntidade(e)}</option>)}
            </select>
          </label>
          <label style={{ display: "grid", gap: 4 }}>
            <span>Id do usuário</span>
            <input className="input" inputMode="numeric" {...campo("usuarioId")} />
          </label>
          <label style={{ display: "grid", gap: 4 }}>
            <span>Id do registro</span>
            <input className="input" inputMode="numeric" {...campo("registroId")} />
          </label>
        </div>
        <div style={{ display: "flex", gap: 8, marginTop: 12 }}>
          <button className="button" type="submit" disabled={carregando}>
            {carregando ? "Consultando…" : "Consultar"}
          </button>
          <button className="button secondary" type="button" onClick={limpar}>Limpar filtros</button>
        </div>
      </form>

      {erro && <div className="card" role="alert" style={{ color: "var(--danger)", marginBottom: 16 }}>{erro}</div>}

      {dados && pag && (
        <>
          <p className="muted" style={{ fontSize: 13 }}>
            {dados.total} evento(s) · {pag.texto}
          </p>
          <div style={{ overflowX: "auto" }}>
            <table className="table">
              <thead>
                <tr>
                  <th>Data e hora</th>
                  <th>Autor</th>
                  <th>Ação</th>
                  <th>Entidade</th>
                  <th>Registro</th>
                  <th>Campos</th>
                  <th>IP</th>
                </tr>
              </thead>
              <tbody>
                {dados.itens.length === 0 && (
                  <tr><td colSpan={7} className="muted">Nenhum evento com esses filtros.</td></tr>
                )}
                {dados.itens.map((e) => (
                  <tr key={e.id}>
                    <td style={{ whiteSpace: "nowrap" }}>{dataHora(e.ocorrido_em)}</td>
                    <td>{e.usuario_id === null ? <span className="muted">Sistema</span> : `${e.usuario_nome ?? "—"} (#${e.usuario_id})`}</td>
                    <td>{rotuloAcao(e.acao)}</td>
                    <td>{rotuloEntidade(e.entidade)}</td>
                    <td>{e.registro_id ?? "—"}</td>
                    <td>{e.campos.length ? e.campos.join(", ") : "—"}</td>
                    <td>{e.ip ?? "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div style={{ display: "flex", gap: 8, alignItems: "center", marginTop: 12 }}>
            <button className="button secondary" disabled={!pag.temAnterior || carregando}
                    onClick={() => setPagina((p) => p - 1)}>
              Anterior
            </button>
            <span className="muted" style={{ fontSize: 13 }}>{pag.texto}</span>
            <button className="button secondary" disabled={!pag.temProxima || carregando}
                    onClick={() => setPagina((p) => p + 1)}>
              Próxima
            </button>
          </div>
        </>
      )}
    </main>
  );
}

"use client";
// ─────────────────────────────────────────────────────────────────────────────
// Central de Serviços (passo svc-3; COBIT DSS02/APO09) e fila de pedidos do titular (priv-8).
//   • todos: abrir chamado e acompanhar os próprios, com a situação do SLA;
//   • gestor: vê e trata todos; rh: vê e acompanha os chamados LGPD;
//   • gestor e rh: atendem os pedidos do titular (a API registra cada leitura da fila).
// A autorização é da API (routers/chamados.py e routers/privacidade.py); a tela só esconde
// o que o perfil não pode fazer.
// ─────────────────────────────────────────────────────────────────────────────
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { apiJson } from "@/lib/api";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { useAuth } from "@/contexts/AuthContext";
import {
  ROTULO_PRIORIDADE, ROTULO_RELACAO, ROTULO_STATUS, ROTULO_STATUS_SOLICITACAO, ROTULO_TIPO, ROTULO_TIPO_SOLICITACAO,
  STATUS_ENCERRADOS, STATUS_FILA_ABERTA, podeTratar, situacaoSla, statusDisponiveis, veFilaTitular,
} from "@/lib/chamados";
import type {
  Chamado, PrioridadeChamado, SolicitacaoTitular, StatusChamado, StatusSolicitacao, Usuario,
} from "@/types";

const COR_BADGE = { verde: "verde", amarelo: "amarelo", vermelho: "vermelho", neutro: "" } as const;

function dataHora(iso: string | null): string {
  return iso ? new Date(iso).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" }) : "—";
}

export default function ChamadosPage() {
  return (
    <ProtectedRoute perfisPermitidos={["gestor", "operador", "rh"]}>
      <ChamadosConteudo />
    </ProtectedRoute>
  );
}

function ChamadosConteudo() {
  const { usuario } = useAuth();
  const perfil = usuario?.perfil ?? "operador";
  const atendeTitular = veFilaTitular(perfil);

  const [chamados, setChamados] = useState<Chamado[]>([]);
  const [responsaveis, setResponsaveis] = useState<Usuario[]>([]);
  const [filtroStatus, setFiltroStatus] = useState("");
  const [soAtrasados, setSoAtrasados] = useState(false);
  const [erro, setErro] = useState("");
  const [sucesso, setSucesso] = useState("");
  const [agora, setAgora] = useState(() => Date.now());

  const carregar = useCallback(async () => {
    const params = new URLSearchParams();
    if (filtroStatus) params.set("status", filtroStatus);
    if (soAtrasados) params.set("fora_do_sla", "true");
    try {
      setChamados(await apiJson<Chamado[]>(`/chamados${params.size ? `?${params}` : ""}`));
      setAgora(Date.now());
      setErro("");
    } catch (e) {
      setErro(e instanceof Error ? e.message : "Erro ao carregar chamados.");
    }
  }, [filtroStatus, soAtrasados]);

  useEffect(() => { void carregar(); }, [carregar]);

  useEffect(() => {
    // só o gestor atribui responsável (a lista de usuários é exclusiva dele na API)
    if (perfil !== "gestor") return;
    apiJson<Usuario[]>("/core/usuarios")
      .then((us) => setResponsaveis(us.filter((u) => u.ativo && (u.perfil === "gestor" || u.perfil === "rh"))))
      .catch(() => setResponsaveis([]));
  }, [perfil]);

  // estável: é dependência da carga da fila do titular, e cada leitura da fila vai para a trilha
  const avisar = useCallback((e?: string, s?: string) => { setErro(e ?? ""); setSucesso(s ?? ""); }, []);

  return (
    <main className="container">
      <h1>Central de Serviços</h1>
      <p className="muted">
        Abra um chamado para relatar um problema (incidente), pedir algo (requisição) ou tirar uma dúvida. O prazo de
        atendimento depende da prioridade.
      </p>

      {erro && <p className="error" role="alert">{erro}</p>}
      {sucesso && <p className="success" role="status">{sucesso}</p>}

      <NovoChamado aoAbrir={async (numero) => { avisar(undefined, `Chamado ${numero} aberto.`); await carregar(); }}
                   aoFalhar={(m) => avisar(m)} />

      <h2 className="section-title">
        {perfil === "gestor" ? "Todos os chamados" : perfil === "rh" ? "Meus chamados e chamados LGPD" : "Meus chamados"}
      </h2>
      <div className="actions" style={{ marginBottom: 12, gap: 12, alignItems: "center" }}>
        <label>
          Situação{" "}
          <select className="select" style={{ width: "auto" }} value={filtroStatus} onChange={(e) => setFiltroStatus(e.target.value)}>
            <option value="">Todas</option>
            {(Object.keys(ROTULO_STATUS) as StatusChamado[]).map((s) => <option key={s} value={s}>{ROTULO_STATUS[s]}</option>)}
          </select>
        </label>
        <label>
          <input type="checkbox" checked={soAtrasados} onChange={(e) => setSoAtrasados(e.target.checked)} /> Só fora do prazo
        </label>
      </div>

      <table className="table">
        <thead>
          <tr><th>Número</th><th>Título</th><th>Tipo</th><th>Prioridade</th><th>Situação</th><th>Prazo</th><th>Ações</th></tr>
        </thead>
        <tbody>
          {chamados.length === 0 && (
            <tr><td colSpan={7} className="muted" style={{ textAlign: "center", padding: 20 }}>Nenhum chamado.</td></tr>
          )}
          {chamados.map((c) => {
            const sla = situacaoSla(c.status, c.prazo_sla, c.resolvido_em, agora);
            return (
              <tr key={c.id}>
                <td><strong>{c.numero ?? "—"}</strong></td>
                <td>
                  {c.titulo}
                  <div className="muted" style={{ fontSize: 12 }}>{c.descricao}</div>
                  {c.solucao && <div style={{ fontSize: 12, marginTop: 4 }}><strong>Solução:</strong> {c.solucao}</div>}
                </td>
                <td>{ROTULO_TIPO[c.tipo]}</td>
                {/* o prazo do LGPD é o legal (15 dias), não o da prioridade */}
                <td>{c.tipo === "lgpd" ? "Prazo legal (15 dias)" : ROTULO_PRIORIDADE[c.prioridade]}</td>
                <td>{ROTULO_STATUS[c.status]}</td>
                <td>
                  <span className={`badge ${COR_BADGE[sla.cor]}`}>{sla.texto}</span>
                  <div className="muted" style={{ fontSize: 12 }}>{dataHora(c.prazo_sla)}</div>
                </td>
                <td>
                  {podeTratar(perfil, c.tipo) && !STATUS_ENCERRADOS.has(c.status) ? (
                    <TratarChamado chamado={c} responsaveis={responsaveis}
                                   aoSalvar={async () => { avisar(undefined, `Chamado ${c.numero} atualizado.`); await carregar(); }}
                                   aoFalhar={(m) => avisar(m)} />
                  ) : <span className="muted">—</span>}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>

      {atendeTitular && <FilaTitular aoMudar={carregar} avisar={avisar} />}
    </main>
  );
}

// ─── Abrir chamado ───────────────────────────────────────────────────────────
function NovoChamado({ aoAbrir, aoFalhar }: { aoAbrir: (numero: string) => Promise<void>; aoFalhar: (m: string) => void }) {
  const [titulo, setTitulo] = useState("");
  const [descricao, setDescricao] = useState("");
  const [tipo, setTipo] = useState("incidente");
  const [prioridade, setPrioridade] = useState<PrioridadeChamado>("media");
  const [enviando, setEnviando] = useState(false);

  async function enviar(e: FormEvent) {
    e.preventDefault();
    setEnviando(true);
    try {
      const c = await apiJson<Chamado>("/chamados", {
        method: "POST",
        body: JSON.stringify({ titulo, descricao, tipo, prioridade }),
      });
      setTitulo(""); setDescricao("");
      await aoAbrir(c.numero ?? "");
    } catch (ex) {
      aoFalhar(ex instanceof Error ? ex.message : "Não foi possível abrir o chamado.");
    } finally {
      setEnviando(false);
    }
  }

  return (
    <section className="card">
      <h2>Abrir chamado</h2>
      <form className="form" onSubmit={enviar}>
        <label>Título<input className="input" value={titulo} onChange={(e) => setTitulo(e.target.value)} minLength={3} maxLength={160} required /></label>
        <label>
          Descrição (não inclua dados pessoais, como CPF ou dados de candidatos)
          <textarea className="textarea" value={descricao} onChange={(e) => setDescricao(e.target.value)} minLength={10} maxLength={4000} required />
        </label>
        <div className="actions" style={{ gap: 12 }}>
          <label>
            Tipo
            <select className="select" value={tipo} onChange={(e) => setTipo(e.target.value)}>
              <option value="incidente">Incidente (algo parou ou deu erro)</option>
              <option value="requisicao">Requisição (pedido de acesso, ajuste, cadastro)</option>
              <option value="duvida">Dúvida</option>
            </select>
          </label>
          <label>
            Prioridade
            <select className="select" value={prioridade} onChange={(e) => setPrioridade(e.target.value as PrioridadeChamado)}>
              {(Object.keys(ROTULO_PRIORIDADE) as PrioridadeChamado[]).map((p) => <option key={p} value={p}>{ROTULO_PRIORIDADE[p]}</option>)}
            </select>
          </label>
        </div>
        <button className="button" type="submit" disabled={enviando}>{enviando ? "Abrindo…" : "Abrir chamado"}</button>
      </form>
    </section>
  );
}

// ─── Tratar chamado (gestor; rh só lgpd) ─────────────────────────────────────
function TratarChamado({ chamado, responsaveis, aoSalvar, aoFalhar }: {
  chamado: Chamado; responsaveis: Usuario[]; aoSalvar: () => Promise<void>; aoFalhar: (m: string) => void;
}) {
  const opcoes = statusDisponiveis(chamado.tipo);
  const podeAtribuir = responsaveis.length > 0;
  const [status, setStatus] = useState<StatusChamado | "">("");
  const [solucao, setSolucao] = useState("");
  const [responsavel, setResponsavel] = useState("");
  const encerrando = status === "resolvido" || status === "cancelado";

  async function salvar(e: FormEvent) {
    e.preventDefault();
    const corpo: Record<string, unknown> = {};
    if (status) corpo.status = status;
    if (solucao) corpo.solucao = solucao;
    if (responsavel) corpo.responsavel_id = Number(responsavel);
    if (!Object.keys(corpo).length) return;
    try {
      await apiJson(`/chamados/${chamado.id}`, { method: "PUT", body: JSON.stringify(corpo) });
      setStatus(""); setSolucao(""); setResponsavel("");
      await aoSalvar();
    } catch (ex) {
      aoFalhar(ex instanceof Error ? ex.message : "Não foi possível atualizar o chamado.");
    }
  }

  if (opcoes.length === 0 && !podeAtribuir) {
    return <span className="muted" style={{ fontSize: 12 }}>Andamento pelo pedido do titular, abaixo.</span>;
  }

  return (
    <form onSubmit={salvar} style={{ display: "grid", gap: 6, minWidth: 220 }}>
      {opcoes.length > 0 ? (
        <select className="select" aria-label={`Novo status do chamado ${chamado.numero}`} value={status}
                onChange={(e) => setStatus(e.target.value as StatusChamado)}>
          <option value="">Mudar situação…</option>
          {opcoes.filter((s) => s !== chamado.status).map((s) => <option key={s} value={s}>{ROTULO_STATUS[s]}</option>)}
        </select>
      ) : (
        <span className="muted" style={{ fontSize: 12 }}>Andamento pelo pedido do titular, abaixo.</span>
      )}
      {encerrando && (
        <textarea className="textarea" aria-label="Solução" placeholder="Solução (obrigatória)" value={solucao}
                  onChange={(e) => setSolucao(e.target.value)} required />
      )}
      {podeAtribuir && (
        <select className="select" aria-label={`Responsável pelo chamado ${chamado.numero}`} value={responsavel}
                onChange={(e) => setResponsavel(e.target.value)}>
          <option value="">Responsável…</option>
          {responsaveis.filter((u) => u.perfil === "gestor" || chamado.tipo === "lgpd")
            .map((u) => <option key={u.id} value={u.id}>{u.nome}</option>)}
        </select>
      )}
      <button className="button" type="submit">Salvar</button>
    </form>
  );
}

// ─── Fila de pedidos do titular (gestor, rh) ─────────────────────────────────
function FilaTitular({ aoMudar, avisar }: { aoMudar: () => Promise<void>; avisar: (e?: string, s?: string) => void }) {
  const [pedidos, setPedidos] = useState<SolicitacaoTitular[]>([]);
  const [respostas, setRespostas] = useState<Record<number, string>>({});

  const carregar = useCallback(async () => {
    try {
      // Só os pedidos em aberto: os encerrados não precisam chegar ao navegador (art. 6º III).
      // A API filtra um status por vez (uma leitura registrada para cada) — ver Backlog do svc-3.
      const listas = await Promise.all(
        STATUS_FILA_ABERTA.map((s) => apiJson<SolicitacaoTitular[]>(`/privacidade/solicitacoes?status=${s}`)),
      );
      setPedidos(listas.flat().sort((a, b) => a.prazo_resposta.localeCompare(b.prazo_resposta)));
    } catch (e) {
      avisar(e instanceof Error ? e.message : "Erro ao carregar os pedidos do titular.");
    }
  }, [avisar]);

  useEffect(() => { void carregar(); }, [carregar]);

  async function mudar(p: SolicitacaoTitular, status: StatusSolicitacao) {
    const resposta = respostas[p.id]?.trim();
    if ((status === "atendida" || status === "recusada") &&
        !window.confirm(`Encerrar o pedido ${p.protocolo} como "${ROTULO_STATUS_SOLICITACAO[status]}"? Não dá para reabrir.`)) {
      return;
    }
    try {
      await apiJson(`/privacidade/solicitacoes/${p.id}`, {
        method: "PUT",
        body: JSON.stringify(resposta ? { status, resposta } : { status }),
      });
      avisar(undefined, `Pedido ${p.protocolo} atualizado.`);
      await carregar();
      await aoMudar();   // o chamado LGPD acompanha o pedido
    } catch (e) {
      avisar(e instanceof Error ? e.message : "Não foi possível atualizar o pedido.");
    }
  }

  const abertos = pedidos;

  return (
    <section style={{ marginTop: 32 }}>
      <h2 className="section-title">Pedidos do titular (LGPD)</h2>
      <p className="muted" style={{ fontSize: 13 }}>
        Dados pessoais de quem fez o pedido: use só para atendê-lo. Cada abertura desta lista fica registrada. Prazo
        legal de resposta: 15 dias.
      </p>
      {abertos.length === 0 && <p className="muted">Nenhum pedido em aberto.</p>}
      <div className="grid">
        {abertos.map((p) => (
          <article className="card" key={p.id}>
            <h3 style={{ marginBottom: 4 }}>{p.protocolo} — {ROTULO_TIPO_SOLICITACAO[p.tipo]}</h3>
            <p className="muted" style={{ fontSize: 13, marginBottom: 8 }}>
              Prazo: <strong>{new Date(`${p.prazo_resposta}T12:00:00`).toLocaleDateString("pt-BR")}</strong> · {ROTULO_STATUS_SOLICITACAO[p.status]}
            </p>
            <p style={{ fontSize: 14 }}><strong>{p.nome}</strong> ({ROTULO_RELACAO[p.relacao]}) — {p.email}</p>
            <p style={{ fontSize: 14, whiteSpace: "pre-wrap" }}>{p.mensagem}</p>
            <textarea className="textarea" aria-label={`Resposta ao pedido ${p.protocolo}`}
                      placeholder="Resposta ao titular (obrigatória para recusar)"
                      value={respostas[p.id] ?? p.resposta ?? ""}
                      onChange={(e) => setRespostas((r) => ({ ...r, [p.id]: e.target.value }))} />
            <div className="actions" style={{ marginTop: 8 }}>
              {p.status === "aberta" && <button className="button" onClick={() => mudar(p, "em_atendimento")}>Em atendimento</button>}
              <button className="button" onClick={() => mudar(p, "atendida")}>Atendido</button>
              <button className="button" onClick={() => mudar(p, "recusada")}>Recusar</button>
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}

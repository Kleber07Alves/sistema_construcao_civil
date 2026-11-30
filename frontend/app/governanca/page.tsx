"use client";
// ─────────────────────────────────────────────────────────────────────────────
// Painel de Governança (passo svc-5; COBIT MEA01, EDM01; docs/governanca/02-bsc.md §7–§8).
// Mostra os indicadores do BSC do mês escolhido, agrupados por perspectiva, com meta e situação.
// Base da pauta fixa do comitê. Só o gestor: a API (routers/governanca.py) recusa os demais perfis;
// a tela só evita mostrar o que não será servido.
// ─────────────────────────────────────────────────────────────────────────────
import { useCallback, useEffect, useRef, useState } from "react";
import { apiJson } from "@/lib/api";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import {
  COR_SITUACAO, ROTULO_SITUACAO, agruparPorPerspectiva, formatarValor, mesAtual, periodoDoMes, resumoDetalhe,
  resumoSituacoes,
} from "@/lib/governanca";
import type { Indicador, PainelIndicadores, SituacaoIndicador } from "@/types";

const NEUTRO = { background: "#e2e8f0", color: "#334155" };
const ORDEM_RESUMO: SituacaoIndicador[] = ["na_meta", "fora_da_meta", "acompanhamento", "sem_dados"];
// Calculados sobre o estado atual do banco (02-bsc.md §7, "foto"), não sobre o período.
const FOTO_DO_MOMENTO = ["C-01", "P-04", "AP-01", "L-02", "L-03"];

function dataBr(iso: string): string {
  const [a, m, d] = iso.split("-");
  return `${d}/${m}/${a}`;
}

function Selo({ situacao }: { situacao: SituacaoIndicador }) {
  const cor = COR_SITUACAO[situacao];
  return (
    <span className={`badge ${cor}`} style={cor ? undefined : NEUTRO}>
      {ROTULO_SITUACAO[situacao]}
    </span>
  );
}

export default function GovernancaPage() {
  return (
    <ProtectedRoute perfisPermitidos={["gestor"]}>
      <GovernancaConteudo />
    </ProtectedRoute>
  );
}

function GovernancaConteudo() {
  const [mes, setMes] = useState(() => mesAtual());
  const [painel, setPainel] = useState<PainelIndicadores | null>(null);
  const [erro, setErro] = useState("");
  const [carregando, setCarregando] = useState(false);

  // Só a última requisição vale: ao trocar o mês depressa, uma resposta antiga que chegue depois é descartada.
  const ultimaRequisicao = useRef(0);

  const carregar = useCallback(async (alvo: string) => {
    const periodo = periodoDoMes(alvo);
    if (!periodo) {
      setErro("Escolha um mês válido.");
      return;
    }
    const esta = ++ultimaRequisicao.current;
    setCarregando(true);
    try {
      const params = new URLSearchParams({ inicio: periodo.inicio, fim: periodo.fim });
      const resposta = await apiJson<PainelIndicadores>(`/governanca/indicadores?${params}`);
      if (esta !== ultimaRequisicao.current) return;
      setPainel(resposta);
      setErro("");
    } catch (e) {
      if (esta !== ultimaRequisicao.current) return;
      setPainel(null);
      setErro(e instanceof Error ? e.message : "Erro ao carregar os indicadores.");
    } finally {
      if (esta === ultimaRequisicao.current) setCarregando(false);
    }
  }, []);

  useEffect(() => { void carregar(mes); }, [carregar, mes]);

  const resumo = painel ? resumoSituacoes(painel.indicadores) : null;
  const grupos = painel ? agruparPorPerspectiva(painel.indicadores) : [];

  return (
    <main className="container">
      <h1>Painel de Governança</h1>
      <p className="muted">
        Indicadores do Balanced Scorecard calculados pelo sistema. Quando não há base para o cálculo, o indicador
        aparece como <strong>sem dados</strong>, nunca como zero. Indicadores sem meta numérica ficam em{" "}
        <strong>acompanhamento</strong>. Os indicadores manuais (pesquisas, custos, incidentes de segurança) são
        apresentados no comitê.
      </p>

      <div className="card" style={{ display: "flex", gap: 16, alignItems: "end", flexWrap: "wrap", marginBottom: 16 }}>
        <label style={{ display: "grid", gap: 4 }}>
          <span>Mês</span>
          <input
            type="month"
            className="input"
            value={mes}
            onChange={(e) => e.target.value && setMes(e.target.value)}
          />
        </label>
        <button className="button secondary" onClick={() => void carregar(mes)} disabled={carregando}>
          {carregando ? "Atualizando…" : "Atualizar"}
        </button>
        {painel && (
          <span className="muted" style={{ fontSize: 13 }}>
            Período {dataBr(painel.periodo.inicio)} a {dataBr(painel.periodo.fim)} · calculado em{" "}
            {new Date(painel.gerado_em).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" })}
          </span>
        )}
      </div>

      {erro && <div className="card" role="alert" style={{ color: "var(--danger)", marginBottom: 16 }}>{erro}</div>}

      {resumo && (
        <div className="grid" style={{ marginBottom: 24 }} aria-label="Resumo por situação">
          {ORDEM_RESUMO.map((s) => (
            <div className="card" key={s}>
              <Selo situacao={s} />
              <div style={{ fontSize: 28, fontWeight: 700, marginTop: 8 }}>{resumo[s]}</div>
            </div>
          ))}
        </div>
      )}

      {grupos.map(({ perspectiva, itens }) => (
        <section key={perspectiva} style={{ marginBottom: 24 }}>
          <h2>{perspectiva}</h2>
          <div className="grid">
            {itens.map((i) => <CartaoIndicador key={i.id} item={i} />)}
          </div>
        </section>
      ))}

      <p className="muted" style={{ fontSize: 13 }}>
        {FOTO_DO_MOMENTO.join(", ")} são uma foto do momento e não dependem do mês escolhido. Definições e fontes:{" "}
        <code>docs/governanca/02-bsc.md</code>, §7.
      </p>
    </main>
  );
}

function CartaoIndicador({ item }: { item: Indicador }) {
  const detalhe = resumoDetalhe(item);
  return (
    <article className="card" aria-label={`${item.id} ${item.nome}`}>
      <div style={{ display: "flex", justifyContent: "space-between", gap: 8, alignItems: "start" }}>
        <span className="muted" style={{ fontSize: 12, fontWeight: 700 }}>{item.id}</span>
        <Selo situacao={item.situacao} />
      </div>
      <h3 style={{ margin: "8px 0", fontSize: 16 }}>{item.nome}</h3>
      <div style={{ fontSize: 26, fontWeight: 700 }}>{formatarValor(item.valor, item.unidade)}</div>
      <div className="muted" style={{ fontSize: 13, marginTop: 6 }}>Meta: {item.meta}</div>
      {detalhe && <div className="muted" style={{ fontSize: 12, marginTop: 6 }}>{detalhe}</div>}
    </article>
  );
}

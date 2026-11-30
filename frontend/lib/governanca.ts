// frontend/lib/governanca.ts — regras de exibição do Painel de Governança (passo svc-5; COBIT MEA01).
// Funções puras, com teste em governanca.test.mjs. Os números e a situação vêm prontos da API
// (backend/app/services/indicadores.py); aqui só se formata, agrupa e resume.
// Só `import type` (apagado na execução): o teste roda direto no Node.
import type { Indicador, PeriodoIndicador, SituacaoIndicador } from "@/types";

export const ROTULO_SITUACAO: Record<SituacaoIndicador, string> = {
  na_meta: "Na meta",
  fora_da_meta: "Fora da meta",
  sem_dados: "Sem dados",
  acompanhamento: "Acompanhamento",
};

/** Classe do `.badge` (globals.css). Sem dados e acompanhamento ficam neutros: não são alerta nem acerto. */
export const COR_SITUACAO: Record<SituacaoIndicador, "verde" | "vermelho" | ""> = {
  na_meta: "verde",
  fora_da_meta: "vermelho",
  sem_dados: "",
  acompanhamento: "",
};

/** Ordem das perspectivas no BSC (02-bsc.md §3–§5): negócio, TI e conformidade. */
export const ORDEM_PERSPECTIVAS = [
  "Financeira", "Clientes", "Processos", "Aprendizado", "Orientação ao usuário", "Conformidade",
] as const;

const NUMERO = new Intl.NumberFormat("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const INTEIRO = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 0 });

/** Valor com unidade, em pt-BR. `null` (sem dados) vira "—", nunca "0". */
export function formatarValor(valor: number | null, unidade: string): string {
  if (valor === null || !Number.isFinite(valor)) return "—";
  if (unidade === "%") return `${NUMERO.format(valor)}%`;
  const numero = Number.isInteger(valor) ? INTEIRO.format(valor) : NUMERO.format(valor);
  return unidade ? `${numero} ${unidade}` : numero;
}

/** "AAAA-MM" → primeiro e último dia do mês. Inválido → null. */
export function periodoDoMes(mes: string): PeriodoIndicador | null {
  const m = /^(\d{4})-(0[1-9]|1[0-2])$/.exec(mes);
  if (!m) return null;
  const ano = Number(m[1]);
  const numMes = Number(m[2]);
  const ultimo = new Date(Date.UTC(ano, numMes, 0)).getUTCDate();
  return { inicio: `${m[1]}-${m[2]}-01`, fim: `${m[1]}-${m[2]}-${String(ultimo).padStart(2, "0")}` };
}

/** Mês corrente no horário de Brasília (o mesmo critério da API), como "AAAA-MM". */
export function mesAtual(agora: number = Date.now()): string {
  const partes = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Sao_Paulo", year: "numeric", month: "2-digit" })
    .formatToParts(new Date(agora));
  const ano = partes.find((p) => p.type === "year")?.value;
  const mes = partes.find((p) => p.type === "month")?.value;
  return `${ano}-${mes}`;
}

/** Agrupa por perspectiva na ordem do BSC; perspectivas desconhecidas vão para o fim, na ordem em que chegaram. */
export function agruparPorPerspectiva(indicadores: Indicador[]): Array<{ perspectiva: string; itens: Indicador[] }> {
  const grupos = new Map<string, Indicador[]>();
  for (const i of indicadores) grupos.set(i.perspectiva, [...(grupos.get(i.perspectiva) ?? []), i]);
  const posicao = (p: string) => {
    const k = (ORDEM_PERSPECTIVAS as readonly string[]).indexOf(p);
    return k === -1 ? ORDEM_PERSPECTIVAS.length : k;
  };
  return Array.from(grupos.entries())
    .map(([perspectiva, itens], chegada) => ({ perspectiva, itens, chegada }))
    .sort((a, b) => posicao(a.perspectiva) - posicao(b.perspectiva) || a.chegada - b.chegada)
    .map(({ perspectiva, itens }) => ({ perspectiva, itens }));
}

/** Quantos indicadores em cada situação (para o resumo do topo). */
export function resumoSituacoes(indicadores: Indicador[]): Record<SituacaoIndicador, number> {
  const total: Record<SituacaoIndicador, number> = { na_meta: 0, fora_da_meta: 0, sem_dados: 0, acompanhamento: 0 };
  for (const i of indicadores) total[i.situacao] += 1;
  return total;
}

const ROTULO_PRIORIDADE: Record<string, string> = { critica: "Crítica", alta: "Alta", media: "Média", baixa: "Baixa" };

/**
 * Linha de detalhe de T-04 (horas por prioridade) e L-04 (maior número de acessos ante a média).
 * O L-04 mostra só o id do funcionário — o nome fica de fora (minimização; o gestor consulta se precisar).
 */
export function resumoDetalhe(item: Indicador): string | null {
  const d = item.detalhe;
  if (!d) return null;
  if (item.id === "T-04" && d.por_prioridade_horas && typeof d.por_prioridade_horas === "object") {
    const partes = Object.entries(d.por_prioridade_horas as Record<string, number>)
      .map(([p, h]) => `${ROTULO_PRIORIDADE[p] ?? p}: ${formatarValor(h, "h")}`);
    return partes.length ? partes.join(" · ") : null;
  }
  if (item.id === "L-04" && d.por_usuario_id && typeof d.por_usuario_id === "object") {
    const contagens = Object.entries(d.por_usuario_id as Record<string, number>);
    if (!contagens.length) return null;
    const [usuario, maior] = contagens.reduce((a, b) => (b[1] > a[1] ? b : a));
    const media = typeof d.media === "number" ? formatarValor(d.media, "") : "—";
    return `${contagens.length} usuário(s) · maior: ${maior} (usuário #${usuario}) · média: ${media}`;
  }
  return null;
}

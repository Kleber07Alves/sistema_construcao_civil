// frontend/lib/chamados.ts — regras de exibição da Central de Serviços e da fila do titular (svc-3).
// Funções puras, com teste em chamados.test.mjs. A autorização de verdade é da API
// (backend/app/routers/chamados.py e privacidade.py); aqui só se decide o que mostrar.
// Só `import type` (apagado na execução): o teste roda direto no Node.
import type {
  PerfilUsuario, PrioridadeChamado, RelacaoTitular, StatusChamado, StatusSolicitacao, TipoChamado, TipoSolicitacao,
} from "@/types";

export const ROTULO_STATUS: Record<StatusChamado, string> = {
  aberto: "Aberto",
  em_atendimento: "Em atendimento",
  aguardando: "Aguardando",
  resolvido: "Resolvido",
  cancelado: "Cancelado",
};

export const ROTULO_PRIORIDADE: Record<PrioridadeChamado, string> = {
  baixa: "Baixa (7 dias)",
  media: "Média (3 dias)",
  alta: "Alta (24 h)",
  critica: "Crítica (8 h)",
};

export const ROTULO_TIPO: Record<TipoChamado, string> = {
  incidente: "Incidente",
  requisicao: "Requisição",
  duvida: "Dúvida",
  lgpd: "LGPD (titular)",
};

export const ROTULO_STATUS_SOLICITACAO: Record<StatusSolicitacao, string> = {
  aberta: "Aberto",
  em_atendimento: "Em atendimento",
  atendida: "Atendido",
  recusada: "Recusado",
};

export const ROTULO_TIPO_SOLICITACAO: Record<TipoSolicitacao, string> = {
  acesso: "Acesso aos dados",
  correcao: "Correção",
  eliminacao: "Eliminação",
  portabilidade: "Portabilidade",
  revogacao_consentimento: "Revogação do consentimento",
  revisao_decisao: "Revisão de decisão",
  informacao: "Informação sobre compartilhamento",
  outro: "Outro",
};

export const ROTULO_RELACAO: Record<RelacaoTitular, string> = {
  candidato: "candidato",
  funcionario: "funcionário",
  fornecedor: "fornecedor",
  outro: "outro",
};

export const STATUS_ENCERRADOS: ReadonlySet<StatusChamado> = new Set<StatusChamado>(["resolvido", "cancelado"]);

export type SituacaoSla = { texto: string; cor: "verde" | "amarelo" | "vermelho" | "neutro" };

const HORA = 3_600_000;

/**
 * Lê um instante ISO da API. Sem fuso (o SQLite do ambiente local devolve assim), trata como
 * UTC, que é como o backend grava — senão o navegador leria como hora local (3 h de diferença).
 */
export function instante(iso: string): number {
  const temFuso = /[zZ]$|[+-]\d{2}:?\d{2}$/.test(iso);
  return Date.parse(temFuso ? iso : `${iso}Z`);
}

/** Situação do prazo para exibir. `agora` em milissegundos (Date.now()). */
export function situacaoSla(
  status: StatusChamado,
  prazoSla: string,
  resolvidoEm: string | null,
  agora: number,
): SituacaoSla {
  if (status === "cancelado") return { texto: "Cancelado (fora do SLA)", cor: "neutro" };
  const prazo = instante(prazoSla);
  if (resolvidoEm) {
    return instante(resolvidoEm) <= prazo
      ? { texto: "Resolvido no prazo", cor: "verde" }
      : { texto: "Resolvido com atraso", cor: "vermelho" };
  }
  const restante = prazo - agora;
  if (restante < 0) return { texto: `Atrasado há ${formatarDuracao(-restante)}`, cor: "vermelho" };
  if (restante <= 24 * HORA) return { texto: `Vence em ${formatarDuracao(restante)}`, cor: "amarelo" };
  return { texto: `Vence em ${formatarDuracao(restante)}`, cor: "verde" };
}

export function formatarDuracao(ms: number): string {
  const horas = Math.floor(ms / HORA);
  if (horas < 1) return "menos de 1 h";
  if (horas < 48) return `${horas} h`;
  return `${Math.floor(horas / 24)} dias`;
}

/** Espelho da regra da API: gestor trata qualquer chamado; rh só os do tipo lgpd. */
export function podeTratar(perfil: PerfilUsuario, tipo: TipoChamado): boolean {
  return perfil === "gestor" || (perfil === "rh" && tipo === "lgpd");
}

/** Status que a tela oferece. No lgpd o andamento segue o pedido do titular: nenhum. */
export function statusDisponiveis(tipo: TipoChamado): StatusChamado[] {
  return tipo === "lgpd" ? [] : ["aberto", "em_atendimento", "aguardando", "resolvido", "cancelado"];
}

/** Quem vê a fila de pedidos do titular (dados pessoais): gestor (encarregado) e rh. */
export function veFilaTitular(perfil: PerfilUsuario): boolean {
  return perfil === "gestor" || perfil === "rh";
}

/** Status da fila que a tela pede à API (minimização: encerrados não são baixados). */
export const STATUS_FILA_ABERTA: StatusSolicitacao[] = ["aberta", "em_atendimento"];

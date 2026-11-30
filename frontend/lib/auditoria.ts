// frontend/lib/auditoria.ts — regras de exibição da consulta da trilha de auditoria (passo aud-4; A-04).
// Funções puras, com teste em auditoria.test.mjs. A autorização e os filtros de verdade são da API
// (backend/app/routers/governanca.py); aqui só se rotula, monta a consulta e calcula a paginação.
// Só `import type` (apagado na execução): o teste roda direto no Node.
import type { AcaoAuditoria } from "@/types";

/** Uma entrada por ação de `AcaoAuditoria` (backend/app/models/auditoria.py); o teste confere que batem. */
export const ROTULO_ACAO: Record<AcaoAuditoria, string> = {
  criar: "Criou",
  alterar: "Alterou",
  excluir: "Excluiu",
  login: "Entrou no sistema",
  login_falhou: "Login recusado",
  logout: "Saiu do sistema",
  visualizou_curriculo: "Viu currículo",
  listou_candidatos: "Listou candidatos",
  viu_ranking: "Viu ranking da vaga",
  exportou_dados: "Exportou dados do titular",
  eliminacao_titular: "Anonimizou a pedido do titular",
  revogacao_titular: "Registrou revogação de consentimento",
  listou_decisoes: "Listou decisões",
  listou_solicitacoes: "Listou pedidos de titulares",
  sla_violado: "SLA violado",
  consultou_auditoria: "Consultou a auditoria",
};

export const ACOES = Object.keys(ROTULO_ACAO) as AcaoAuditoria[];

export const ROTULO_ENTIDADE: Record<string, string> = {
  audit_log: "Trilha de auditoria",
  candidatos: "Candidatos",
  chamados: "Chamados",
  decisoes_candidato: "Decisões sobre candidatos",
  fornecedores: "Fornecedores",
  historico_entregas: "Histórico de entregas",
  obras: "Obras",
  pedidos: "Pedidos",
  solicitacoes_titular: "Pedidos de titulares",
  usuarios: "Usuários",
  vagas: "Vagas",
};

export const ENTIDADES = Object.keys(ROTULO_ENTIDADE);

/** Rótulo da ação; uma ação nova ainda sem rótulo aparece crua (nunca some da tela). */
export function rotuloAcao(acao: string): string {
  return (ROTULO_ACAO as Record<string, string>)[acao] ?? acao;
}

export function rotuloEntidade(entidade: string): string {
  return ROTULO_ENTIDADE[entidade] ?? entidade;
}

export interface FiltrosAuditoria {
  inicio: string;      // AAAA-MM-DD
  fim: string;
  acao: string;        // "" = todas
  entidade: string;
  usuarioId: string;   // texto do campo; só dígitos entram na consulta
  registroId: string;
}

/** Monta a query string; campos vazios ou ids que não são inteiros positivos ficam de fora. */
export function montarConsulta(f: FiltrosAuditoria, pagina: number, porPagina: number): string {
  const p = new URLSearchParams();
  if (f.inicio) p.set("inicio", f.inicio);
  if (f.fim) p.set("fim", f.fim);
  if (f.acao) p.set("acao", f.acao);
  if (f.entidade) p.set("entidade", f.entidade);
  if (/^[1-9]\d*$/.test(f.usuarioId.trim())) p.set("usuario_id", f.usuarioId.trim());
  if (/^[1-9]\d*$/.test(f.registroId.trim())) p.set("registro_id", f.registroId.trim());
  p.set("pagina", String(pagina));
  p.set("por_pagina", String(porPagina));
  return p.toString();
}

/** Total de páginas (mínimo 1) e se há anterior/próxima. */
export function paginacao(total: number, pagina: number, porPagina: number) {
  const paginas = Math.max(1, Math.ceil(total / porPagina));
  return { paginas, temAnterior: pagina > 1, temProxima: pagina < paginas, texto: `Página ${pagina} de ${paginas}` };
}

/** Período padrão da API: os últimos 30 dias até hoje, em Brasília. */
export function ultimos30Dias(agora: number = Date.now()): { inicio: string; fim: string } {
  const fmt = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Sao_Paulo", year: "numeric", month: "2-digit", day: "2-digit" });
  const fim = fmt.format(new Date(agora));
  const [a, m, d] = fim.split("-").map(Number);
  const inicio = new Date(Date.UTC(a, m - 1, d - 29)).toISOString().slice(0, 10);
  return { inicio, fim };
}

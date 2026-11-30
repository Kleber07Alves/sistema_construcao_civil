// frontend/types/index.ts
// ─────────────────────────────────────────────────────────────────────────────
// Fonte única de tipos TypeScript compartilhados pelo frontend.
// ─────────────────────────────────────────────────────────────────────────────

// =============================================================================
// Autenticação e controle de acesso
// =============================================================================

/** Perfis espelhados do backend (models.py → PerfilUsuario). */
export type PerfilUsuario = "gestor" | "operador" | "rh";

/** Dados do usuário mantidos em memória após o login. */
export interface UsuarioLogado {
  nome: string;
  perfil: PerfilUsuario;
}

/**
 * Payload da resposta de POST /auth/login. O frontend usa só nome e perfil: a sessão
 * vai no cookie HttpOnly (A-20); o token do corpo existe para clientes de API.
 */
export interface LoginResponse {
  perfil: PerfilUsuario;
  nome: string;
}

/** Payload de GET /auth/sessao (quem está logado, pelo cookie). */
export type SessaoAtual = UsuarioLogado;

// =============================================================================
// Core — Obras e Usuários
// =============================================================================

export type StatusObra    = "planejada" | "em_andamento" | "concluida" | "pausada";
export type PrioridadeObra = "alta" | "media" | "baixa";

export interface Obra {
  id: number;
  nome: string;
  endereco: string;
  status: StatusObra;
  prioridade: PrioridadeObra;
  data_inicio: string | null;
}

export interface Usuario {
  id: number;
  nome: string;
  email: string;
  perfil: PerfilUsuario;
  ativo: boolean;
}

// =============================================================================
// Módulo Logístico
// =============================================================================

export type StatusPedido = "pendente" | "entregue" | "atrasado";
export type NivelAlerta  = "vermelho" | "amarelo" | "verde";

export interface Fornecedor {
  id: number;
  nome: string;
  contato: string;
  media_atraso_dias: number;
  taxa_atraso: number;
  total_pedidos: number;
  desvio_atraso_dias: number;
  observacao: string | null;
}

export interface Pedido {
  id: number;
  data_pedido: string;
  data_prevista: string;
  data_real_entrega: string | null;
  tipo_insumo: string;
  fornecedor_id: number;
  obra_id: number;
  prioridade: PrioridadeObra;
  status: StatusPedido;
  prob_atraso: number;
  nivel_alerta: NivelAlerta;
  texto_alerta: string;
  observacao: string | null;
}

export interface Alerta {
  pedido_id: number;
  obra: string;
  fornecedor: string;
  tipo_insumo: string;
  prioridade: PrioridadeObra;
  data_prevista: string;
  prob_atraso: number;
  nivel_alerta: NivelAlerta;
  texto_alerta: string;
}

export interface DashboardLogistico {
  total_pedidos_ativos: number;
  alertas_vermelhos: number;
  alertas_amarelos: number;
  alertas_verdes: number;
  alertas: Alerta[];
  fornecedores: Fornecedor[];
}

// =============================================================================
// Módulo de RH
// =============================================================================

export type StatusVaga = "aberta" | "pausada" | "encerrada";

export interface Vaga {
  id: number;
  titulo: string;
  tipo_obra: string;
  requisitos: string;
  habilidades: string;
  status: StatusVaga;
}

/** Candidato em listagens — sem o texto do currículo (minimização, A-14). */
export interface Candidato {
  id: number;
  nome: string;
  email: string;
  cargo: string | null;
  experiencia_anos: number;
  habilidades: string;
  resumo: string | null;
}

/** GET /rh/candidatos/{id} — único retorno com o currículo (gestor, rh). */
export interface CandidatoDetalhe extends Candidato {
  curriculo_texto: string | null;
}

/** Candidato no ranking: só o que a tela exibe. */
export interface CandidatoRanking {
  id: number;
  nome: string;
  cargo: string | null;
  experiencia_anos: number;
}

export interface RankingCandidato {
  candidato: CandidatoRanking;
  score: number;          // sugestão; a decisão é humana (priv-7)
  motivos: string[];
  decisao_atual?: "aprovado" | "reprovado" | null;  // última decisão registrada para a vaga
}
// =============================================================================
// Central de Serviços (svc-1, svc-3) e canal do titular (priv-8)
// =============================================================================

export type StatusChamado = "aberto" | "em_atendimento" | "aguardando" | "resolvido" | "cancelado";
export type PrioridadeChamado = "baixa" | "media" | "alta" | "critica";
export type TipoChamado = "incidente" | "requisicao" | "duvida" | "lgpd";

export interface Chamado {
  id: number;
  numero: string | null;
  titulo: string;
  descricao: string;
  tipo: TipoChamado;
  prioridade: PrioridadeChamado;
  status: StatusChamado;
  aberto_em: string;
  prazo_sla: string;
  resolvido_em: string | null;
  solucao: string | null;
  solicitante_id: number | null;
  responsavel_id: number | null;
  solicitacao_titular_id: number | null;
  dentro_do_sla: boolean | null;   // null para cancelado (fora de T-03/T-04)
}

export type StatusSolicitacao = "aberta" | "em_atendimento" | "atendida" | "recusada";
export type RelacaoTitular = "candidato" | "funcionario" | "fornecedor" | "outro";
export type TipoSolicitacao =
  | "acesso" | "correcao" | "eliminacao" | "portabilidade"
  | "revogacao_consentimento" | "revisao_decisao" | "informacao" | "outro";

export interface SolicitacaoTitular {
  id: number;
  protocolo: string | null;
  nome: string;
  email: string;
  relacao: RelacaoTitular;
  tipo: TipoSolicitacao;
  mensagem: string;
  status: StatusSolicitacao;
  prazo_resposta: string;
  resposta: string | null;
  recebida_em: string;
  encerrada_em: string | null;
}

// ─── Governança: indicadores do BSC (svc-4 API, svc-5 tela) ───────────────────
export type SituacaoIndicador = "na_meta" | "fora_da_meta" | "sem_dados" | "acompanhamento";

export interface PeriodoIndicador {
  inicio: string;            // AAAA-MM-DD
  fim:    string;
}

export interface Indicador {
  id:          string;
  nome:        string;
  perspectiva: string;
  valor:       number | null; // null = sem dados (nunca zero)
  meta:        string;
  unidade:     string;
  situacao:    SituacaoIndicador;
  periodo:     PeriodoIndicador;
  detalhe?:    Record<string, unknown> | null;
}

export interface PainelIndicadores {
  periodo:     PeriodoIndicador;
  gerado_em:   string;
  indicadores: Indicador[];
}

// ─── Governança: trilha de auditoria (aud-4) ──────────────────────────────────
export type AcaoAuditoria =
  | "criar" | "alterar" | "excluir" | "login" | "login_falhou" | "logout"
  | "visualizou_curriculo" | "listou_candidatos" | "viu_ranking"
  | "exportou_dados" | "eliminacao_titular" | "revogacao_titular"
  | "listou_decisoes" | "listou_solicitacoes" | "sla_violado" | "consultou_auditoria";

export interface EventoAuditoria {
  id:           number;
  ocorrido_em:  string;          // ISO com fuso (UTC)
  usuario_id:   number | null;
  usuario_nome: string | null;   // null = sistema
  acao:         string;
  entidade:     string;
  registro_id:  number | null;
  campos:       string[];        // só nomes de campos, nunca valores
  ip:           string | null;
}

export interface PaginaAuditoria {
  total:      number;
  pagina:     number;
  por_pagina: number;
  periodo:    PeriodoIndicador;
  itens:      EventoAuditoria[];
}

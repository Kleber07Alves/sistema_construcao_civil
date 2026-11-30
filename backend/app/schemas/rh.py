"""Schemas do domínio de RH — Vagas, Candidatos e Ranking."""
from datetime import date, datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator

from ..models import BaseLegalCandidato, DecisaoSelecao, StatusVaga


# =============================================================================
# Vaga
# =============================================================================

class VagaBase(BaseModel):
    titulo:      str
    tipo_obra:   str
    requisitos:  str
    habilidades: str
    status:      StatusVaga = StatusVaga.aberta


class VagaCriar(VagaBase):
    pass


class VagaSaida(VagaBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


class VagaAtualizar(BaseModel):
    """
    Atualização parcial de vaga.
    O campo status permite mover a vaga entre os estados do ciclo de vida:
    aberta → pausada → encerrada.
    """
    titulo:      str | None        = None
    tipo_obra:   str | None        = None
    requisitos:  str | None        = None
    habilidades: str | None        = None
    status:      StatusVaga | None = None


# =============================================================================
# Candidato
# =============================================================================

class CandidatoBase(BaseModel):
    nome:             str
    cargo:            str | None = None
    experiencia_anos: float      = 0.0
    habilidades:      str        = ""


# Tamanhos das colunas em models/rh.py: acima disso o Postgres recusa o INSERT
# (erro 500). Valem para o cadastro JSON e para o upload, que usa este schema.
TAMANHO_MAX_NOME = 160
TAMANHO_MAX_EMAIL = 180
TAMANHO_MAX_CARGO = 120
# Texto colado no cadastro JSON: cerca de 100 páginas. Evita prender uma thread com um corpo gigante.
TAMANHO_MAX_CURRICULO_TEXTO = 200_000


class CandidatoCriar(CandidatoBase):
    nome:            Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=TAMANHO_MAX_NOME)]
    email:           EmailStr
    cargo:           Annotated[str, StringConstraints(strip_whitespace=True, max_length=TAMANHO_MAX_CARGO)] | None = None
    curriculo_texto: Annotated[str, StringConstraints(max_length=TAMANHO_MAX_CURRICULO_TEXTO)] = ""
    # Consentimento para o banco de talentos (art. 7º I): estende a retenção para
    # consentimento + 12 meses (lgpd/05, P-13). Sem ele, coleta + 6 meses.
    consentimento_banco_talentos: bool = False

    @field_validator("email")
    @classmethod
    def _email_cabe_na_coluna(cls, valor: str) -> str:
        if len(valor) > TAMANHO_MAX_EMAIL:
            raise ValueError(f"E-mail com mais de {TAMANHO_MAX_EMAIL} caracteres.")
        return valor


class CandidatoSaida(CandidatoBase):
    """
    Candidato em listagens e respostas de criação — SEM o texto do currículo
    (minimização, LGPD art. 6º III; achado A-14). O currículo só sai no detalhe.
    """
    model_config = ConfigDict(from_attributes=True)
    id:     int
    # str (e não EmailStr) na saída: registros antigos (anteriores à validação
    # do upload) podem ter e-mail inválido, e isso derrubaria a listagem inteira.
    email:  str
    resumo: str | None = None
    # Por que e até quando o dado é tratado (A-18) — não são dados pessoais novos.
    coletado_em:                     date
    base_legal:                      BaseLegalCandidato
    retencao_ate:                    date
    consentimento_banco_talentos_em: datetime | None = None


class CandidatoDetalhe(CandidatoSaida):
    """Detalhe de um candidato, com o currículo — GET /rh/candidatos/{id} (gestor, rh)."""
    curriculo_texto: str | None = None


# =============================================================================
# Direitos do titular (priv-6; LGPD art. 18)
# =============================================================================

TAMANHO_MAX_HABILIDADES = 2_000


class CandidatoCorrigir(BaseModel):
    """
    Correção a pedido do titular (art. 18 III). Só os campos enviados mudam. Base legal, prazo,
    consentimento e currículo não entram: o cliente não escolhe base nem prazo, e o currículo
    é refeito por um novo upload.
    """
    nome:             Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=TAMANHO_MAX_NOME)] | None = None
    email:            EmailStr | None = None
    cargo:            Annotated[str, StringConstraints(strip_whitespace=True, max_length=TAMANHO_MAX_CARGO)] | None = None
    experiencia_anos: float | None = Field(default=None, ge=0, le=80)
    habilidades:      Annotated[str, StringConstraints(strip_whitespace=True, max_length=TAMANHO_MAX_HABILIDADES)] | None = None

    @field_validator("email")
    @classmethod
    def _email_cabe_na_coluna(cls, valor: str | None) -> str | None:
        if valor is not None and len(valor) > TAMANHO_MAX_EMAIL:
            raise ValueError(f"E-mail com mais de {TAMANHO_MAX_EMAIL} caracteres.")
        return valor

    @field_validator("nome", "email", "experiencia_anos", "habilidades")
    @classmethod
    def _sem_nulo(cls, valor):
        # null explícito em campo obrigatório no banco seria erro 500
        if valor is None:
            raise ValueError("Não pode ser nulo.")
        return valor


# =============================================================================
# Decisão humana (priv-7; LGPD art. 20)
# =============================================================================

TAMANHO_MIN_JUSTIFICATIVA = 10
TAMANHO_MAX_JUSTIFICATIVA = 2_000


class DecisaoCriar(BaseModel):
    decisao:       DecisaoSelecao
    justificativa: Annotated[str, StringConstraints(
        strip_whitespace=True, min_length=TAMANHO_MIN_JUSTIFICATIVA, max_length=TAMANHO_MAX_JUSTIFICATIVA)]
    revisao_de_id: int | None = None   # revisão a pedido do titular (art. 20)


class DecisaoSaida(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
    id:               int
    candidato_id:     int
    vaga_id:          int
    decisao:          DecisaoSelecao
    score_no_momento: float
    justificativa:    str | None = None     # nula depois da anonimização (lgpd/05 §4)
    revisao_de_id:    int | None = None
    responsavel_id:   int | None = Field(default=None, validation_alias="criado_por_id")
    decidido_em:      datetime = Field(validation_alias="criado_em")


class CandidatoExportacao(CandidatoDetalhe):
    """Acesso e portabilidade (art. 18 II e V): tudo o que o sistema guarda do candidato."""
    anonimizado_em: datetime | None = None
    decisoes:       list[DecisaoSaida] = []
    exportado_em:   datetime


class ResultadoRevogacao(BaseModel):
    anonimizado:  bool
    retencao_ate: date



# =============================================================================
# Ranking
# =============================================================================

class CandidatoRanking(BaseModel):
    """Só o que a tela de ranking exibe (A-14): sem e-mail, habilidades, resumo ou currículo."""
    model_config = ConfigDict(from_attributes=True)
    id:               int
    nome:             str
    cargo:            str | None = None
    experiencia_anos: float      = 0.0


class RankingCandidato(BaseModel):
    candidato: CandidatoRanking
    score:     float          # sugestão do sistema; a decisão é humana (priv-7)
    motivos:   list[str]
    decisao_atual: DecisaoSelecao | None = None   # última decisão registrada para esta vaga

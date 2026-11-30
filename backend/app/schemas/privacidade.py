"""Schemas das solicitações do titular (passo priv-8; LGPD arts. 18 e 19)."""
from __future__ import annotations

from datetime import date, datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator

from ..models import RelacaoTitular, StatusSolicitacao, TipoSolicitacao

TAMANHO_MAX_NOME = 160
TAMANHO_MAX_EMAIL = 180
TAMANHO_MIN_MENSAGEM = 10
TAMANHO_MAX_MENSAGEM = 2_000
TAMANHO_MAX_RESPOSTA = 4_000


class SolicitacaoCriar(BaseModel):
    nome:     Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=TAMANHO_MAX_NOME)]
    email:    EmailStr
    relacao:  RelacaoTitular
    tipo:     TipoSolicitacao
    mensagem: Annotated[str, StringConstraints(strip_whitespace=True, min_length=TAMANHO_MIN_MENSAGEM, max_length=TAMANHO_MAX_MENSAGEM)]
    # Armadilha anti-robô: o campo fica escondido na página; pessoas não o preenchem. Nome que o
    # preenchimento automático do navegador não reconhece (não é "site"/"url").
    apelido_extra: Annotated[str, StringConstraints(max_length=200)] = ""

    @field_validator("email")
    @classmethod
    def _email_cabe_na_coluna(cls, valor: str) -> str:
        if len(valor) > TAMANHO_MAX_EMAIL:
            raise ValueError(f"E-mail com mais de {TAMANHO_MAX_EMAIL} caracteres.")
        return valor


class SolicitacaoRecebida(BaseModel):
    """Resposta pública: só o protocolo e o prazo — nunca os dados enviados."""
    protocolo:      str
    prazo_resposta: date


class SolicitacaoSaida(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id:             int
    protocolo:      str | None = None   # gerado após o flush; nulo só em linha incompleta
    nome:           str
    email:          str
    relacao:        RelacaoTitular
    tipo:           TipoSolicitacao
    mensagem:       str
    status:         StatusSolicitacao
    prazo_resposta: date
    resposta:       str | None = None
    recebida_em:    datetime = Field(validation_alias="criado_em")
    encerrada_em:   datetime | None = None


class SolicitacaoAtualizar(BaseModel):
    status:   StatusSolicitacao
    resposta: Annotated[str, StringConstraints(strip_whitespace=True, max_length=TAMANHO_MAX_RESPOSTA)] | None = None

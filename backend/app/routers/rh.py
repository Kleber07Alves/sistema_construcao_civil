# backend/app/routers/rh.py
"""
Router do Módulo de RH — Vagas e Candidatos.

CRUD completo adicionado nesta versão:
  Vagas:      PUT /{id} (atualização parcial), DELETE /{id} (hard-delete)
  Candidatos: direitos do titular (priv-6; LGPD art. 18) — DELETE /{id} anonimiza (não apaga),
              PUT /{id} corrige, GET /{id}/exportar exporta, POST /{id}/revogar-consentimento
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile
from pydantic import ValidationError
from sqlalchemy.orm import Session

from ..auth import exigir_perfis, usuario_atual
from ..database import get_db
from ..models import Candidato, DecisaoCandidato, PerfilUsuario, Usuario, Vaga
from ..schemas.rh import TAMANHO_MAX_CURRICULO_TEXTO
from ..schemas import (
    CandidatoCorrigir,
    CandidatoCriar,
    CandidatoDetalhe,
    CandidatoExportacao,
    CandidatoSaida,
    DecisaoCriar,
    DecisaoSaida,
    RankingCandidato,
    ResultadoRevogacao,
    VagaAtualizar,
    VagaCriar,
    VagaSaida,
)
from ..models import AcaoAuditoria
from ..services.auditoria import registrar_acesso
from ..services.privacidade import anonimizar_candidato, registrar_tratamento, revogar_consentimento
from ..services.rh_nlp import _normalizar_lista, calcular_score, gerar_resumo_local, extrair_texto_pdf, mascarar_dados_pessoais, processar_curriculo

router = APIRouter(prefix="/rh", tags=["Módulo de RH"])

# Limite de upload de currículo — evita esgotar a memória do container
# (o arquivo inteiro é lido em memória para o PyMuPDF processar).
TAMANHO_MAX_CURRICULO = 5 * 1024 * 1024  # 5 MB
TAMANHO_BLOCO_LEITURA = 64 * 1024
ASSINATURA_PDF = b"%PDF-"


async def _ler_com_limite(arquivo: UploadFile) -> bytearray:
    """
    Lê o upload em blocos e para assim que passar do limite (A-08), sem montar
    na aplicação um buffer maior que o permitido. O Starlette já recebeu o corpo
    (em arquivo temporário acima de 1 MB); um limite de tamanho no proxy ou no
    servidor completaria a proteção.
    """
    conteudo = bytearray()
    while bloco := await arquivo.read(TAMANHO_BLOCO_LEITURA):
        conteudo += bloco
        if len(conteudo) > TAMANHO_MAX_CURRICULO:
            raise HTTPException(
                status_code=413,
                detail="Arquivo muito grande. O limite para currículos é 5 MB.",
            )
    return conteudo


# =============================================================================
# Vagas
# =============================================================================

@router.get("/vagas", response_model=list[VagaSaida])
def listar_vagas(
    db: Session = Depends(get_db),
    _: Usuario = Depends(usuario_atual),
):
    return db.query(Vaga).order_by(Vaga.id).all()


@router.post("/vagas", response_model=VagaSaida, status_code=201)
def criar_vaga(
    dados: VagaCriar,
    db: Session = Depends(get_db),
    _: Usuario = Depends(exigir_perfis(PerfilUsuario.gestor, PerfilUsuario.rh)),
):
    vaga = Vaga(**dados.model_dump())
    db.add(vaga)
    db.commit()
    db.refresh(vaga)
    return vaga


@router.put("/vagas/{vaga_id}", response_model=VagaSaida)
def atualizar_vaga(
    vaga_id: int,
    dados: VagaAtualizar,
    db: Session = Depends(get_db),
    _: Usuario = Depends(exigir_perfis(PerfilUsuario.gestor, PerfilUsuario.rh)),
):
    """
    Atualização parcial de vaga.

    Uso principal: mudar o status do ciclo de vida da vaga:
      {"status": "pausada"}    — suspende temporariamente
      {"status": "encerrada"}  — fecha definitivamente (mantém histórico)

    Para remover o registro fisicamente, use DELETE após encerrar.
    """
    vaga = db.get(Vaga, vaga_id)
    if not vaga:
        raise HTTPException(status_code=404, detail="Vaga não encontrada.")

    for campo, valor in dados.model_dump(exclude_unset=True).items():
        setattr(vaga, campo, valor)

    db.commit()
    db.refresh(vaga)
    return vaga


@router.delete("/vagas/{vaga_id}", status_code=204)
def excluir_vaga(
    vaga_id: int,
    db: Session = Depends(get_db),
    _: Usuario = Depends(exigir_perfis(PerfilUsuario.gestor, PerfilUsuario.rh)),
) -> Response:
    """
    Hard-delete de vaga — só sem decisões registradas sobre candidatos.

    `decisoes_candidato.vaga_id` referencia a vaga (priv-7): com decisão, a resposta é 409,
    porque apagar a vaga apagaria a prova da decisão humana (LGPD art. 20). Encerre a vaga.

    Fluxo recomendado antes de excluir:
      1. PUT /vagas/{id} com {"status": "encerrada"}
      2. DELETE /vagas/{id}  ← este endpoint
    """
    vaga = db.get(Vaga, vaga_id)
    if not vaga:
        raise HTTPException(status_code=404, detail="Vaga não encontrada.")
    # Apagar a vaga apagaria a prova das decisões sobre candidatos (priv-7; art. 20).
    if db.query(DecisaoCandidato.id).filter(DecisaoCandidato.vaga_id == vaga_id).first():
        raise HTTPException(
            status_code=409,
            detail="A vaga tem decisões registradas sobre candidatos: encerre-a em vez de excluir.",
        )

    db.delete(vaga)
    db.commit()
    return Response(status_code=204)


# =============================================================================
# Candidatos
# =============================================================================

@router.get("/candidatos", response_model=list[CandidatoSaida])
def listar_candidatos(
    db: Session = Depends(get_db),
    # Dados pessoais de pessoas externas: só quem conduz a seleção (A-02, LGPD art. 6º III).
    _: Usuario = Depends(exigir_perfis(PerfilUsuario.gestor, PerfilUsuario.rh)),
):
    registrar_acesso(db, AcaoAuditoria.listou_candidatos, "candidatos")  # leitura registrada (aud-3)
    # Anonimizados não aparecem: foram eliminados a pedido ou pelo prazo (priv-5, priv-6).
    return db.query(Candidato).filter(Candidato.anonimizado_em.is_(None)).order_by(Candidato.id).all()


@router.get("/candidatos/{candidato_id}", response_model=CandidatoDetalhe)
def obter_candidato(
    candidato_id: int,
    db: Session = Depends(get_db),
    _: Usuario = Depends(exigir_perfis(PerfilUsuario.gestor, PerfilUsuario.rh)),
):
    """Único ponto que devolve o texto do currículo (minimização, A-14)."""
    candidato = db.get(Candidato, candidato_id)
    if not candidato:
        raise HTTPException(status_code=404, detail="Candidato não encontrado.")
    registrar_acesso(db, AcaoAuditoria.visualizou_curriculo, "candidatos", candidato.id)  # aud-3; L-04
    return candidato


@router.post("/candidatos", response_model=CandidatoSaida, status_code=201)
def criar_candidato(
    dados: CandidatoCriar,
    db: Session = Depends(get_db),
    _: Usuario = Depends(exigir_perfis(PerfilUsuario.gestor, PerfilUsuario.rh)),
):
    # Mascarado antes da extração; o texto bruto não é guardado (A-15).
    curriculo = mascarar_dados_pessoais(dados.curriculo_texto)
    processado = processar_curriculo(dados.nome, curriculo or dados.habilidades)
    candidato = Candidato(
        nome=dados.nome,
        email=dados.email,
        cargo=dados.cargo or processado.cargo,
        experiencia_anos=dados.experiencia_anos or processado.experiencia_anos,
        habilidades=dados.habilidades or ", ".join(processado.habilidades),
        curriculo_texto=curriculo,
        resumo=processado.resumo,
    )
    registrar_tratamento(candidato, dados.consentimento_banco_talentos)  # base legal e retenção (A-18)
    db.add(candidato)
    db.commit()
    db.refresh(candidato)
    return candidato


@router.post("/candidatos/upload", response_model=CandidatoSaida, status_code=201)
async def upload_curriculo(
    nome: str = Form(...),
    email: str = Form(...),
    arquivo: UploadFile = File(...),
    consentimento_banco_talentos: bool = Form(False),
    db: Session = Depends(get_db),
    _: Usuario = Depends(exigir_perfis(PerfilUsuario.gestor, PerfilUsuario.rh)),
):
    # Mesmo schema do cadastro JSON: nome (1–160), e-mail válido (até 180),
    # normalizado como no login — uma regra só para os dois caminhos.
    try:
        validado = CandidatoCriar(nome=nome, email=email.strip())
    except ValidationError as exc:
        campos = sorted({str(erro["loc"][0]) for erro in exc.errors()})
        raise HTTPException(status_code=422, detail=f"Dados inválidos: {', '.join(campos)}.") from None
    nome, email = validado.nome, validado.email

    if not (arquivo.filename or "").lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Envie um currículo em PDF.")

    conteudo = await _ler_com_limite(arquivo)
    # A extensão é informada pelo cliente; a assinatura vem do conteúdo (A-08).
    if not conteudo.startswith(ASSINATURA_PDF):
        raise HTTPException(status_code=400, detail="O arquivo enviado não é um PDF válido.")

    # PyMuPDF e spaCy são CPU-bound: rodar fora do event loop para não
    # congelar as demais requisições durante o processamento.
    texto = await asyncio.to_thread(extrair_texto_pdf, conteudo)
    if not texto:
        raise HTTPException(status_code=400, detail="Não foi possível extrair texto do PDF.")
    # Mesmo limite do cadastro JSON: o regex do mascaramento segura o GIL, então
    # um texto enorme travaria o event loop mesmo dentro do to_thread.
    if len(texto) > TAMANHO_MAX_CURRICULO_TEXTO:
        raise HTTPException(status_code=400, detail="O currículo tem texto demais para ser processado.")
    # Mascarado antes da extração, fora do event loop; o texto bruto não é guardado (A-15).
    texto = await asyncio.to_thread(mascarar_dados_pessoais, texto)

    dados = await asyncio.to_thread(processar_curriculo, nome, texto)
    candidato = Candidato(
        nome=nome,
        email=email,
        cargo=dados.cargo,
        experiencia_anos=dados.experiencia_anos,
        habilidades=", ".join(dados.habilidades),
        curriculo_texto=texto,
        resumo=dados.resumo,
    )
    registrar_tratamento(candidato, consentimento_banco_talentos)  # base legal e retenção (A-18)
    db.add(candidato)
    db.commit()
    db.refresh(candidato)
    return candidato


@router.delete("/candidatos/{candidato_id}", status_code=204)
def excluir_candidato(
    candidato_id: int,
    db: Session = Depends(get_db),
    _: Usuario = Depends(exigir_perfis(PerfilUsuario.gestor, PerfilUsuario.rh)),
) -> Response:
    """
    Eliminação a pedido do titular (art. 18 VI; lgpd/05 §5): **anonimiza**, não apaga.
    A linha fica como prova de que o pedido foi atendido (base legal, prazo, anonimizado_em) e
    a trilha registra quem atendeu (aud-2). Chamar de novo não muda nada (204).
    """
    candidato = _candidato_ou_404(db, candidato_id)
    if candidato.anonimizado_em is None:
        anonimizar_candidato(candidato)
        db.commit()
        # evento próprio, além do "alterar": prova de que um pedido do titular foi atendido (MEA03)
        registrar_acesso(db, AcaoAuditoria.eliminacao_titular, "candidatos", candidato_id)
    return Response(status_code=204)


@router.put("/candidatos/{candidato_id}", response_model=CandidatoSaida)
def corrigir_candidato(
    candidato_id: int,
    dados: CandidatoCorrigir,
    db: Session = Depends(get_db),
    _: Usuario = Depends(exigir_perfis(PerfilUsuario.gestor, PerfilUsuario.rh)),
):
    """Correção a pedido do titular (art. 18 III). A trilha guarda só os nomes dos campos (aud-2)."""
    candidato = _candidato_ativo_ou_409(db, candidato_id)
    mudancas = dados.model_dump(exclude_unset=True)
    for campo, valor in mudancas.items():
        setattr(candidato, campo, valor)
    if mudancas:
        # O resumo cita nome, cargo, experiência e habilidades: refeito com os dados corrigidos
        # para o dado inexato não continuar guardado (art. 6º V).
        candidato.resumo = gerar_resumo_local(
            candidato.nome, candidato.cargo, candidato.experiencia_anos or 0.0,
            _normalizar_lista(candidato.habilidades or ""),
        )
    db.commit()
    db.refresh(candidato)
    return candidato


@router.get("/candidatos/{candidato_id}/exportar", response_model=CandidatoExportacao)
def exportar_candidato(
    candidato_id: int,
    response: Response,
    db: Session = Depends(get_db),
    _: Usuario = Depends(exigir_perfis(PerfilUsuario.gestor, PerfilUsuario.rh)),
):
    """Acesso e portabilidade (art. 18 II e V): tudo o que o sistema guarda, em JSON para download."""
    candidato = _candidato_ou_404(db, candidato_id)
    registrar_acesso(db, AcaoAuditoria.exportou_dados, "candidatos", candidato.id)
    response.headers["Content-Disposition"] = f'attachment; filename="candidato-{candidato.id}.json"'
    response.headers["Cache-Control"] = "no-store"  # traz o currículo: não guardar em cache
    return CandidatoExportacao(
        **CandidatoDetalhe.model_validate(candidato).model_dump(),
        anonimizado_em=candidato.anonimizado_em,
        decisoes=[DecisaoSaida.model_validate(d) for d in candidato.decisoes],
        exportado_em=datetime.now(timezone.utc),
    )


@router.post("/candidatos/{candidato_id}/revogar-consentimento", response_model=ResultadoRevogacao)
def revogar_consentimento_candidato(
    candidato_id: int,
    db: Session = Depends(get_db),
    _: Usuario = Depends(exigir_perfis(PerfilUsuario.gestor, PerfilUsuario.rh)),
):
    """Revogação do consentimento do banco de talentos (art. 18 IX; art. 8º §5º)."""
    candidato = _candidato_ativo_ou_409(db, candidato_id)
    if candidato.consentimento_banco_talentos_em is None:
        raise HTTPException(status_code=409, detail="Este candidato não tem consentimento registrado.")
    anonimizado = revogar_consentimento(candidato)
    db.commit()
    registrar_acesso(db, AcaoAuditoria.revogacao_titular, "candidatos", candidato_id)  # prova do atendimento
    db.refresh(candidato)
    return ResultadoRevogacao(anonimizado=anonimizado, retencao_ate=candidato.retencao_ate)


def _candidato_ou_404(db: Session, candidato_id: int) -> Candidato:
    candidato = db.get(Candidato, candidato_id)
    if not candidato:
        raise HTTPException(status_code=404, detail="Candidato não encontrado.")
    return candidato


def _candidato_ativo_ou_409(db: Session, candidato_id: int) -> Candidato:
    candidato = _candidato_ou_404(db, candidato_id)
    if candidato.anonimizado_em is not None:
        raise HTTPException(status_code=409, detail="Candidato anonimizado: não há mais dados a alterar.")
    return candidato


# =============================================================================
# Ranking e busca avançada
# =============================================================================

@router.get("/vagas/{vaga_id}/ranking", response_model=list[RankingCandidato])
def ranking_vaga(
    vaga_id: int,
    response: Response,
    db: Session = Depends(get_db),
    _: Usuario = Depends(exigir_perfis(PerfilUsuario.gestor, PerfilUsuario.rh)),
):
    vaga = db.get(Vaga, vaga_id)
    if not vaga:
        raise HTTPException(status_code=404, detail="Vaga não encontrada.")
    # Antes de carregar os candidatos: o commit do registro expiraria todos eles (aud-3).
    registrar_acesso(db, AcaoAuditoria.viu_ranking, "vagas", vaga.id)

    # Anonimizados não entram: não há como contatar a pessoa (A-18; lgpd/05 §4).
    candidatos = db.query(Candidato).filter(Candidato.anonimizado_em.is_(None)).all()
    # Última decisão humana por candidato nesta vaga (uma consulta; a maior id vence).
    decisoes = {
        candidato_id: decisao
        for candidato_id, decisao in db.query(DecisaoCandidato.candidato_id, DecisaoCandidato.decisao)
        .filter(DecisaoCandidato.vaga_id == vaga.id)
        .order_by(DecisaoCandidato.id)
    }
    ranking = [
        RankingCandidato(
            candidato=candidato,
            score=score,
            motivos=motivos,
            decisao_atual=decisoes.get(candidato.id),
        )
        for candidato in candidatos
        for score, motivos in [_score(vaga, candidato)]
    ]
    # Apoio à decisão (A-16; LGPD art. 20): o score sugere, uma pessoa decide e registra.
    response.headers["X-Apoio-Decisao"] = "score e sugestao; a decisao e humana e registrada"
    return sorted(ranking, key=lambda item: item.score, reverse=True)


def _score(vaga: Vaga, candidato: Candidato) -> tuple[float, list[str]]:
    return calcular_score(
        vaga_habilidades=vaga.habilidades,
        vaga_requisitos=vaga.requisitos,
        candidato_habilidades=candidato.habilidades,
        experiencia_anos=candidato.experiencia_anos,
    )


@router.post("/vagas/{vaga_id}/candidatos/{candidato_id}/decisao", response_model=DecisaoSaida, status_code=201)
def registrar_decisao(
    vaga_id: int,
    candidato_id: int,
    dados: DecisaoCriar,
    db: Session = Depends(get_db),
    _: Usuario = Depends(exigir_perfis(PerfilUsuario.gestor, PerfilUsuario.rh)),
):
    """
    Decisão humana sobre o candidato na vaga (A-16; LGPD art. 20; lgpd/02 OT-13). Guarda o score
    sugerido no momento, a decisão, a justificativa e o responsável (criado_por_id).

    Cadeia de revisão: a 1ª decisão vem sem `revisao_de_id`; qualquer decisão seguinte para o
    mesmo candidato e vaga é uma revisão e precisa apontar para a decisão **atual** (409 se não
    apontar; 422 se apontar para outra). Assim não há troca silenciosa nem revisões em árvore.
    Vale em qualquer status da vaga: a revisão a pedido do titular pode chegar depois do encerramento.
    """
    vaga = db.get(Vaga, vaga_id)
    if not vaga:
        raise HTTPException(status_code=404, detail="Vaga não encontrada.")
    candidato = _candidato_ativo_ou_409(db, candidato_id)
    atual = (db.query(DecisaoCandidato.id)
             .filter(DecisaoCandidato.candidato_id == candidato_id, DecisaoCandidato.vaga_id == vaga_id)
             .order_by(DecisaoCandidato.id.desc()).limit(1).scalar())
    if atual is None and dados.revisao_de_id is not None:
        raise HTTPException(status_code=422, detail="Não há decisão anterior deste candidato nesta vaga para revisar.")
    if atual is not None and dados.revisao_de_id is None:
        raise HTTPException(status_code=409, detail="Já existe decisão para este candidato nesta vaga: registre uma revisão (revisao_de_id).")
    if atual is not None and dados.revisao_de_id != atual:
        raise HTTPException(status_code=422, detail="A revisão deve apontar para a decisão atual deste candidato nesta vaga.")
    score, _motivos = _score(vaga, candidato)
    decisao = DecisaoCandidato(
        candidato_id=candidato_id,
        vaga_id=vaga_id,
        decisao=dados.decisao,
        score_no_momento=score,
        justificativa=dados.justificativa,
        revisao_de_id=dados.revisao_de_id,
    )
    db.add(decisao)
    db.commit()
    db.refresh(decisao)
    return decisao


@router.get("/candidatos/{candidato_id}/decisoes", response_model=list[DecisaoSaida])
def listar_decisoes(
    candidato_id: int,
    db: Session = Depends(get_db),
    _: Usuario = Depends(exigir_perfis(PerfilUsuario.gestor, PerfilUsuario.rh)),
):
    candidato = _candidato_ou_404(db, candidato_id)
    # a justificativa é dado pessoal: leitura registrada (aud-3)
    registrar_acesso(db, AcaoAuditoria.listou_decisoes, "candidatos", candidato.id)
    return (db.query(DecisaoCandidato)
            .filter(DecisaoCandidato.candidato_id == candidato_id)
            .order_by(DecisaoCandidato.id).all())

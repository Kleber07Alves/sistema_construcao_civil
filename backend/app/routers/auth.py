from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from ..auth import (
    apagar_cookie_sessao, autenticar_usuario, criar_token, gravar_cookie_sessao, ip_da_requisicao, security,
    usuario_atual,
)
from ..database import get_db
from ..limite_login import limite_login
from ..models import AcaoAuditoria, Usuario
from ..services.auditoria import registrar_evento
from ..schemas import LoginEntrada, SessaoAtual, Token

router = APIRouter(prefix="/auth", tags=["Autenticação"])


@router.post("/login", response_model=Token)
def login(dados: LoginEntrada, request: Request, response: Response, db: Session = Depends(get_db)):
    # A tentativa é contada antes da verificação da senha (reserva atômica):
    # requisições simultâneas não conseguem passar do limite (A-06).
    restante = limite_login.tentativa(dados.email)
    if restante:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Muitas tentativas de login. Tente novamente em alguns minutos.",
            headers={"Retry-After": str(restante)},
        )

    usuario = autenticar_usuario(db, dados.email, dados.senha)
    ip = ip_da_requisicao(request)
    if not usuario:
        # Trilha (aud-2): quem tentou é desconhecido (autor nulo); a conta-alvo, se existir, é o
        # objeto do evento. O e-mail digitado nunca é gravado.
        conta_id = db.query(Usuario.id).filter(Usuario.email == dados.email).scalar()
        registrar_evento(db, AcaoAuditoria.login_falhou, "usuarios", registro_id=conta_id, usuario_id=None, ip=ip)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-mail ou senha inválidos.",
        )

    limite_login.registrar_sucesso(dados.email)
    registrar_evento(db, AcaoAuditoria.login, "usuarios", usuario.id, usuario.id, ip)
    token = criar_token(usuario)
    # O navegador usa o cookie HttpOnly, que o JavaScript não lê (A-20). O token no corpo
    # continua para clientes de API (Bearer); o frontend não o guarda.
    gravar_cookie_sessao(response, token)
    return Token(access_token=token, perfil=usuario.perfil, nome=usuario.nome)


@router.get("/sessao", response_model=SessaoAtual)
def sessao(usuario: Usuario = Depends(usuario_atual)):
    """Quem está logado: o frontend restaura o estado ao recarregar, sem guardar o token (A-20)."""
    return SessaoAtual(nome=usuario.nome, perfil=usuario.perfil)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    request: Request,
    credenciais: HTTPAuthorizationCredentials | None = Depends(security),
    db: Session = Depends(get_db),
):
    """
    Apaga o cookie de sessão. Limite conhecido: o JWT é sem estado, então um token copiado
    antes continua válido até o `exp` (revogação no servidor está no Backlog).

    Com sessão vencida ou conta desativada, responde 401 mas apaga o cookie do mesmo jeito:
    ele é HttpOnly e o frontend não consegue apagá-lo. Sem o cabeçalho de CSRF, 403 sem apagar.
    """
    try:
        usuario = usuario_atual(request, credenciais, db)
    except HTTPException as exc:
        if exc.status_code != status.HTTP_401_UNAUTHORIZED:
            raise
        resposta = JSONResponse({"detail": exc.detail}, status_code=status.HTTP_401_UNAUTHORIZED)
        apagar_cookie_sessao(resposta)
        return resposta
    registrar_evento(db, AcaoAuditoria.logout, "usuarios", usuario.id, usuario.id, ip_da_requisicao(request))
    resposta = Response(status_code=status.HTTP_204_NO_CONTENT)
    apagar_cookie_sessao(resposta)
    return resposta

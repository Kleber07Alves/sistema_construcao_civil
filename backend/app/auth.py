import hashlib
import hmac
import ipaddress
import logging
import re
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from .config import settings
from .database import get_db
from .models.auditoria import CHAVE_IP
from .models.rastreio import CHAVE_USUARIO
from .models import PerfilUsuario, Usuario

# Só algoritmos HMAC: impede que JWT_ALGORITHM=none (ou um algoritmo
# assimétrico com a chave secreta) desligue a verificação da assinatura.
ALGORITMOS_PERMITIDOS = {"HS256", "HS384", "HS512"}
_MAIOR_ID = 2**31 - 1  # faixa do INTEGER do Postgres: fora dela, 401 em vez de erro 500
if settings.jwt_algorithm not in ALGORITMOS_PERMITIDOS:
    raise RuntimeError(
        f"JWT_ALGORITHM inválido: {settings.jwt_algorithm!r}. Use um de {sorted(ALGORITMOS_PERMITIDOS)}."
    )


# auto_error=False: sem Authorization, a sessão pode vir do cookie (A-20).
security = HTTPBearer(auto_error=False)
logger = logging.getLogger(__name__)

# ── Sessão em cookie (achado A-20) ─────────────────────────────────────────
COOKIE_SESSAO = "sessao"
# Cabeçalho exigido quando a sessão vem do cookie e o método altera dados (CSRF):
# um formulário de outro site não envia cabeçalho próprio, e um fetch de outra
# origem com cabeçalho próprio precisa de preflight, que o CORS só libera ao FRONTEND_URL.
CABECALHO_CSRF = "x-requisicao"
VALOR_CSRF = "app"
_METODOS_SEGUROS = {"GET", "HEAD", "OPTIONS"}


_TOKEN_SEGURO_EM_COOKIE = re.compile(r"[A-Za-z0-9_\-.]*")  # JWT: base64url e pontos


def _cabecalho_cookie(valor: str, max_age: int) -> str:
    """
    Set-Cookie montado aqui, e não pelo Response.set_cookie: o Starlette só aceita
    `partitioned=True` no Python 3.14+ (a imagem usa 3.11).
    """
    if not _TOKEN_SEGURO_EM_COOKIE.fullmatch(valor):
        raise ValueError("valor de cookie fora do formato do JWT")
    partes = [f"{COOKIE_SESSAO}={valor}", f"Max-Age={max_age}", "Path=/", "HttpOnly"]
    if settings.cookie_entre_sites:
        # frontend e API em sites diferentes: cookie de terceiro, particionado pelo site do frontend (CHIPS)
        partes += ["Secure", "SameSite=None", "Partitioned"]
    else:
        partes.append("SameSite=Lax")
    return "; ".join(partes)


def gravar_cookie_sessao(response, token: str) -> None:
    response.headers.append("set-cookie", _cabecalho_cookie(token, settings.access_token_expire_minutes * 60))


def apagar_cookie_sessao(response) -> None:
    # mesmos atributos da gravação: o navegador só substitui o cookie com o mesmo nome, caminho e partição
    response.headers.append("set-cookie", _cabecalho_cookie("", 0))


def criar_hash_senha(senha: str) -> str:
    """Cria hash de senha sem dependência externa de bcrypt.

    O formato salvo é: pbkdf2_sha256$iteracoes$salt$hash.
    Essa escolha evita o erro comum do passlib/bcrypt em ambientes Docker recentes.
    """
    salt = secrets.token_hex(16)
    iteracoes = 120_000
    hash_bytes = hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), salt.encode("utf-8"), iteracoes)
    return f"pbkdf2_sha256${iteracoes}${salt}${hash_bytes.hex()}"


def verificar_senha(senha: str, senha_hash: str) -> bool:
    try:
        algoritmo, iteracoes_txt, salt, hash_salvo = senha_hash.split("$", 3)
        if algoritmo != "pbkdf2_sha256":
            return False
        iteracoes = int(iteracoes_txt)
        hash_bytes = hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), salt.encode("utf-8"), iteracoes)
        return hmac.compare_digest(hash_bytes.hex(), hash_salvo)
    except Exception:
        return False


def criar_token(usuario: Usuario) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    # sub = id do usuário (e não o e-mail): o token fica legível no navegador,
    # então não carrega dado pessoal (A-20, minimização).
    payload = {
        "sub": str(usuario.id),
        "exp": expire,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def autenticar_usuario(db: Session, email: str, senha: str) -> Usuario | None:
    usuario = db.query(Usuario).filter(Usuario.email == email).first()
    if not usuario or not usuario.ativo:
        return None
    if not verificar_senha(senha, usuario.senha_hash):
        return None
    return usuario


Rede = ipaddress.IPv4Network | ipaddress.IPv6Network


def _redes_confiaveis(valor: str) -> tuple[Rede, ...]:
    """Lê IP_PROXIES_CONFIAVEIS. Valor inválido impede a subida (melhor que confiar errado)."""
    redes = []
    for item in (p.strip() for p in valor.split(",")):
        if not item:
            continue
        try:
            redes.append(ipaddress.ip_network(item, strict=False))
        except ValueError:
            raise RuntimeError(f"IP_PROXIES_CONFIAVEIS inválido: {item!r}. Use IPs ou redes (ex.: 10.0.0.0/8).") from None
    return tuple(redes)


_CABECALHO_IP = settings.ip_cabecalho_cliente.strip().lower()
_REDES_PROXY = _redes_confiaveis(settings.ip_proxies_confiaveis)


def resolver_ip(par: str | None, cabecalhos, cabecalho: str, redes: tuple[Rede, ...]) -> str | None:
    """
    IP do cliente (achado A-28). O cabeçalho só vale quando o par direto da conexão
    é um proxy confiável; de qualquer outra origem, é ignorado (o cliente pode
    forjá-lo). Valor que não é um único IP válido também é ignorado.
    """
    if not par or not cabecalho or not redes:
        return par
    try:
        endereco_par = ipaddress.ip_address(par)
    except ValueError:
        return par
    if not any(endereco_par in rede for rede in redes):
        return par
    valor = (cabecalhos.get(cabecalho) or "").strip()
    try:
        endereco = ipaddress.ip_address(valor)
    except ValueError:
        endereco = None
    # IPv6 com zone id ("fe80::1%qualquer") é aceito pelo ipaddress e mantém o sufixo:
    # tamanho livre (estoura o String(45)) e chaves infinitas no limitador. Recusado.
    if endereco is None or getattr(endereco, "scope_id", None):
        _avisar_cabecalho_ausente()
        return par
    return endereco.compressed   # sem zone id: no máximo 39 caracteres, cabe no String(45)


_avisado = False


def _avisar_cabecalho_ausente() -> None:
    """Um aviso por processo, sem o IP: o proxy não mandou o cabeçalho, e o limite do titular fica global."""
    global _avisado
    if not _avisado:
        _avisado = True
        logger.warning("Proxy confiável sem %s válido: usando o IP do proxy (ver monitoramento.md, A-28).", _CABECALHO_IP or "cabeçalho")


def ip_da_requisicao(request: Request) -> str | None:
    par = request.client.host if request.client else None
    return resolver_ip(par, request.headers, _CABECALHO_IP, _REDES_PROXY)


def usuario_atual(
    request: Request,
    credenciais: HTTPAuthorizationCredentials | None = Depends(security),
    db: Session = Depends(get_db),
) -> Usuario:
    erro = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token inválido ou expirado.",
    )
    # Bearer (clientes de API, testes) tem precedência; senão, o cookie HttpOnly (navegador, A-20)
    if credenciais is not None:
        token = credenciais.credentials
    else:
        token = request.cookies.get(COOKIE_SESSAO)
        if not token:
            raise erro
        if request.method not in _METODOS_SEGUROS and request.headers.get(CABECALHO_CSRF) != VALOR_CSRF:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Requisição recusada: cabeçalho de origem ausente.",
            )
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["exp", "sub"]},
        )
        usuario_id = int(payload["sub"])
    except (jwt.InvalidTokenError, ValueError) as exc:
        # ValueError: sub não numérico (ex.: token antigo com e-mail) → login de novo.
        raise erro from exc
    if not 0 < usuario_id <= _MAIOR_ID:
        raise erro

    usuario = db.get(Usuario, usuario_id)
    if not usuario or not usuario.ativo:
        raise erro
    # Autor das gravações desta requisição (A-04): o listener de models/rastreio.py lê daqui.
    # O FastAPI reaproveita a mesma sessão (get_db) na dependência e no endpoint.
    db.info[CHAVE_USUARIO] = usuario.id
    db.info[CHAVE_IP] = ip_da_requisicao(request)  # trilha de auditoria (aud-2)
    return usuario


def exigir_perfis(*perfis: PerfilUsuario):
    def regra(usuario: Usuario = Depends(usuario_atual)) -> Usuario:
        if usuario.perfil not in perfis:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Usuário sem permissão para esta ação.",
            )
        return usuario

    return regra

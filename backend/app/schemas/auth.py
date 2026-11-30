# backend/app/schemas/auth.py
"""Schemas de autenticação — Token JWT e payload de login."""
from pydantic import BaseModel, EmailStr

from ..models import PerfilUsuario


class LoginEntrada(BaseModel):
    email: EmailStr
    senha: str


class SessaoAtual(BaseModel):
    """Quem está logado (GET /auth/sessao): o frontend restaura o estado sem guardar o token (A-20)."""
    nome:   str
    perfil: PerfilUsuario


class Token(BaseModel):
    access_token: str
    token_type:   str = "bearer"
    perfil:       PerfilUsuario
    nome:         str
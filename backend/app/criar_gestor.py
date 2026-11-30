"""
criar_gestor.py — Cria o primeiro gestor em um banco sem seed (produção).

Em produção o seed não roda (achado A-01), então o primeiro usuário com perfil
gestor é criado por este comando, executado no shell do serviço:

    python -m app.criar_gestor --nome "Fulano" --email gestor@construtora.com.br

A senha é pedida duas vezes no terminal (não aparece no histórico do shell) ou
lida da variável de ambiente GESTOR_SENHA, definida só na sessão do shell e
apagada logo depois — não a cadastre no painel do serviço.
"""
from __future__ import annotations

import argparse
import getpass
import logging
import os
import sys

from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy.orm import Session

from .auth import criar_hash_senha
from .database import SessionLocal
from .models import PerfilUsuario, Usuario
from .schemas.core import TAMANHO_MIN_SENHA

logger = logging.getLogger(__name__)

# Mesma validação/normalização do login (LoginEntrada.email), para que o
# e-mail gravado seja exatamente o que o login vai comparar.
_validador_email = TypeAdapter(EmailStr)


def criar_gestor_inicial(db: Session, nome: str, email: str, senha: str) -> Usuario:
    """Cria um usuário gestor ativo. Levanta ValueError se os dados forem inválidos."""
    nome = nome.strip()
    if not nome:
        raise ValueError("O nome é obrigatório.")
    try:
        email = _validador_email.validate_python(email.strip())
    except ValidationError:
        raise ValueError("E-mail inválido.") from None
    if len(senha) < TAMANHO_MIN_SENHA:
        raise ValueError(f"A senha deve ter pelo menos {TAMANHO_MIN_SENHA} caracteres.")
    if db.query(Usuario).filter(Usuario.email == email).first():
        raise ValueError("E-mail já cadastrado.")

    usuario = Usuario(
        nome=nome,
        email=email,
        perfil=PerfilUsuario.gestor,
        ativo=True,
        senha_hash=criar_hash_senha(senha),
    )
    db.add(usuario)
    db.commit()
    db.refresh(usuario)
    logger.info("Gestor criado pelo comando criar_gestor: id %s.", usuario.id)
    return usuario


def _ler_senha() -> str:
    senha = os.environ.get("GESTOR_SENHA")
    if senha:
        return senha
    senha = getpass.getpass("Senha do gestor: ")
    if getpass.getpass("Repita a senha: ") != senha:
        raise ValueError("As senhas não conferem.")
    return senha


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    parser = argparse.ArgumentParser(description="Cria o primeiro gestor do sistema.")
    parser.add_argument("--nome", required=True)
    parser.add_argument("--email", required=True)
    args = parser.parse_args()

    db = SessionLocal()
    try:
        usuario = criar_gestor_inicial(db, args.nome, args.email, _ler_senha())
    except ValueError as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1
    except (EOFError, KeyboardInterrupt):
        print(
            "Erro: senha não informada. Em shells sem terminal interativo, defina GESTOR_SENHA na sessão.",
            file=sys.stderr,
        )
        return 1
    finally:
        db.close()

    print(f"Gestor criado: {usuario.email} (id {usuario.id}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())

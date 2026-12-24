"""
Dependências FastAPI de autenticação/autorização.

- get_current_user: exige um cookie de sessão válido (401 se ausente/expirado) e
                    um e-mail na lista de acesso (ALLOWLIST_ENABLED).
- require_user:     idem (ponto único para regras extras de acesso de usuário).
- require_admin:    idem, e exige papel de administrador (403).

Com LOCAL_MODE=true não há login: get_current_user devolve o usuário local
(app/core/local_mode.py), administrador, e recusa quem não é o próprio computador.
"""

from typing import Any

from fastapi import Depends, Request

from app.controllers import auth_controller
from app.core import local_mode
from app.core.config import settings
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import hash_token
from app.repositories import auth_repository, user_repository

CurrentUser = dict[str, Any]


def get_current_user(request: Request) -> CurrentUser:
    # Modo local (LOCAL_MODE=true): sem login, usuário local admin, só do próprio computador
    if local_mode.enabled():
        return local_mode.local_user(request)

    token = request.cookies.get(settings.session_cookie_name)
    if not token or len(token) > 200:
        raise UnauthorizedError("Faça login para continuar.")

    token_hash = hash_token(token)
    session = auth_repository.get_valid_session(token_hash)
    if session is None:
        raise UnauthorizedError("Sessão expirada. Faça login novamente.")

    user = user_repository.get(session["user_email"])
    if user is None or not user["is_active"] or user["role"] == "pending":
        auth_repository.delete_session(token_hash)
        raise UnauthorizedError("Sessão inválida. Faça login novamente.")
    if not auth_controller.is_allowed(user["email"], user["role"]):
        # Removido da lista de acesso com uma sessão ainda aberta
        auth_repository.delete_user_sessions(user["email"])
        raise UnauthorizedError(auth_controller.NOT_ALLOWED)

    user["token_hash"] = token_hash
    return user


def require_user(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    return user


def require_admin(user: CurrentUser = Depends(require_user)) -> CurrentUser:
    if user["role"] != "admin":
        raise ForbiddenError("Acesso restrito a administradores.")
    return user

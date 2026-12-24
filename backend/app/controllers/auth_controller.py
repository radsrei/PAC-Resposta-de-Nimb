"""
Regras de negócio da autenticação.

O único método de login é o Google: não há cadastro com e-mail e senha. A conta
é criada no primeiro login com Google (se REGISTRATION_ENABLED=true). Com
ALLOWLIST_ENABLED=true, só entram os e-mails da lista de acesso (`allowed_emails`),
preenchida pelos administradores; administradores entram sempre. Fluxos:
login com Google, logout, edição de perfil e exclusão de conta.
"""

import logging
import re
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from app.core import local_mode
from app.core.config import settings
from app.core.exceptions import AppError, ConflictError, ForbiddenError, UnauthorizedError
from app.core.security import generate_token, hash_token, normalize_email
from app.db.database import now, now_iso
from app.repositories import (
    allowlist_repository,
    auth_repository,
    book_repository,
    message_usage_repository,
    user_repository,
)
from app.services.google_auth import verify_google_credential

logger = logging.getLogger("nimb.auth")

NOT_ALLOWED = (
    "Seu e-mail ainda não tem acesso ao Respostas de Nimb. "
    "Peça a um administrador para incluí-lo na lista de acesso."
)

PENDING = (
    "Sua inscrição está aguardando a aprovação de um administrador. "
    "Assim que ela for aprovada, entre com o Google."
)

# Inscrição: só contas Google pessoais (Gmail). O e-mail é a chave da conta e,
# no login, o Google confirma a posse dele
GOOGLE_EMAIL_DOMAINS = ("gmail.com", "googlemail.com")
_GOOGLE_EMAIL = re.compile(r"^[a-z0-9](?:[a-z0-9.+_-]*[a-z0-9])?@([a-z0-9.-]+)$")


@dataclass(frozen=True)
class LoginResult:
    user: dict[str, Any]
    token: str
    # None = cookie de sessão do navegador (some ao fechar)
    max_age: int | None


def daily_message_limit(role: str) -> int | None:
    """Limite diário de mensagens do papel; None = sem limite (administradores ou DAILY_MESSAGE_LIMIT <= 0)."""
    if role == "admin" or settings.daily_message_limit <= 0:
        return None
    return settings.daily_message_limit


def public_user(
    user: dict[str, Any],
    book_unlocked: bool | None = None,
    usage: dict[str, int] | None = None,
) -> dict[str, Any]:
    """Dados seguros para devolver ao front."""
    if book_unlocked is None:
        book_unlocked = book_repository.has_any_access(user["email"])
    if usage is None:
        usage = message_usage_repository.get_usage(user["email"])
    return {
        "email": user["email"],
        "name": user["name"],
        "role": user["role"],
        "is_active": user["is_active"],
        "google_linked": bool(user["google_sub"]),
        "book_unlocked": book_unlocked,
        "created_at": user["created_at"],
        "last_login_at": user["last_login_at"],
        "messages_today": usage["today"],
        "messages_total": usage["total"],
        "daily_message_limit": daily_message_limit(user["role"]),
    }


def dev_login_available() -> bool:
    return settings.dev_login_enabled and not settings.cookie_secure


def auth_config() -> dict[str, Any]:
    if local_mode.enabled():
        # Sem login: o front abre direto o terminal
        return {"google_client_id": None, "dev_login": False, "local_mode": True}
    return {"google_client_id": settings.google_client_id, "dev_login": dev_login_available(), "local_mode": False}


# ---------------------------------------------------------------------------
# Auxiliares
# ---------------------------------------------------------------------------
def _role_for_new_user(email: str) -> str:
    if email in settings.admin_emails:
        return "admin"
    if settings.first_user_is_admin and user_repository.count() == 0:
        return "admin"
    return "user"


def is_allowed(email: str, role: str) -> bool:
    """Regra da lista de acesso. Vale no login e em cada requisição (core/deps.py)."""
    if not settings.allowlist_enabled or role == "admin" or email in settings.admin_emails:
        return True
    return allowlist_repository.contains(email)


def _start_session(user: dict[str, Any], remember: bool, ip: str, user_agent: str | None) -> LoginResult:
    token = generate_token()
    ttl = timedelta(days=settings.remember_me_days) if remember else timedelta(hours=settings.session_ttl_hours)
    auth_repository.create_session(
        hash_token(token), user["email"], (now() + ttl).isoformat(), ip, user_agent
    )
    user = user_repository.update(user["email"], {"last_login_at": now_iso()})
    return LoginResult(
        user=public_user(user),
        token=token,
        max_age=int(ttl.total_seconds()) if remember else None,
    )


# ---------------------------------------------------------------------------
# Fluxos
# ---------------------------------------------------------------------------
def dev_login(email: str, remember: bool, ip: str, user_agent: str | None) -> LoginResult:
    """Login local sem Google (DEV_LOGIN_ENABLED). A rota só chama isto para requisições locais.

    Entra só em contas que já existem e estão liberadas; a única conta criada aqui é a de um
    e-mail de ADMIN_EMAILS, que entraria de qualquer forma pelo Google.
    """
    auth_repository.purge_expired()
    email = email.strip().lower()
    user = user_repository.get(email)
    if user is None:
        if email not in settings.admin_emails:
            raise ForbiddenError("Login local: só contas já existentes ou e-mails de ADMIN_EMAILS.")
        user = user_repository.create(email, email.split("@")[0], "admin")
    if not user["is_active"]:
        raise ForbiddenError("Conta desativada. Procure um administrador.")
    if user["role"] != "admin" and user["email"] in settings.admin_emails:
        user = user_repository.update(user["email"], {"role": "admin"})
    if user["role"] == "pending":
        raise ForbiddenError(PENDING)
    if not is_allowed(user["email"], user["role"]):
        raise ForbiddenError(NOT_ALLOWED)
    logger.warning("LOGIN LOCAL SEM GOOGLE (DEV_LOGIN_ENABLED): %s a partir de %s", user["email"], ip)
    return _start_session(user, remember, ip, user_agent)


def login_google(credential: str, remember: bool, ip: str, user_agent: str | None) -> LoginResult:
    auth_repository.purge_expired()
    identity = verify_google_credential(credential)
    user = user_repository.get_by_google_sub(identity.sub) or user_repository.get(identity.email)

    if user is None:
        if not settings.registration_enabled:
            raise ForbiddenError("O cadastro de novas contas está desativado.")
        role = _role_for_new_user(identity.email)
        if not is_allowed(identity.email, role):
            logger.info("Login recusado (fora da lista de acesso): %s", identity.email)
            raise ForbiddenError(NOT_ALLOWED)
        user = user_repository.create(identity.email, identity.name, role, google_sub=identity.sub)
        logger.info("Conta criada via Google: %s (%s)", identity.email, user["role"])
    else:
        if user["google_sub"] and user["google_sub"] != identity.sub:
            raise UnauthorizedError("Este e-mail está vinculado a outra conta Google.")
        if not user["is_active"]:
            raise ForbiddenError("Conta desativada. Procure um administrador.")
        if not user["google_sub"]:
            # Conta antiga (criada com e-mail e senha): o Google confirmou a
            # posse do e-mail, então ela é vinculada a esta conta Google
            user = user_repository.update(user["email"], {"google_sub": identity.sub})
        if user["role"] != "admin" and user["email"] in settings.admin_emails:
            user = user_repository.update(user["email"], {"role": "admin"})
            logger.info("Conta promovida a administradora (ADMIN_EMAILS): %s", user["email"])
        if user["role"] == "pending":
            raise ForbiddenError(PENDING)
        if not is_allowed(user["email"], user["role"]):
            logger.info("Login recusado (fora da lista de acesso): %s", user["email"])
            raise ForbiddenError(NOT_ALLOWED)
    return _start_session(user, remember, ip, user_agent)


def is_google_email(email: str) -> bool:
    match = _GOOGLE_EMAIL.match(email)
    return bool(match) and match.group(1) in GOOGLE_EMAIL_DOMAINS


def signup(name: str, email: str) -> dict[str, Any]:
    """Nova inscrição: cria a conta com papel 'pending' até um admin aprovar."""
    if not settings.registration_enabled:
        raise ForbiddenError("O cadastro de novas contas está desativado.")
    name = " ".join(name.split())
    email = normalize_email(email)
    if not name:
        raise AppError("Informe seu nome.")
    if not email:
        raise AppError("Informe seu e-mail Google.")
    if not is_google_email(email):
        raise AppError("Informe um e-mail Google válido (@gmail.com).")

    existing = user_repository.get(email)
    if existing is not None:
        if existing["role"] == "pending":
            raise ConflictError("Já existe uma inscrição para este e-mail aguardando aprovação.")
        raise ConflictError("Este e-mail já tem acesso. Entre com o Google.")

    user = user_repository.create(email, name, "pending")
    logger.info("Nova inscrição pendente: %s", email)
    return public_user(user)


def logout(token_hash: str) -> None:
    auth_repository.delete_session(token_hash)


def logout_other_sessions(user: dict[str, Any]) -> int:
    return auth_repository.delete_user_sessions(user["email"], except_token_hash=user["token_hash"])


def update_profile(user: dict[str, Any], name: str) -> dict[str, Any]:
    name = name.strip()
    if not name:
        raise AppError("Informe seu nome.")
    return public_user(user_repository.update(user["email"], {"name": name}))


def delete_account(user: dict[str, Any]) -> None:
    if user["role"] == "admin" and user_repository.count_active_admins() <= 1:
        raise AppError("Você é o único administrador. Promova outro usuário antes de excluir sua conta.")
    user_repository.delete(user["email"])  # sessões e conversas apagadas em cascata
    logger.info("Conta excluída pelo próprio usuário: %s", user["email"])

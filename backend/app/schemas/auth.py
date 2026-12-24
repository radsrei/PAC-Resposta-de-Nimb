from typing import Literal

from pydantic import Field

from app.schemas.base import CamelModel

# Limites de tamanho em todos os campos: evitam payloads gigantes (DoS) e
# entradas inesperadas. O conteúdo é validado nos controllers.


class AuthConfigOut(CamelModel):
    google_client_id: str | None
    dev_login: bool = False  # login local sem Google disponível (DEV_LOGIN_ENABLED)
    local_mode: bool = False  # modo local/offline (LOCAL_MODE): sem login


class DevLoginPayload(CamelModel):
    email: str = Field(..., min_length=3, max_length=254, pattern=r"^[^@\s]+@[^@\s]+$")
    remember: bool = False


class GoogleLoginPayload(CamelModel):
    credential: str = Field(..., min_length=10, max_length=4096)
    remember: bool = False


class SignupPayload(CamelModel):
    """Inscrição pela tela de login: fica com papel 'pending' até um admin aprovar."""
    name: str = Field(..., min_length=1, max_length=80)
    email: str = Field(..., min_length=3, max_length=254)


class UpdateProfilePayload(CamelModel):
    name: str = Field(..., min_length=1, max_length=80)


class UserOut(CamelModel):
    email: str
    name: str
    role: Literal["pending", "user", "admin"]
    is_active: bool
    google_linked: bool
    book_unlocked: bool = False  # tem ao menos um livro liberado (PDF validado ou liberação do admin)
    created_at: str
    last_login_at: str | None
    messages_today: int = 0  # mensagens enviadas hoje (dia no fuso do servidor)
    messages_total: int = 0  # mensagens enviadas desde a criação da conta
    daily_message_limit: int | None = None  # None = sem limite (administradores)


class MessageOut(CamelModel):
    message: str


class AdminUserUpdate(CamelModel):
    role: Literal["user", "admin"] | None = None
    is_active: bool | None = None


class BookAccessPayload(CamelModel):
    unlocked: bool


class AllowedEmailOut(CamelModel):
    email: str
    added_by: str
    created_at: str
    has_account: bool


class AllowlistOut(CamelModel):
    enabled: bool  # ALLOWLIST_ENABLED: com false a lista fica guardada, mas não é aplicada
    emails: list[AllowedEmailOut]


class AllowlistAddPayload(CamelModel):
    emails: list[str] = Field(..., min_length=1, max_length=200)

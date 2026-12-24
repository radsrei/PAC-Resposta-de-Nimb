"""
Rotas de autenticação. O único método de login é o Google.

GET    /api/auth/config            -> configuração pública (Client ID do Google)
POST   /api/auth/google            -> login com Google (ID token)
POST   /api/auth/dev-login         -> login local sem Google (só DEV_LOGIN_ENABLED, só do próprio computador)
POST   /api/auth/signup            -> inscrição (nome + e-mail Google), fica pendente
POST   /api/auth/logout            -> encerra a sessão atual
POST   /api/auth/logout-all        -> encerra as outras sessões do usuário
GET    /api/auth/me                -> usuário logado
PATCH  /api/auth/me                -> altera o nome
DELETE /api/auth/me                -> exclui a própria conta

A sessão fica num cookie HttpOnly (inacessível a JavaScript, protege contra
roubo via XSS), SameSite=Strict (protege contra CSRF) e restrito a /api.

Modo local (LOCAL_MODE=true): não há login. As rotas de login, inscrição, logout e
exclusão de conta respondem 404; /config informa `localMode` e /me devolve o usuário local.
"""

from fastapi import APIRouter, Depends, Request, Response

from app.controllers import auth_controller
from app.controllers.auth_controller import LoginResult
from app.core import local_mode
from app.core.config import settings
from app.core.deps import CurrentUser, get_current_user
from app.core.exceptions import NotFoundError
from app.core.rate_limit import client_ip, limit_auth
from app.core.security import hash_token
from app.schemas.auth import (
    AuthConfigOut,
    DevLoginPayload,
    GoogleLoginPayload,
    MessageOut,
    SignupPayload,
    UpdateProfilePayload,
    UserOut,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])

# Rotas que não existem no modo local (sem login e sem sessão)
no_local = Depends(local_mode.block_in_local_mode)

COOKIE_PATH = "/api"


def _set_session_cookie(response: Response, result: LoginResult) -> None:
    response.set_cookie(
        key=settings.session_cookie_name,
        value=result.token,
        max_age=result.max_age,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
        path=COOKIE_PATH,
    )


def _clear_session_cookie(response: Response) -> None:
    response.delete_cookie(
        key=settings.session_cookie_name,
        path=COOKIE_PATH,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
    )


@router.get("/config", response_model=AuthConfigOut)
def get_config():
    return auth_controller.auth_config()


@router.post("/google", response_model=UserOut, dependencies=[no_local, Depends(limit_auth)])
def login_google(payload: GoogleLoginPayload, request: Request, response: Response):
    result = auth_controller.login_google(
        payload.credential, payload.remember,
        client_ip(request), request.headers.get("user-agent"),
    )
    _set_session_cookie(response, result)
    return result.user


_LOOPBACK = {"127.0.0.1", "::1"}
_LOCAL_HOSTS = {"localhost", "127.0.0.1", "[::1]"}
# Qualquer um destes indica que a requisição passou por um proxy (Caddy, Cloudflare): não é local
_PROXY_HEADERS = ("x-forwarded-for", "x-real-ip", "forwarded", "cf-connecting-ip")


def _is_local_request(request: Request) -> bool:
    host = (request.headers.get("host") or "").rsplit(":", 1)[0].lower()
    return (
        request.client is not None
        and request.client.host in _LOOPBACK
        and host in _LOCAL_HOSTS
        and not any(request.headers.get(h) for h in _PROXY_HEADERS)
    )


@router.post("/dev-login", response_model=UserOut, dependencies=[no_local, Depends(limit_auth)])
def dev_login(payload: DevLoginPayload, request: Request, response: Response):
    # Desligado, em HTTPS ou fora do próprio computador: a rota responde como se não existisse
    if not auth_controller.dev_login_available() or not _is_local_request(request):
        raise NotFoundError("Not Found")
    result = auth_controller.dev_login(
        payload.email, payload.remember, client_ip(request), request.headers.get("user-agent"),
    )
    _set_session_cookie(response, result)
    return result.user


@router.post("/signup", response_model=MessageOut, status_code=201, dependencies=[no_local, Depends(limit_auth)])
def signup(payload: SignupPayload):
    auth_controller.signup(payload.name, payload.email)
    return {"message": "Inscrição enviada! Você poderá entrar assim que um administrador aprovar."}


@router.post("/logout", response_model=MessageOut, dependencies=[no_local])
def logout(request: Request, response: Response):
    token = request.cookies.get(settings.session_cookie_name)
    if token:
        auth_controller.logout(hash_token(token))
    _clear_session_cookie(response)
    return {"message": "Sessão encerrada."}


@router.post("/logout-all", response_model=MessageOut, dependencies=[no_local])
def logout_all(user: CurrentUser = Depends(get_current_user)):
    count = auth_controller.logout_other_sessions(user)
    return {"message": f"{count} outra(s) sessão(ões) encerrada(s)."}


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser = Depends(get_current_user)):
    return auth_controller.public_user(user)


@router.patch("/me", response_model=UserOut)
def update_me(payload: UpdateProfilePayload, user: CurrentUser = Depends(get_current_user)):
    return auth_controller.update_profile(user, payload.name)


@router.delete("/me", response_model=MessageOut, dependencies=[no_local])
def delete_me(response: Response, user: CurrentUser = Depends(get_current_user)):
    auth_controller.delete_account(user)
    _clear_session_cookie(response)
    return {"message": "Conta excluída."}

"""Login local sem Google (DEV_LOGIN_ENABLED): só liga com a variável, sem HTTPS e no próprio computador."""

import dataclasses

import pytest
from starlette.requests import Request

from app.controllers import auth_controller
from app.core.config import settings
from app.routers import auth as auth_router
from tests.conftest import ADMIN_EMAIL, allow_email


def _request(client_host: str, host: str = "localhost:8000", **headers: str) -> Request:
    raw = [(b"host", host.encode())] + [(k.replace("_", "-").encode(), v.encode()) for k, v in headers.items()]
    return Request({"type": "http", "method": "POST", "path": "/", "headers": raw, "client": (client_host, 50000)})


def _settings(monkeypatch, **changes):
    """As configurações são imutáveis: troca o objeto usado pelo controller de login."""
    monkeypatch.setattr(auth_controller, "settings", dataclasses.replace(settings, **changes))


@pytest.fixture
def dev_on(monkeypatch):
    _settings(monkeypatch, dev_login_enabled=True, cookie_secure=False)


@pytest.fixture
def local(monkeypatch):
    """O TestClient se apresenta como 'testclient': simula a requisição vinda de 127.0.0.1."""
    monkeypatch.setattr(auth_router, "_is_local_request", lambda request: True)


def test_desligado_por_padrao(client, local):
    assert client.get("/api/auth/config").json()["devLogin"] is False
    assert client.post("/api/auth/dev-login", json={"email": ADMIN_EMAIL}).status_code == 404


def test_recusa_com_https(client, local, dev_on, monkeypatch):
    _settings(monkeypatch, dev_login_enabled=True, cookie_secure=True)
    assert client.get("/api/auth/config").json()["devLogin"] is False
    assert client.post("/api/auth/dev-login", json={"email": ADMIN_EMAIL}).status_code == 404


def test_recusa_fora_do_computador(client, dev_on):
    # Sem o simulador de 127.0.0.1: o IP do cliente não é local
    assert client.post("/api/auth/dev-login", json={"email": ADMIN_EMAIL}).status_code == 404


@pytest.mark.parametrize("request_, expected", [
    (_request("127.0.0.1"), True),
    (_request("::1", host="127.0.0.1:8000"), True),
    (_request("192.168.0.10"), False),                                      # outro aparelho da rede
    (_request("172.18.0.5", host="respostas-nimb.com.br"), False),          # Caddy no Docker
    (_request("127.0.0.1", host="respostas-nimb.com.br"), False),           # Host de produção
    (_request("127.0.0.1", x_forwarded_for="200.1.2.3"), False),            # passou por proxy
    (_request("127.0.0.1", cf_connecting_ip="200.1.2.3"), False),           # Cloudflare
])
def test_somente_requisicao_local(request_, expected):
    assert auth_router._is_local_request(request_) is expected


def test_admin_entra_e_usa_a_sessao(client, local, dev_on):
    assert client.get("/api/auth/config").json()["devLogin"] is True
    response = client.post("/api/auth/dev-login", json={"email": ADMIN_EMAIL})
    assert response.status_code == 200 and response.json()["role"] == "admin"
    assert client.get("/api/auth/me").json()["email"] == ADMIN_EMAIL
    assert client.get("/api/admin/settings").status_code == 200


def test_nao_cria_conta_desconhecida(client, local, dev_on):
    allow_email("novo@nimb.test")
    assert client.post("/api/auth/dev-login", json={"email": "novo@nimb.test"}).status_code == 403
    assert client.get("/api/auth/me").status_code == 401

"""
Modo local/offline (LOCAL_MODE=true, ver MODO_OFFLINE.md):

- sem login: toda requisição do próprio computador é do usuário local, administrador;
- requisições de outro aparelho (IP fora do loopback) recebem 403;
- rotas de login, inscrição, logout e exclusão de conta respondem 404;
- todos os livros do catálogo ficam liberados sem envio do PDF;
- desligado (padrão), o login com Google continua obrigatório.
"""

import dataclasses

import pytest
from fastapi.testclient import TestClient

from app.core import config
from app.main import app
from app.repositories import book_repository
from test_book_upload import BOOK_ID, register_book

LOCAL_EMAIL = "local@nimb.test"


@pytest.fixture
def local_on(monkeypatch):
    """As configurações são imutáveis: troca o objeto lido por app/core/local_mode.py."""
    monkeypatch.setattr(
        config, "settings",
        dataclasses.replace(config.settings, local_mode=True, local_user_email=LOCAL_EMAIL),
    )


@pytest.fixture
def local_client(local_on):
    with TestClient(app, client=("127.0.0.1", 50000)) as c:
        yield c


def test_desligado_por_padrao_exige_login(client):
    assert client.get("/api/auth/config").json()["localMode"] is False
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/sessions").status_code == 401


def test_entra_sem_login_como_admin(local_client):
    config_out = local_client.get("/api/auth/config").json()
    assert config_out["localMode"] is True
    assert config_out["googleClientId"] is None

    me = local_client.get("/api/auth/me")
    assert me.status_code == 200, me.text
    assert me.json()["email"] == LOCAL_EMAIL
    assert me.json()["role"] == "admin"
    assert me.json()["dailyMessageLimit"] is None

    assert local_client.get("/api/sessions").status_code == 200
    assert local_client.get("/api/admin/users").status_code == 200  # rotas de admin


def test_recusa_outro_aparelho(local_on):
    with TestClient(app, client=("192.168.0.10", 50000)) as c:
        assert c.get("/api/auth/me").status_code == 403
        assert c.get("/api/sessions").status_code == 403


@pytest.mark.parametrize("method, path, body", [
    ("post", "/api/auth/google", {"credential": "google-ok:x@nimb.test"}),
    ("post", "/api/auth/dev-login", {"email": "x@nimb.test"}),
    ("post", "/api/auth/signup", {"name": "X", "email": "x@gmail.com"}),
    ("post", "/api/auth/logout", None),
    ("post", "/api/auth/logout-all", None),
    ("delete", "/api/auth/me", None),
])
def test_rotas_de_login_nao_existem(local_client, method, path, body):
    kwargs = {"json": body} if body is not None else {}
    assert getattr(local_client, method)(path, **kwargs).status_code == 404


def test_todos_os_livros_do_catalogo_liberados(local_client):
    assert local_client.get("/api/auth/me").json()["bookUnlocked"] is False  # catálogo vazio

    register_book()
    assert local_client.get("/api/auth/me").json()["bookUnlocked"] is True
    books = local_client.get("/api/rag/books").json()
    assert [b["id"] for b in books if b["unlocked"]] == [BOOK_ID]
    assert book_repository.has_access(LOCAL_EMAIL, BOOK_ID)

"""
Inscrição pela tela de login (POST /api/auth/signup).

Regras (controllers/auth_controller.py, controllers/user_controller.py e core/deps.py):
- nome e e-mail obrigatórios; só e-mails Google (@gmail.com / @googlemail.com);
- a inscrição cria o usuário em `users` com role 'pending' e sem sessão;
- usuário pendente não entra com o Google (403) até um admin aprovar;
- o admin aprova mudando o papel para 'user' ou 'admin', e o e-mail entra na lista de acesso.
"""

import dataclasses
import sqlite3

import pytest

from app.repositories import allowlist_repository, user_repository
from conftest import ADMIN_EMAIL, login


def signup(client, name="Jogador Novo", email="jogador.novo@gmail.com"):
    return client.post("/api/auth/signup", json={"name": name, "email": email})


def test_inscricao_salva_nome_e_email_com_role_pendente(client):
    response = signup(client, name="  Jogador   Novo ", email=" Jogador.Novo@Gmail.com ")
    assert response.status_code == 201, response.text
    assert "set-cookie" not in response.headers

    user = user_repository.get("jogador.novo@gmail.com")
    assert user["name"] == "Jogador Novo"
    assert user["role"] == "pending"
    assert user["google_sub"] is None


@pytest.mark.parametrize("email", ["jogador@nimb.test", "jogador@hotmail.com", "jogador@gmail.com.br",
                                   "jogador@notgmail.com", "sem-arroba", "@gmail.com", "a b@gmail.com"])
def test_inscricao_recusa_email_que_nao_e_google(client, email):
    response = signup(client, email=email)
    assert response.status_code == 400
    assert user_repository.get(email.strip().lower()) is None


@pytest.mark.parametrize("payload", [
    {"name": "", "email": "jogador@gmail.com"},
    {"name": "   ", "email": "jogador@gmail.com"},
    {"name": "Jogador", "email": ""},
    {"email": "jogador@gmail.com"},
    {"name": "Jogador"},
])
def test_inscricao_exige_nome_e_email(client, payload):
    assert client.post("/api/auth/signup", json=payload).status_code in (400, 422)
    assert user_repository.count() == 0


def test_inscricao_duplicada_e_recusada(client):
    assert signup(client).status_code == 201
    response = signup(client)
    assert response.status_code == 409
    assert "aguardando aprovação" in response.json()["detail"]


def test_usuario_pendente_nao_entra_com_google(client):
    signup(client)
    response = login(client, "jogador.novo@gmail.com")
    assert response.status_code == 403
    assert "aguardando" in response.json()["detail"]
    assert "set-cookie" not in response.headers


@pytest.mark.parametrize("role", ["user", "admin"])
def test_admin_aprova_inscricao_e_usuario_passa_a_entrar(client, role):
    signup(client)
    login(client, ADMIN_EMAIL)
    response = client.patch("/api/admin/users/jogador.novo@gmail.com", json={"role": role})
    assert response.status_code == 200, response.text
    assert response.json()["role"] == role
    assert allowlist_repository.contains("jogador.novo@gmail.com")

    client.post("/api/auth/logout")
    response = login(client, "jogador.novo@gmail.com")
    assert response.status_code == 200, response.text
    assert response.json()["role"] == role
    assert response.json()["name"] == "Jogador Novo"


def test_admin_nao_volta_usuario_para_pendente(admin_client):
    signup(admin_client)
    response = admin_client.patch("/api/admin/users/jogador.novo@gmail.com", json={"role": "pending"})
    assert response.status_code == 422


def test_admin_lista_inscricoes_pendentes(admin_client):
    signup(admin_client)
    users = {u["email"]: u for u in admin_client.get("/api/admin/users").json()}
    assert users["jogador.novo@gmail.com"]["role"] == "pending"


def test_sessao_de_usuario_que_volta_a_pendente_cai(client):
    signup(client)
    user_repository.update("jogador.novo@gmail.com", {"role": "user"})
    allowlist_repository.add(["jogador.novo@gmail.com"], ADMIN_EMAIL)
    assert login(client, "jogador.novo@gmail.com").status_code == 200

    user_repository.update("jogador.novo@gmail.com", {"role": "pending"})
    assert client.get("/api/auth/me").status_code == 401


def test_banco_antigo_e_migrado_sem_perder_dados(tmp_path, monkeypatch):
    from app.core.config import settings
    from app.db import database

    db = tmp_path / "antigo.db"
    conn = sqlite3.connect(db)
    conn.executescript("""
        CREATE TABLE users (
            email TEXT PRIMARY KEY, name TEXT NOT NULL, google_sub TEXT UNIQUE, password_hash TEXT,
            role TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin')),
            is_active INTEGER NOT NULL DEFAULT 1, last_login_at TEXT,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        );
        CREATE TABLE chat_sessions (
            id TEXT PRIMARY KEY,
            user_email TEXT REFERENCES users(email) ON DELETE CASCADE ON UPDATE CASCADE,
            title TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        );
        INSERT INTO users (email, name, role, created_at, updated_at) VALUES ('a@gmail.com', 'A', 'user', 't', 't');
        INSERT INTO chat_sessions VALUES ('s1', 'a@gmail.com', 'Conversa', 't', 't');
    """)
    conn.commit()
    conn.close()

    monkeypatch.setattr(database, "settings", dataclasses.replace(settings, database_path=db))
    database.init_db()

    conn = sqlite3.connect(db)
    try:
        assert conn.execute("SELECT name, role FROM users").fetchall() == [("A", "user")]
        assert conn.execute("SELECT id FROM chat_sessions").fetchall() == [("s1",)]
        conn.execute("INSERT INTO users (email, name, role, created_at, updated_at) "
                     "VALUES ('b@gmail.com', 'B', 'pending', 't', 't')")
    finally:
        conn.close()

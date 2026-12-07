"""
"Liberar livro" na tela Minha conta (PUT /api/admin/users/{email}/book-access).

- ligar: o admin libera os livros do catálogo sem o usuário enviar o PDF;
- desligar: apaga os livros liberados (inclusive os validados por envio), e o
  usuário precisa enviar o PDF de novo;
- só administradores usam a rota.
"""

from app.repositories import book_repository
from conftest import ADMIN_EMAIL, login
from test_book_upload import BOOK_ID, ORIGINAL_PDF, register_book, upload

PLAYER = "jogador@nimb.test"
URL = f"/api/admin/users/{PLAYER}/book-access"


def _player_row(client):
    return next(u for u in client.get("/api/admin/users").json() if u["email"] == PLAYER)


def test_admin_libera_livro_sem_envio_do_pdf(user_client):
    register_book()
    assert user_client.get("/api/auth/me").json()["bookUnlocked"] is False
    user_client.post("/api/auth/logout")

    login(user_client, ADMIN_EMAIL)
    assert _player_row(user_client)["bookUnlocked"] is False
    response = user_client.put(URL, json={"unlocked": True})
    assert response.status_code == 200, response.text
    assert response.json()["bookUnlocked"] is True
    assert _player_row(user_client)["bookUnlocked"] is True
    assert book_repository.has_access(PLAYER, BOOK_ID)

    user_client.post("/api/auth/logout")
    login(user_client, PLAYER)
    assert user_client.get("/api/rag/books").json()[0]["unlocked"] is True


def test_admin_revoga_livro_validado_e_usuario_precisa_reenviar(user_client):
    register_book()
    assert upload(user_client, ORIGINAL_PDF).json()["accepted"] is True
    user_client.post("/api/auth/logout")

    login(user_client, ADMIN_EMAIL)
    response = user_client.put(URL, json={"unlocked": False})
    assert response.status_code == 200
    assert response.json()["bookUnlocked"] is False
    assert not book_repository.has_access(PLAYER, BOOK_ID)

    user_client.post("/api/auth/logout")
    login(user_client, PLAYER)
    assert user_client.get("/api/rag/books").json()[0]["unlocked"] is False
    assert upload(user_client, ORIGINAL_PDF).json()["accepted"] is True  # novo envio devolve o acesso


def test_liberar_sem_catalogo_avisa(user_client):
    user_client.post("/api/auth/logout")
    login(user_client, ADMIN_EMAIL)
    assert user_client.put(URL, json={"unlocked": True}).status_code == 400


def test_usuario_inexistente_responde_404(admin_client):
    register_book()
    assert admin_client.put("/api/admin/users/ninguem@nimb.test/book-access", json={"unlocked": True}).status_code == 404


def test_usuario_comum_nao_libera_livro(user_client):
    register_book()
    assert user_client.put(URL, json={"unlocked": True}).status_code == 403
    assert not book_repository.has_access(PLAYER, BOOK_ID)

"""
Limite diário de mensagens (DAILY_MESSAGE_LIMIT = 10, sem limite para administradores).

- só perguntas respondidas contam; uma pergunta que falha devolve a mensagem reservada;
- a 11ª pergunta do dia é recusada com 429 e Retry-After até a meia-noite do servidor;
- o dia seguinte começa do zero, e o total continua somando;
- apagar conversas não devolve o uso;
- /api/auth/me e /api/admin/users mostram o uso de hoje, o total e o limite.
"""

from app.core.config import settings
from app.db import database
from app.repositories import message_usage_repository
from app.services import retrieval
from conftest import ADMIN_EMAIL, login
from test_chat_messages import BOOK_ID, ask, ready  # noqa: F401  (fixture `ready`)

USER = "jogador@nimb.test"
LIMIT = settings.daily_message_limit


def _use_up(client, count: int) -> None:
    for _ in range(count):
        response = ask(client)
        assert response.status_code == 200, response.text


def test_limite_padrao_e_10():
    assert LIMIT == 10


def test_me_mostra_uso_e_limite(ready):
    client, _ = ready
    me = client.get("/api/auth/me").json()
    assert (me["messagesToday"], me["messagesTotal"], me["dailyMessageLimit"]) == (0, 0, LIMIT)

    _use_up(client, 3)
    me = client.get("/api/auth/me").json()
    assert (me["messagesToday"], me["messagesTotal"]) == (3, 3)


def test_11a_mensagem_do_dia_e_recusada(ready):
    client, calls = ready
    _use_up(client, LIMIT)

    response = ask(client)
    assert response.status_code == 429
    assert "limite de 10 mensagens" in response.json()["detail"]
    assert 0 < int(response.headers["Retry-After"]) <= 24 * 3600
    assert len(calls["answer"]) == LIMIT  # a LLM não foi chamada na 11ª
    assert client.get("/api/auth/me").json()["messagesToday"] == LIMIT


def test_pergunta_que_falha_nao_conta(ready, monkeypatch):
    client, _ = ready
    monkeypatch.setattr(retrieval, "search", lambda *a, **k: [])  # nada relevante -> fora do escopo
    assert ask(client).status_code == 422
    me = client.get("/api/auth/me").json()
    assert (me["messagesToday"], me["messagesTotal"]) == (0, 0)


def test_apagar_conversas_nao_devolve_o_uso(ready):
    client, _ = ready
    _use_up(client, LIMIT)
    assert client.delete("/api/sessions").status_code == 204
    assert ask(client).status_code == 429


def test_novo_dia_zera_o_uso_e_mantem_o_total(ready, monkeypatch):
    client, _ = ready
    _use_up(client, LIMIT)
    assert ask(client).status_code == 429

    # Meia-noite no fuso do servidor: o dia vira
    monkeypatch.setattr(database, "local_today", lambda: "2999-01-01")
    monkeypatch.setattr(message_usage_repository, "local_today", lambda: "2999-01-01")
    assert ask(client).status_code == 200
    me = client.get("/api/auth/me").json()
    assert (me["messagesToday"], me["messagesTotal"]) == (1, LIMIT + 1)


def test_admin_nao_tem_limite(ready, client):
    # O `ready` liberou o livro para o jogador; o admin recebe o mesmo acesso
    from app.repositories import book_repository

    assert login(client, ADMIN_EMAIL).status_code == 200
    book_repository.grant_access(ADMIN_EMAIL, BOOK_ID, "sha", 1.0)
    _use_up(client, LIMIT + 2)
    me = client.get("/api/auth/me").json()
    assert me["dailyMessageLimit"] is None
    assert (me["messagesToday"], me["messagesTotal"]) == (LIMIT + 2, LIMIT + 2)


def test_admin_ve_uso_de_cada_usuario(ready, client):
    user_client, _ = ready
    _use_up(user_client, 4)
    assert login(client, ADMIN_EMAIL).status_code == 200

    users = {u["email"]: u for u in client.get("/api/admin/users").json()}
    assert (users[USER]["messagesToday"], users[USER]["messagesTotal"]) == (4, 4)
    assert users[USER]["dailyMessageLimit"] == LIMIT
    assert users[ADMIN_EMAIL]["dailyMessageLimit"] is None
    assert users[ADMIN_EMAIL]["messagesTotal"] == 0


def test_reserva_nao_passa_do_limite():
    from app.repositories import user_repository

    user_repository.create(USER, "Jogador")
    days = [message_usage_repository.reserve(USER, 2) for _ in range(3)]
    assert days[0] and days[1] and days[2] is None
    message_usage_repository.release(USER, days[0])
    assert message_usage_repository.get_usage(USER) == {"today": 1, "total": 1}


def test_migracao_conta_mensagens_antigas():
    from app.repositories import session_repository, user_repository

    user_repository.create(USER, "Jogador")
    session = session_repository.create_session(USER, "Antiga")
    session_repository.add_message(session["id"], "user", "pergunta", {})
    session_repository.add_message(session["id"], "assistant", "resposta", {})
    with database.get_connection() as conn:
        conn.execute("UPDATE chat_messages SET created_at = '2026-01-05T12:00:00+00:00'")
        conn.execute("DROP TABLE message_usage")
    database.init_db()

    usage = message_usage_repository.get_usage(USER)
    assert usage["total"] == 1  # só a pergunta do usuário conta

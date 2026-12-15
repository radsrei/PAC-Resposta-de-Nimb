"""Ajustes especiais (tela de admin): temperatura da volta do caos, saldo do DeepSeek e sons."""

import httpx
import pytest

from app.repositories import llm_repository
from app.services import chaos, llm_client, sound_library

MP3 = b"ID3\x04\x00\x00\x00\x00\x00\x00" + b"\x00" * 200
WAV = b"RIFF\x24\x00\x00\x00WAVEfmt " + b"\x00" * 100


# ---------------------------------------------------------------------------
# Acesso
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("method, path", [
    ("get", "/api/admin/settings"),
    ("get", "/api/admin/settings/deepseek-balance"),
])
def test_usuario_comum_nao_acessa(user_client, method, path):
    assert getattr(user_client, method)(path).status_code == 403


def test_sem_login_nao_acessa(client):
    assert client.get("/api/admin/settings").status_code == 401
    assert client.get("/api/sounds").status_code == 401


def test_usuario_comum_nao_altera(user_client):
    assert user_client.put("/api/admin/settings/chaos-temperature", json={"value": 1.2}).status_code == 403
    files = {"file": ("som.mp3", MP3, "audio/mpeg")}
    assert user_client.post("/api/admin/settings/sounds/files", data={"category": "answer"},
                            files=files).status_code == 403


# ---------------------------------------------------------------------------
# Temperatura da volta do caos
# ---------------------------------------------------------------------------
def test_temperatura_padrao_e_ajuste(admin_client):
    temp = admin_client.get("/api/admin/settings").json()["chaosTemperature"]
    assert temp == {"value": 1.0, "min": 0.5, "max": 1.5, "step": 0.1, "default": 1.0}

    response = admin_client.put("/api/admin/settings/chaos-temperature", json={"value": 1.3})
    assert response.status_code == 200 and response.json()["value"] == 1.3
    assert chaos.chaos_round_temperature() == 1.3


@pytest.mark.parametrize("value", [0.4, 1.6, 2])
def test_temperatura_fora_da_faixa(admin_client, value):
    response = admin_client.put("/api/admin/settings/chaos-temperature", json={"value": value})
    assert response.status_code == 422
    assert chaos.chaos_round_temperature() == chaos.CHAOS_TEMPERATURE_DEFAULT


# ---------------------------------------------------------------------------
# Saldo do DeepSeek
# ---------------------------------------------------------------------------
def test_saldo_sem_conexao(admin_client):
    assert admin_client.get("/api/admin/settings/deepseek-balance").status_code == 409


def test_saldo_da_conexao_ativa(admin_client, monkeypatch):
    llm_repository.create({"name": "Principal", "provider": "deepseek", "model": "deepseek-chat",
                           "api_key": "sk-teste", "is_active": 1})
    seen = {}

    def fake_get(url, headers, timeout):
        seen.update(url=url, auth=headers["Authorization"])
        return httpx.Response(200, json={"is_available": True, "balance_infos": [
            {"currency": "USD", "total_balance": "4.20", "granted_balance": "0.00", "topped_up_balance": "4.20"},
        ]})

    monkeypatch.setattr(llm_client.httpx, "get", fake_get)
    body = admin_client.get("/api/admin/settings/deepseek-balance").json()
    assert seen == {"url": "https://api.deepseek.com/user/balance", "auth": "Bearer sk-teste"}
    assert body["available"] is True and body["connectionName"] == "Principal"
    assert body["balances"] == [{"currency": "USD", "total": "4.20", "granted": "0.00", "toppedUp": "4.20"}]
    assert "sk-teste" not in str(body)


def test_saldo_com_chave_invalida(admin_client, monkeypatch):
    llm_repository.create({"name": "Principal", "provider": "deepseek", "model": "deepseek-chat",
                           "api_key": "sk-errada", "is_active": 1})
    monkeypatch.setattr(llm_client.httpx, "get", lambda url, headers, timeout: httpx.Response(401))
    response = admin_client.get("/api/admin/settings/deepseek-balance")
    assert response.status_code == 502 and "inválida" in response.json()["detail"]


# ---------------------------------------------------------------------------
# Efeitos sonoros
# ---------------------------------------------------------------------------
def test_padrao_de_uso_dos_sons(admin_client):
    assert admin_client.get("/api/sounds").json()["defaultEnabled"] is False
    response = admin_client.put("/api/admin/settings/sounds/preferences",
                                json={"defaultEnabled": True, "volume": 35})
    assert response.status_code == 200
    config = admin_client.get("/api/sounds").json()
    assert config["defaultEnabled"] is True and config["volume"] == 35
    assert admin_client.put("/api/admin/settings/sounds/preferences",
                            json={"defaultEnabled": True, "volume": 150}).status_code == 422


def test_envio_e_remocao_de_som(admin_client):
    response = admin_client.post("/api/admin/settings/sounds/files", data={"category": "waiting"},
                                 files={"file": ("Risada do Nimb.mp3", MP3, "audio/mpeg")})
    assert response.status_code == 201, response.text
    sound = response.json()
    assert sound["name"] == "Risada do Nimb" and sound["category"] == "waiting" and not sound["builtin"]

    config = admin_client.get("/api/sounds").json()
    assert sound["id"] in [s["id"] for s in config["waiting"]]
    assert sound["id"] not in [s["id"] for s in config["answer"]]

    audio = admin_client.get(sound["url"])
    assert audio.status_code == 200 and audio.content == MP3
    assert audio.headers["content-type"] == "audio/mpeg"

    assert admin_client.delete(f"/api/admin/settings/sounds/files/{sound['id']}").status_code == 200
    assert admin_client.get(sound["url"]).status_code == 404
    assert not any(sound_library.sounds_dir().glob(f"{sound['id']}*"))


def test_som_com_formato_falso_e_recusado(admin_client):
    response = admin_client.post("/api/admin/settings/sounds/files", data={"category": "answer"},
                                 files={"file": ("virus.mp3", b"<script>alert(1)</script>", "audio/mpeg")})
    assert response.status_code == 400
    assert admin_client.post("/api/admin/settings/sounds/files", data={"category": "outra"},
                             files={"file": ("som.wav", WAV, "audio/wav")}).status_code == 400


def test_som_grande_demais(admin_client):
    big = MP3 + b"\x00" * (sound_library.SOUND_MAX_BYTES + 1)
    response = admin_client.post("/api/admin/settings/sounds/files", data={"category": "answer"},
                                 files={"file": ("grande.mp3", big, "audio/mpeg")})
    assert response.status_code in (400, 413)


def test_remover_e_restaurar_som_de_fabrica(admin_client):
    builtin = next(s for s in sound_library.BUILTIN_SOUNDS if s["category"] == "answer")
    assert admin_client.delete(f"/api/admin/settings/sounds/files/{builtin['id']}").status_code == 200
    assert builtin["id"] not in [s["id"] for s in admin_client.get("/api/sounds").json()["answer"]]
    library = admin_client.get("/api/admin/settings").json()["sounds"]
    assert next(s for s in library if s["id"] == builtin["id"])["active"] is False

    assert admin_client.post(f"/api/admin/settings/sounds/files/{builtin['id']}/restore").status_code == 200
    assert builtin["id"] in [s["id"] for s in admin_client.get("/api/sounds").json()["answer"]]


def test_usuario_comum_ouve_os_sons(user_client):
    config = user_client.get("/api/sounds").json()
    assert len(config["waiting"]) == 3 and len(config["answer"]) == 7

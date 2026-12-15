"""Ajustes especiais (tela de admin): temperatura da volta do caos, saldo do DeepSeek e sons."""

from typing import Any

from app.core.exceptions import NoActiveConnectionError
from app.db.database import now_iso
from app.repositories import llm_repository
from app.services import chaos, llm_client, sound_library


def chaos_temperature() -> dict[str, Any]:
    return {
        "value": chaos.chaos_round_temperature(),
        "min": chaos.CHAOS_TEMPERATURE_MIN,
        "max": chaos.CHAOS_TEMPERATURE_MAX,
        "step": chaos.CHAOS_TEMPERATURE_STEP,
        "default": chaos.CHAOS_TEMPERATURE_DEFAULT,
    }


def overview() -> dict[str, Any]:
    return {
        "chaos_temperature": chaos_temperature(),
        "sound_preferences": sound_library.get_preferences(),
        "sounds": sound_library.library(),
        "sound_max_bytes": sound_library.SOUND_MAX_BYTES,
    }


def set_chaos_temperature(value: float, admin_email: str) -> dict[str, Any]:
    chaos.set_chaos_round_temperature(value, admin_email)
    return chaos_temperature()


def deepseek_balance() -> dict[str, Any]:
    """Saldo da conta da conexão ativa (a mesma que responde às perguntas)."""
    connection = llm_repository.get_active()
    if connection is None:
        raise NoActiveConnectionError()
    balance = llm_client.get_balance(connection)
    return {
        **balance,
        "connection_name": connection["name"],
        "model": connection.get("model") or llm_client.DEEPSEEK.default_model,
        "checked_at": now_iso(),
    }

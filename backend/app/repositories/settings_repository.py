"""
Acesso a dados da tabela `app_settings`: ajustes especiais da tela de admin.

Cada ajuste é uma chave com o valor em JSON. Chave ausente = vale o padrão do código.
"""

import json
from typing import Any

from app.db.database import get_connection, now_iso


def get(key: str, default: Any = None) -> Any:
    with get_connection() as conn:
        row = conn.execute("SELECT value FROM app_settings WHERE key = ?", (key,)).fetchone()
    if row is None:
        return default
    try:
        return json.loads(row["value"])
    except ValueError:
        return default


def set(key: str, value: Any, updated_by: str | None = None) -> None:  # noqa: A001 (nome do domínio)
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO app_settings (key, value, updated_by, updated_at) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value, "
            "updated_by = excluded.updated_by, updated_at = excluded.updated_at",
            (key, json.dumps(value), updated_by, now_iso()),
        )

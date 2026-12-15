"""Acesso a dados da tabela `sound_effects`: efeitos sonoros enviados pelos admins."""

from typing import Any

from app.db.database import get_connection, new_id, now_iso


def list_all() -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM sound_effects ORDER BY created_at").fetchall()
    return [dict(r) for r in rows]


def get(sound_id: str) -> dict[str, Any] | None:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM sound_effects WHERE id = ?", (sound_id,)).fetchone()
    return dict(row) if row else None


def count(category: str) -> int:
    with get_connection() as conn:
        return conn.execute("SELECT COUNT(*) FROM sound_effects WHERE category = ?", (category,)).fetchone()[0]


def create(category: str, name: str, extension: str, media_type: str, size_bytes: int,
           created_by: str) -> dict[str, Any]:
    sound_id = new_id("snd")
    data = {
        "id": sound_id,
        "category": category,
        "name": name,
        "filename": f"{sound_id}{extension}",
        "media_type": media_type,
        "size_bytes": size_bytes,
        "created_by": created_by,
        "created_at": now_iso(),
    }
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO sound_effects (id, category, name, filename, media_type, size_bytes, created_by, "
            "created_at) VALUES (:id, :category, :name, :filename, :media_type, :size_bytes, :created_by, "
            ":created_at)",
            data,
        )
    return data


def delete(sound_id: str) -> bool:
    with get_connection() as conn:
        return conn.execute("DELETE FROM sound_effects WHERE id = ?", (sound_id,)).rowcount > 0

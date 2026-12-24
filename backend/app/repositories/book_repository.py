"""Acesso a dados de `book_access` e `book_validation_log`.

Modo local (LOCAL_MODE=true): todos os livros do catálogo contam como liberados,
sem gravar nada no banco (ver app/core/local_mode.py).
"""

from typing import Any

from app.core import local_mode
from app.db.database import get_connection, new_id, now_iso
from app.services import book_catalog


def grant_access(user_email: str, book_id: str, file_sha256: str, score: float) -> None:
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO book_access (user_email, book_id, granted_at, file_sha256, score) "
            "VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT (user_email, book_id) DO UPDATE SET "
            "granted_at = excluded.granted_at, file_sha256 = excluded.file_sha256, "
            "score = excluded.score",
            (user_email, book_id, now_iso(), file_sha256, score),
        )


def list_access(user_email: str) -> dict[str, dict[str, Any]]:
    """Livros liberados para o usuário, indexados pelo id do livro."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT book_id, granted_at, score FROM book_access WHERE user_email = ?",
            (user_email,),
        ).fetchall()
    access = {r["book_id"]: dict(r) for r in rows}
    if local_mode.enabled():
        for book in book_catalog.load_catalog():
            access.setdefault(book["id"], {"book_id": book["id"], "granted_at": local_mode.LOCAL_GRANT, "score": 1.0})
    return access


def has_access(user_email: str, book_id: str) -> bool:
    if local_mode.enabled():
        return book_id in list_access(user_email)
    with get_connection() as conn:
        row = conn.execute(
            "SELECT 1 FROM book_access WHERE user_email = ? AND book_id = ?",
            (user_email, book_id),
        ).fetchone()
    return row is not None


def has_any_access(user_email: str) -> bool:
    if local_mode.enabled():
        return bool(list_access(user_email))
    with get_connection() as conn:
        row = conn.execute("SELECT 1 FROM book_access WHERE user_email = ? LIMIT 1", (user_email,)).fetchone()
    return row is not None


def users_with_access() -> set[str]:
    with get_connection() as conn:
        rows = conn.execute("SELECT DISTINCT user_email FROM book_access").fetchall()
    return {r["user_email"] for r in rows}


def revoke_all(user_email: str) -> int:
    """Remove os livros liberados: o usuário precisa enviar o PDF de novo."""
    with get_connection() as conn:
        cur = conn.execute("DELETE FROM book_access WHERE user_email = ?", (user_email,))
    return cur.rowcount


def log_attempt(
    user_email: str,
    book_id: str | None,
    accepted: bool,
    score: float,
    file_name: str | None,
    file_sha256: str | None,
    size_bytes: int | None,
    page_count: int | None,
) -> None:
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO book_validation_log (id, user_email, book_id, accepted, score, file_name, "
            "file_sha256, size_bytes, page_count, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (new_id("val"), user_email, book_id, int(accepted), score,
             (file_name or "")[:255], file_sha256, size_bytes, page_count, now_iso()),
        )

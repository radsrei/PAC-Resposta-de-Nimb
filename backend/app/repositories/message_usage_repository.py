"""
Acesso a dados da tabela `message_usage`: mensagens enviadas por usuário e por dia.

O dia é o do fuso horário do servidor (`local_today`), então o limite diário
zera à meia-noite dele.
"""

from app.db.database import get_connection, local_today


def reserve(email: str, limit: int | None) -> str | None:
    """
    Conta uma mensagem no dia de hoje, se ainda houver saldo (`limit` None = sem limite).
    Devolve o dia reservado, ou None se o limite já foi atingido.

    O INSERT e o UPDATE condicional rodam na mesma transação: perguntas enviadas ao
    mesmo tempo não conseguem passar do limite.
    """
    day = local_today()
    with get_connection() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO message_usage (user_email, day, count) VALUES (?, ?, 0)",
            (email, day),
        )
        if limit is None:
            cur = conn.execute(
                "UPDATE message_usage SET count = count + 1 WHERE user_email = ? AND day = ?",
                (email, day),
            )
        else:
            cur = conn.execute(
                "UPDATE message_usage SET count = count + 1 "
                "WHERE user_email = ? AND day = ? AND count < ?",
                (email, day, limit),
            )
    return day if cur.rowcount > 0 else None


def release(email: str, day: str) -> None:
    """Devolve uma mensagem reservada (a pergunta não foi respondida)."""
    with get_connection() as conn:
        conn.execute(
            "UPDATE message_usage SET count = count - 1 WHERE user_email = ? AND day = ? AND count > 0",
            (email, day),
        )


def get_usage(email: str) -> dict[str, int]:
    """Mensagens de hoje e o total já enviado pelo usuário."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT COALESCE(SUM(CASE WHEN day = ? THEN count END), 0) AS today, "
            "COALESCE(SUM(count), 0) AS total FROM message_usage WHERE user_email = ?",
            (local_today(), email),
        ).fetchone()
    return {"today": row["today"], "total": row["total"]}


def usage_by_user() -> dict[str, dict[str, int]]:
    """Uso de hoje e total de todos os usuários (tela de administração)."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT user_email, COALESCE(SUM(CASE WHEN day = ? THEN count END), 0) AS today, "
            "SUM(count) AS total FROM message_usage GROUP BY user_email",
            (local_today(),),
        ).fetchall()
    return {r["user_email"]: {"today": r["today"], "total": r["total"]} for r in rows}

"""
Persistência local em SQLite (biblioteca padrão, sem dependências extras).

Tabelas:
- users:                 contas de usuário (e-mail é a chave primária). `role`:
                         'pending' (inscrição aguardando aprovação), 'user' ou 'admin'
- auth_sessions:         sessões de login (apenas o hash do token é salvo)
- llm_connections:       conexões/credenciais de LLM (API key criptografada)
- chat_sessions:         conversas de cada usuário ("Perguntas Anteriores")
- chat_messages:         mensagens de cada conversa
- book_access:           livros liberados para cada usuário (após validar o PDF)
- book_validation_log:   histórico de tentativas de validação de livro
- allowed_emails:        lista de acesso (e-mails que podem entrar), mantida pelos admins
- treasure_rolls:        sorteios de tesouro de cada usuário (entrada e resultado)
- message_usage:         mensagens enviadas por usuário e por dia (limite diário e uso total);
                         independe das conversas, então apagar uma conversa não devolve o uso
- app_settings:          ajustes especiais da tela de admin (chave -> valor em JSON), como a
                         temperatura da volta do caos e o padrão dos efeitos sonoros
- sound_effects:         efeitos sonoros enviados pelos admins (o arquivo fica em data/sounds)

Segurança: todas as consultas usam parâmetros (`?`). Nenhum valor vindo do
usuário é concatenado em SQL, o que impede SQL injection.
"""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from app.core.config import settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    email                TEXT PRIMARY KEY,
    name                 TEXT NOT NULL,
    google_sub           TEXT UNIQUE,
    role                 TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('pending', 'user', 'admin')),
    is_active            INTEGER NOT NULL DEFAULT 1,
    last_login_at        TEXT,
    created_at           TEXT NOT NULL,
    updated_at           TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS auth_sessions (
    token_hash  TEXT PRIMARY KEY,
    user_email  TEXT NOT NULL REFERENCES users(email) ON DELETE CASCADE ON UPDATE CASCADE,
    created_at  TEXT NOT NULL,
    expires_at  TEXT NOT NULL,
    ip          TEXT,
    user_agent  TEXT
);

CREATE INDEX IF NOT EXISTS idx_auth_sessions_user ON auth_sessions (user_email);

CREATE TABLE IF NOT EXISTS llm_connections (
    id          TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    provider    TEXT NOT NULL,
    model       TEXT NOT NULL,
    base_url    TEXT,
    api_key     TEXT,
    temperature REAL,
    max_tokens  INTEGER,
    is_active   INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS chat_sessions (
    id         TEXT PRIMARY KEY,
    user_email TEXT REFERENCES users(email) ON DELETE CASCADE ON UPDATE CASCADE,
    title      TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS chat_messages (
    id         TEXT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES chat_sessions(id) ON DELETE CASCADE,
    role       TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content    TEXT NOT NULL,
    metadata   TEXT,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_chat_messages_session
    ON chat_messages (session_id, created_at);

CREATE TABLE IF NOT EXISTS book_access (
    user_email  TEXT NOT NULL REFERENCES users(email) ON DELETE CASCADE ON UPDATE CASCADE,
    book_id     TEXT NOT NULL,
    granted_at  TEXT NOT NULL,
    file_sha256 TEXT NOT NULL,
    score       REAL NOT NULL,
    PRIMARY KEY (user_email, book_id)
);

CREATE TABLE IF NOT EXISTS book_validation_log (
    id          TEXT PRIMARY KEY,
    user_email  TEXT REFERENCES users(email) ON DELETE CASCADE ON UPDATE CASCADE,
    book_id     TEXT,
    accepted    INTEGER NOT NULL,
    score       REAL NOT NULL,
    file_name   TEXT,
    file_sha256 TEXT,
    size_bytes  INTEGER,
    page_count  INTEGER,
    created_at  TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_book_validation_user
    ON book_validation_log (user_email, created_at);

CREATE TABLE IF NOT EXISTS allowed_emails (
    email       TEXT PRIMARY KEY,
    added_by    TEXT NOT NULL,
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS treasure_rolls (
    id             TEXT PRIMARY KEY,
    user_email     TEXT NOT NULL REFERENCES users(email) ON DELETE CASCADE ON UPDATE CASCADE,
    book_id        TEXT NOT NULL,
    creature       TEXT,
    nd             TEXT NOT NULL,
    treasure_type  TEXT NOT NULL,
    total_value    REAL NOT NULL,
    result         TEXT NOT NULL,
    created_at     TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_treasure_rolls_user
    ON treasure_rolls (user_email, created_at);

CREATE TABLE IF NOT EXISTS message_usage (
    user_email  TEXT NOT NULL REFERENCES users(email) ON DELETE CASCADE ON UPDATE CASCADE,
    day         TEXT NOT NULL,  -- AAAA-MM-DD no fuso horário do servidor
    count       INTEGER NOT NULL DEFAULT 0 CHECK (count >= 0),
    PRIMARY KEY (user_email, day)
);

CREATE TABLE IF NOT EXISTS app_settings (
    key         TEXT PRIMARY KEY,
    value       TEXT NOT NULL,  -- JSON
    updated_by  TEXT,
    updated_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sound_effects (
    id          TEXT PRIMARY KEY,
    category    TEXT NOT NULL CHECK (category IN ('waiting', 'answer')),
    name        TEXT NOT NULL,
    filename    TEXT NOT NULL UNIQUE,
    media_type  TEXT NOT NULL,
    size_bytes  INTEGER NOT NULL,
    created_by  TEXT,
    created_at  TEXT NOT NULL
);
"""


def now() -> datetime:
    return datetime.now(timezone.utc)


def local_today() -> str:
    """Dia corrente no fuso horário do servidor: o limite diário de mensagens zera à meia-noite dele."""
    return datetime.now().astimezone().date().isoformat()


def seconds_until_local_midnight() -> int:
    current = datetime.now().astimezone()
    midnight = (current + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return max(1, int((midnight - current).total_seconds()))


def now_iso() -> str:
    return now().isoformat()


def iso_in(**delta) -> str:
    return (now() + timedelta(**delta)).isoformat()


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex[:16]}"


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(settings.database_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _migrate(conn: sqlite3.Connection) -> None:
    """Ajusta bancos criados por versões anteriores."""
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(chat_sessions)")}
    if "user_email" not in columns:
        # Conversas antigas ficam sem dono (não aparecem para nenhum usuário)
        conn.execute(
            "ALTER TABLE chat_sessions ADD COLUMN user_email TEXT "
            "REFERENCES users(email) ON DELETE CASCADE ON UPDATE CASCADE"
        )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_chat_sessions_user ON chat_sessions (user_email, updated_at)"
    )
    # Login com e-mail e senha foi removido (só Google): os tokens de
    # recuperação de senha não têm mais uso. Colunas antigas de `users`
    # (password_hash etc.) permanecem em bancos existentes, sem uso.
    conn.execute("DROP TABLE IF EXISTS password_reset_tokens")


USERS_COLUMNS = (
    "email", "name", "google_sub", "role", "is_active", "last_login_at", "created_at", "updated_at",
)


def _migrate_users_role() -> None:
    """
    Bancos antigos têm `CHECK (role IN ('user', 'admin'))` em `users`, sem o papel
    'pending' das inscrições. O SQLite não altera CHECK: a tabela é recriada.

    Roda numa conexão própria com as chaves estrangeiras DESLIGADAS: com elas
    ligadas, o DROP da tabela antiga apagaria em cascata sessões e conversas.
    As tabelas filhas referenciam `users` pelo nome, então continuam válidas
    depois do RENAME. Colunas antigas sem uso (password_hash etc.) são descartadas.
    """
    conn = sqlite3.connect(settings.database_path, isolation_level=None)
    try:
        row = conn.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'users'").fetchone()
        if row is None or "'pending'" in row[0]:
            return
        old_columns = {r[1] for r in conn.execute("PRAGMA table_info(users)")}
        columns = ", ".join(c for c in USERS_COLUMNS if c in old_columns)
        create_new = SCHEMA.split("CREATE TABLE IF NOT EXISTS users (", 1)[1].split(");", 1)[0]
        conn.execute("PRAGMA foreign_keys = OFF")
        conn.execute("BEGIN")
        try:
            conn.execute("DROP TABLE IF EXISTS users_new")
            conn.execute(f"CREATE TABLE users_new ({create_new})")
            conn.execute(f"INSERT INTO users_new ({columns}) SELECT {columns} FROM users")
            conn.execute("DROP TABLE users")
            conn.execute("ALTER TABLE users_new RENAME TO users")
            if conn.execute("PRAGMA foreign_key_check").fetchone() is not None:
                raise RuntimeError("Migração de users quebraria chaves estrangeiras.")
            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            raise
    finally:
        conn.close()


def _backfill_message_usage(conn: sqlite3.Connection) -> None:
    """
    Na criação da tabela `message_usage`, conta as perguntas já gravadas nas conversas,
    para o uso total não começar do zero. O horário salvo é UTC: o dia é convertido
    para o fuso do servidor, igual ao das mensagens novas.
    """
    rows = conn.execute(
        "SELECT s.user_email, m.created_at FROM chat_messages m "
        "JOIN chat_sessions s ON s.id = m.session_id "
        "JOIN users u ON u.email = s.user_email "
        "WHERE m.role = 'user'"
    ).fetchall()
    usage: dict[tuple[str, str], int] = {}
    for row in rows:
        try:
            day = datetime.fromisoformat(row["created_at"]).astimezone().date().isoformat()
        except ValueError:
            continue
        key = (row["user_email"], day)
        usage[key] = usage.get(key, 0) + 1
    conn.executemany(
        "INSERT OR IGNORE INTO message_usage (user_email, day, count) VALUES (?, ?, ?)",
        [(email, day, count) for (email, day), count in usage.items()],
    )


def init_db() -> None:
    settings.database_path.parent.mkdir(parents=True, exist_ok=True)
    _migrate_users_role()
    with get_connection() as conn:
        had_usage = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'message_usage'"
        ).fetchone() is not None
        conn.executescript(SCHEMA)
        _migrate(conn)
        if not had_usage:
            _backfill_message_usage(conn)

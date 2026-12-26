"""
Espaço próprio do sorteio de tesouro: `TREASURE_DIR/<livro>.sqlite` (padrão `backend/data/tesouro/`).

É uma cópia das tabelas de tesouro do livro (Tabelas 8-1 a 8-15 no Tormenta20) e das
criaturas com ND e tipo de tesouro, já no formato do sorteio (faixas de d% numéricas).
É montada a partir do banco do livro (`tables-<data>.sqlite` e `chunks.jsonl`).

As criaturas vêm de todos os livros com banco pronto (Livro Básico, Ameaças de Arton,
Deuses de Arton...), cada uma com o livro de origem: pela regra, a ficha diz o tipo de
tesouro e as tabelas de sorteio são as do Capítulo 8 do Livro Básico.

Os suplementos não trazem d% para os seus itens (Heróis de Arton lista armas, armaduras
e acessórios específicos com categoria e preço; Ameaças de Arton, armas e armaduras novas).
Esses itens entram em `roll_tables` no mesmo formato das tabelas do Básico: cada tabela do
suplemento vira uma tabela d% com faixas iguais por item, ligada ao papel do sorteio que
ela amplia (`SUPPLEMENT_TABLES`), com o livro de origem e, nos itens específicos, a
categoria (`tier`: menor, media, maior). Quem filtra criaturas e itens pelos livros
liberados do usuário é o sorteio. O banco é refeito quando o banco de qualquer um desses
livros é reconstruído (o `built_at` de cada manifesto entra na assinatura).
"""

import json
import logging
import os
import re
import sqlite3
import threading
from contextlib import closing
from pathlib import Path

from app.core.config import settings
from app.services import book_catalog, lexical

# Tabelas do sorteio em cada livro: papel -> (chave da tabela, coluna/grupo usado)
SOURCES: dict[str, dict[str, str]] = {
    "t20-basico": {
        "nd": "8-1", "riqueza": "8-2", "diverso": "8-3", "equipamento": "8-4", "superior": "8-5",
        "encanto_arma": "8-8", "arma_especifica": "8-9", "encanto_armadura": "8-10",
        "armadura_especifica": "8-11", "pocao": "8-12",
        "acessorio_menor": "8-13", "acessorio_medio": "8-14", "acessorio_maior": "8-15",
    },
}
# Tabelas dos suplementos que ampliam o sorteio: (chave, papel, coluna fixa). Papel "acessorio" vai para
# acessorio_menor/medio/maior pela coluna Categoria; nos itens específicos a Categoria vira o `tier`.
SUPPLEMENT_TABLES: dict[str, list[tuple[str, str, str]]] = {
    "herois-de-arton": [
        ("3-1", "equipamento", "arma"), ("3-3", "equipamento", "armadura"),
        ("3-8", "arma_especifica", ""), ("3-9", "armadura_especifica", ""), ("3-11", "acessorio", ""),
    ],
    "ameacas-de-arton": [("3-1", "equipamento", "arma"), ("3-2", "equipamento", "armadura")],
}
# Muda quando o formato do banco de tesouro muda: o banco é refeito na próxima consulta
STORE_VERSION = 3
ACCESSORY_ROLES = {"menor": "acessorio_menor", "media": "acessorio_medio", "maior": "acessorio_maior"}
CATEGORIES = {"Menor": "menor", "Média": "media", "Maior": "maior"}
EQUIPMENT_COLUMNS = {"Arma": "arma", "Armadura": "armadura", "Esotérico": "esoterico"}
SUPERIOR_COLUMNS = {"Armas": "arma", "Armaduras/Escudos": "armadura", "Esotéricos": "esoterico"}
CREATURE = re.compile(r"^(.*?)\s+ND\s+(\d+(?:/\d+)?)\b")
TREASURE = re.compile(r"Tesouro\s+([^\n]+)")
TYPES = re.compile(r"^(Nenhum|Padrão|Metade|Dobro|Triplo)\b\s*(.*)$")
RANGE = re.compile(r"^(\d+)(?:-(\d+))?$")

SCHEMA = """
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE treasure_nd (
    nd TEXT, nd_value REAL, kind TEXT, roll_min INTEGER, roll_max INTEGER, result TEXT, page TEXT
);
CREATE TABLE roll_tables (
    role TEXT, category TEXT, roll_min INTEGER, roll_max INTEGER, result TEXT, detail TEXT,
    price TEXT, notes TEXT, label TEXT, page TEXT, tier TEXT, book_id TEXT, book_title TEXT
);
CREATE TABLE creatures (
    name TEXT, search TEXT, nd TEXT, nd_value REAL, treasure TEXT, treasure_note TEXT, page TEXT,
    book_id TEXT, book_title TEXT
);
CREATE INDEX idx_treasure_nd ON treasure_nd (nd, kind);
CREATE INDEX idx_roll_tables ON roll_tables (role, category, book_id, tier);
"""

_lock = threading.Lock()
logger = logging.getLogger("nimb.tesouro")


def nd_value(nd: str) -> float:
    if "/" in nd:
        top, bottom = nd.split("/", 1)
        return int(top) / int(bottom)
    return float(nd)


def normalize(text: str) -> str:
    return " ".join(lexical.tokens(text)) or text.lower().strip()


def store_path(book_id: str) -> Path:
    return settings.treasure_dir / f"{book_id}.sqlite"


def supported(book_id: str) -> bool:
    return book_id in SOURCES and book_catalog.tables_path(book_id) is not None


def _range(value: str) -> tuple[int, int] | None:
    match = RANGE.match(value.strip())
    if not match:
        return None
    low, high = int(match.group(1)), int(match.group(2) or match.group(1))
    return low, 100 if high == 0 else high


def _table(conn: sqlite3.Connection, key: str) -> tuple[str, str, list[dict]]:
    head = conn.execute("SELECT label, printed_start FROM book_tables WHERE key = ?", (key,)).fetchone()
    if head is None:
        raise LookupError(f"Tabela {key} não encontrada no banco do livro.")
    rows = conn.execute(
        "SELECT cells, notes, printed, grp FROM table_rows WHERE table_key = ? ORDER BY position", (key,)
    ).fetchall()
    return head[0], head[1], [
        {"cells": json.loads(c), "notes": json.loads(n), "page": p or head[1], "group": g or ""} for c, n, p, g in rows
    ]


def _nd_rows(conn, key: str) -> list[tuple]:
    _, _, rows = _table(conn, key)
    result = []
    for row in rows:
        cells, nd = row["cells"], row["cells"].get("ND", "")
        for kind, roll_col, result_col in (("dinheiro", "d% (Dinheiro)", "Dinheiro"), ("itens", "d% (Itens)", "Itens")):
            span = _range(cells.get(roll_col, ""))
            if nd and span:
                result.append((nd, nd_value(nd), kind, *span, cells.get(result_col, "—") or "—", row["page"]))
    return result


def _roll_rows(conn, role: str, key: str, book: tuple[str, str]) -> list[tuple]:
    label, _, rows = _table(conn, key)
    result = []
    for row in rows:
        cells = row["cells"]
        if role == "riqueza":
            for column, category in CATEGORIES.items():
                span = _range(cells.get(column, ""))
                if span:
                    result.append((role, category, *span, cells.get("Valor (T$)", ""), cells.get("Exemplos", ""),
                                   "", "[]", label, row["page"], "", *book))
            continue
        columns = EQUIPMENT_COLUMNS if role == "equipamento" else SUPERIOR_COLUMNS if role == "superior" else {}
        names = [k for k in cells if k != "d%"]
        category = next((columns[k] for k in names if k in columns), "")
        span = _range(cells.get("d%", ""))
        if not span or not names:
            continue
        name = cells[names[0]]
        detail = cells.get("Efeito", "")
        price = cells.get("Preço", "")
        result.append((role, category, *span, name, detail, price, json.dumps(row["notes"], ensure_ascii=False),
                       label, row["page"], "", *book))
    return result


def _spans(count: int) -> list[tuple[int, int]]:
    """Faixas de d% iguais para `count` itens (01-100), como as tabelas do Básico."""
    edges = [round(100 * n / count) for n in range(count + 1)]
    return [(edges[n] + 1, edges[n + 1]) for n in range(count)]


def _supplement_rows(book_id: str) -> list[tuple]:
    """Tabelas d% geradas dos itens de um suplemento (`SUPPLEMENT_TABLES`), no formato de `roll_tables`."""
    title = (book_catalog.vector_manifest(book_id) or {}).get("title", book_id)
    tables = book_catalog.tables_path(book_id) if book_id in SUPPLEMENT_TABLES else None
    if tables is None:
        return []
    groups: dict[tuple[str, str, str, str], list[tuple]] = {}
    with closing(sqlite3.connect(f"{tables.as_uri()}?mode=ro", uri=True)) as conn:
        for key, role, fixed in SUPPLEMENT_TABLES.get(book_id, []):
            try:
                label, _, rows = _table(conn, key)
            except LookupError:
                logger.warning("Tabela %s não encontrada em %s: itens dela ficam fora do sorteio.", key, book_id)
                continue
            for row in rows:
                cells = row["cells"]
                values = [v.strip() for v in cells.values()]
                price = next((v for v in values if v.startswith("T$")), "")
                tier = CATEGORIES.get(cells.get("Categoria", "").strip(), "")
                name = values[0] if values else ""
                if not name or not price or (fixed == "" and not tier):
                    continue  # linha quebrada ou sem preço/categoria (resto de cabeçalho, nota)
                target = ACCESSORY_ROLES[tier] if role == "acessorio" else role
                kept_tier = "" if role in ("acessorio", "equipamento") else tier
                # o grupo ("Escudos", "Armas Marciais > ...") vai no detalhe: a regra "apenas escudos" usa
                groups.setdefault((target, fixed, kept_tier, label), []).append(
                    (name, row["group"], price, json.dumps(row["notes"], ensure_ascii=False), row["page"]))
    result = []
    for (role, category, tier, label), items in groups.items():
        unique = list(dict.fromkeys(items))
        if len(unique) > 100:
            logger.warning("%s tem %d itens em %s: só os 100 primeiros entram no d%%.", label, len(unique), book_id)
            unique = unique[:100]
        for (low, high), (name, group, price, notes, page) in zip(_spans(len(unique)), unique):
            result.append((role, category, low, high, name, group, price, notes, label, page, tier, book_id, title))
    return result


def creature_books(book_id: str) -> list[str]:
    """Livros de onde saem criaturas e itens: o das tabelas primeiro, depois os outros com banco pronto."""
    others = [b["id"] for b in book_catalog.load_catalog() if b["id"] != book_id and book_catalog.vector_manifest(b["id"])]
    return [book_id, *others]


def _signature(book_id: str) -> str:
    """`built_at` de cada livro usado (tabelas e criaturas): muda quando qualquer banco é reconstruído."""
    books = {b: (book_catalog.vector_manifest(b) or {}).get("built_at") for b in creature_books(book_id)}
    return json.dumps({"store": STORE_VERSION, **books}, sort_keys=True)


def _creatures(book_id: str) -> list[tuple]:
    title = (book_catalog.vector_manifest(book_id) or {}).get("title", book_id)
    path = book_catalog.book_dir(book_id) / "chunks.jsonl"
    found: dict[str, list] = {}
    entry = None
    for line in path.read_text(encoding="utf-8").splitlines():
        chunk = json.loads(line)
        if chunk.get("kind") != "ameaca":
            continue
        match = CREATURE.match(chunk["title"])
        if match:
            name, nd = match.group(1).strip(), match.group(2)
            entry = found.setdefault(name, [name, normalize(name), nd, nd_value(nd), "", "", chunk["printed_start"]])
        if entry is None:
            continue
        treasure = TREASURE.search(chunk["text"])
        if treasure and not entry[4]:
            kind = TYPES.match(treasure.group(1).strip())
            entry[4] = kind.group(1) if kind else "Nenhum"
            entry[5] = (kind.group(2) if kind else f"especial: {treasure.group(1)}").strip(" .;,")
    missing = "tipo de tesouro não encontrado na ficha; usado Padrão"
    return [tuple(e[:4]) + (e[4] or "Padrão", e[5] if e[4] else missing, e[6], book_id, title)
            for e in found.values()]


def _build(book_id: str, built_at: str) -> None:
    roles = SOURCES[book_id]
    target = store_path(book_id)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(f".{target.name}.tmp")
    tmp.unlink(missing_ok=True)
    tables = book_catalog.tables_path(book_id)
    with closing(sqlite3.connect(f"{tables.as_uri()}?mode=ro", uri=True)) as source, closing(sqlite3.connect(tmp)) as out:
        out.executescript(SCHEMA)
        out.executemany("INSERT INTO treasure_nd VALUES (?,?,?,?,?,?,?)", _nd_rows(source, roles["nd"]))
        book = (book_id, (book_catalog.vector_manifest(book_id) or {}).get("title", book_id))
        for role, key in roles.items():
            if role != "nd":
                out.executemany("INSERT INTO roll_tables VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                                _roll_rows(source, role, key, book))
        for source_book in creature_books(book_id):
            out.executemany("INSERT INTO creatures VALUES (?,?,?,?,?,?,?,?,?)", _creatures(source_book))
            if source_book != book_id:
                out.executemany("INSERT INTO roll_tables VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                                _supplement_rows(source_book))
        labels = {r: source.execute("SELECT label, printed_start FROM book_tables WHERE key = ?", (k,)).fetchone()
                  for r, k in roles.items()}
        out.executemany("INSERT INTO meta VALUES (?,?)", [
            ("book_id", book_id), ("source_built_at", built_at),
            ("sources", json.dumps({r: list(v) for r, v in labels.items() if v}, ensure_ascii=False)),
        ])
        out.commit()
    os.replace(tmp, target)


def _current(book_id: str, built_at: str) -> bool:
    path = store_path(book_id)
    if not path.is_file():
        return False
    try:
        with closing(sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)) as conn:
            row = conn.execute("SELECT value FROM meta WHERE key = 'source_built_at'").fetchone()
    except sqlite3.Error:
        return False
    return row is not None and row[0] == built_at


def ensure(book_id: str) -> Path:
    """Caminho do banco de tesouro do livro, criado ou refeito se o banco do livro mudou."""
    manifest = book_catalog.vector_manifest(book_id)
    if manifest is None or not supported(book_id):
        raise LookupError(f"O livro '{book_id}' não tem tabelas de tesouro disponíveis.")
    signature = _signature(book_id)
    with _lock:
        if not _current(book_id, signature):
            _build(book_id, signature)
    return store_path(book_id)


def prepare_all() -> None:
    """Cria ou atualiza o banco de tesouro de cada livro que tem as tabelas (roda na subida da API)."""
    for book_id in SOURCES:
        if not supported(book_id):
            continue
        try:
            ensure(book_id)
        except (LookupError, OSError, sqlite3.Error) as exc:
            logger.warning("Banco de tesouro de %s não foi preparado: %s", book_id, exc)


def sources(conn: sqlite3.Connection) -> dict[str, list[str]]:
    """Rótulo e página de cada tabela usada no sorteio, para citar a fonte."""
    return json.loads(conn.execute("SELECT value FROM meta WHERE key = 'sources'").fetchone()[0])


def connect(book_id: str) -> sqlite3.Connection:
    conn = sqlite3.connect(f"{ensure(book_id).as_uri()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn

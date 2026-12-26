"""
Sorteio de tesouro com os suplementos: as criaturas de Ameaças/Deuses de Arton entram no
sorteio (com as tabelas do Livro Básico), só para quem liberou o livro delas, e o tipo
Triplo (Deuses de Arton) rola três vezes cada coluna da Tabela 8-1.

Os itens dos suplementos (Heróis de Arton) viram tabelas d% no banco de tesouro e entram
nas rolagens que ampliam, com um d% para o livro do item.

Os livros são montados à mão no vector_store temporário: manifesto, chunks.jsonl e um
SQLite de tabelas mínimo (a Tabela 8-1 com uma linha de ND; as outras, vazias ou com
poucas linhas).
"""

import json
import sqlite3
import uuid
from contextlib import closing

import pytest

from app.repositories import book_repository
from app.services import book_catalog, treasure, treasure_store
from tests.conftest import allow_email, login

USER = "jogador@nimb.test"
TABLE_KEYS = sorted(set(treasure_store.SOURCES["t20-basico"].values()))


def _chunk(index: int, title: str, text: str, page: str) -> dict:
    return {"index": index, "title": title, "path": title, "chapter": "Capítulo 7", "kind": "ameaca",
            "text": text, "page_start": int(page), "page_end": int(page), "printed_start": page, "printed_end": page}


def _write_book(book_id: str, title: str, chunks: list[dict], tables: bool = False,
                rows: dict[str, list[dict]] | None = None) -> None:
    root = book_catalog.book_dir(book_id)
    root.mkdir(parents=True, exist_ok=True)
    (root / "chunks.jsonl").write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in chunks),
                                       encoding="utf-8")
    manifest = {"book_id": book_id, "title": title, "built_at": uuid.uuid4().hex, "chroma_dir": "chroma-x",
                "collection": "chunks", "embedding": {"provider": "ollama", "model": "fake"}}
    if tables:
        manifest["tables_db"] = "tables-x.sqlite"
        conn = sqlite3.connect(root / "tables-x.sqlite")
        conn.executescript(
            "CREATE TABLE book_tables (key TEXT, number TEXT, title TEXT, label TEXT, chapter TEXT, page_start INT,"
            " page_end INT, printed_start TEXT, printed_end TEXT, columns TEXT, notes TEXT, chunks TEXT);"
            "CREATE TABLE table_rows (id INTEGER PRIMARY KEY, table_key TEXT, position INT, grp TEXT, name TEXT,"
            " cells TEXT, notes TEXT, page INT, printed TEXT, chunk_index INT, text TEXT);"
        )
        rows = rows if rows is not None else {key: [] for key in TABLE_KEYS}
        if "8-1" in rows:
            rows["8-1"] = [{"ND": "3", "d% (Dinheiro)": "01-100", "Dinheiro": "—", "d% (Itens)": "01-100", "Itens": "—"}]
        for key, items in rows.items():
            conn.execute("INSERT INTO book_tables (key, label, printed_start) VALUES (?, ?, '320')",
                         (key, f"Tabela {key}"))
            for position, cells in enumerate(items, 1):
                conn.execute("INSERT INTO table_rows (table_key, position, cells, notes, printed) VALUES (?, ?, ?, '[]', '321')",
                             (key, position, json.dumps(cells, ensure_ascii=False)))
        conn.commit()
        conn.close()
    (root / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    book_catalog.upsert_book({"id": book_id, "title": title})


BASIC_ROWS = {
    **{key: [] for key in TABLE_KEYS},
    "8-9": [{"d%": "01-100", "Arma": "Espada baronial", "Preço": "T$ 30.000"}],
    "8-13": [{"d%": "01-100", "Acessório": "Anel do sustento", "Preço": "T$ 3.000"}],
}
HEROES_ROWS = {
    "3-8": [{"Arma": "Adaga da bruma", "Categoria": "Média", "Preço": "T$ 27.000"},
            {"Arma": "Azagaia fantasma", "Categoria": "Maior", "Preço": "T$ 30.000"}],
    "3-11": [{"Acessório": "Algibeira mordedora", "Categoria": "Menor", "Preço": "T$ 1.000"},
             {"Acessório": "Ampulheta da", "Categoria": "", "Preço": ""},  # linha quebrada: fica fora
             {"Acessório": "Amuleto da visão etérea", "Categoria": "Menor", "Preço": "T$ 3.000"},
             {"Acessório": "Amuleto do amparo", "Categoria": "Média", "Preço": "T$ 10.500"}],
}


@pytest.fixture()
def books():
    _write_book("t20-basico", "Tormenta20 - Livro Básico", [
        _chunk(0, "Goblin ND 3", "Humanoide Pequeno. Pontos de Vida 10. Tesouro Padrão.", "290"),
    ], tables=True, rows=dict(BASIC_ROWS))
    _write_book("ameacas-de-arton", "Tormenta20 - Ameaças de Arton", [
        _chunk(0, "Goblin ND 3", "Goblin de Ameaças. Pontos de Vida 12. Tesouro Metade.", "80"),
        _chunk(1, "Sapo Atroz ND 3", "Animal Grande. Tesouro 1d4 doses de veneno batráquio (CD 17 para extrair).", "250"),
    ])
    _write_book("deuses-de-arton", "Tormenta20 - Deuses de Arton", [
        _chunk(0, "Gigante Sagrado ND 3", "Humanoide Enorme. Tesouro Triplo.", "300"),
    ])


@pytest.fixture()
def player(client, books):
    allow_email(USER)
    assert login(client, USER).status_code == 200
    return client


def _grant(*book_ids: str) -> None:
    for book_id in book_ids:
        book_repository.grant_access(USER, book_id, "0" * 64, 1.0)


def test_criaturas_so_dos_livros_liberados(player):
    _grant("t20-basico")
    names = {(c["name"], c["bookId"]) for c in player.get("/api/tesouro/criaturas?limit=1000").json()}
    assert names == {("Goblin", "t20-basico")}

    _grant("ameacas-de-arton", "deuses-de-arton")
    found = player.get("/api/tesouro/criaturas?limit=1000").json()
    assert {(c["name"], c["bookId"]) for c in found} == {
        ("Goblin", "t20-basico"), ("Goblin", "ameacas-de-arton"),
        ("Sapo Atroz", "ameacas-de-arton"), ("Gigante Sagrado", "deuses-de-arton"),
    }
    assert {c["bookTitle"] for c in found} >= {"Tormenta20 - Ameaças de Arton"}


def test_criatura_de_livro_nao_liberado_e_recusada(player):
    _grant("t20-basico")
    response = player.post("/api/tesouro/sortear", json={"creature": "Sapo Atroz"})
    assert response.status_code == 404


def test_mesmo_nome_em_dois_livros_respeita_o_livro_escolhido(player):
    _grant("t20-basico", "ameacas-de-arton")
    basic = player.post("/api/tesouro/sortear", json={"creature": "Goblin"}).json()
    assert basic["creature"]["bookId"] == "t20-basico" and basic["treasureType"] == "Padrão"
    other = player.post("/api/tesouro/sortear", json={"creature": "Goblin", "creatureBook": "ameacas-de-arton"}).json()
    assert other["creature"]["bookId"] == "ameacas-de-arton" and other["treasureType"] == "Metade"


def test_tesouro_triplo_rola_tres_vezes_cada_coluna(player):
    _grant("t20-basico", "deuses-de-arton")
    result = player.post("/api/tesouro/sortear", json={"creature": "Gigante Sagrado"}).json()
    assert result["treasureType"] == "Triplo"
    assert [r["column"] for r in result["rolls"]] == ["dinheiro"] * 3 + ["itens"] * 3


def test_tesouro_triplo_no_modo_informado(player):
    _grant("t20-basico", "deuses-de-arton")
    step = player.post("/api/tesouro/consultar", json={"creature": "Gigante Sagrado", "creatureBook": "deuses-de-arton",
                                                       "values": [10, 20]}).json()
    assert not step["done"] and "3ª de 3, tesouro Triplo" in step["next"]["purpose"]
    done = player.post("/api/tesouro/consultar", json={"creature": "Gigante Sagrado", "values": [10, 20, 30, 40, 50, 60]})
    assert done.json()["done"] is True


def test_recurso_natural_vira_tesouro_especial(player):
    _grant("t20-basico", "ameacas-de-arton")
    result = player.post("/api/tesouro/sortear", json={"creature": "Sapo Atroz"}).json()
    assert result["rolls"] == []
    assert any("veneno batráquio" in note for note in result["notes"])


def test_sem_livro_basico_nao_ha_tabelas_de_sorteio(player):
    _grant("ameacas-de-arton")
    assert player.get("/api/tesouro/criaturas").status_code == 428


def test_banco_de_tesouro_refeito_quando_suplemento_muda(player):
    _grant("t20-basico", "ameacas-de-arton")
    assert len(player.get("/api/tesouro/criaturas?limit=1000").json()) == 3
    _write_book("ameacas-de-arton", "Tormenta20 - Ameaças de Arton", [
        _chunk(0, "Kobold ND 3", "Monstro Pequeno. Tesouro Padrão.", "180"),
    ])
    names = {c["name"] for c in player.get("/api/tesouro/criaturas?limit=1000").json()}
    assert names == {"Goblin", "Kobold"}


def _roller(dice: treasure.Dice, books: list[str] | None):
    conn = treasure_store.connect("t20-basico")
    return conn, treasure._Roller(conn, dice, half=False, base="t20-basico", books=books)


@pytest.fixture()
def heroes(books):
    _write_book("herois-de-arton", "Tormenta20 - Heróis de Arton", [], tables=True, rows=dict(HEROES_ROWS))


def test_itens_do_suplemento_viram_tabela_d100_no_banco_de_tesouro(heroes):
    with closing(treasure_store.connect("t20-basico")) as conn:
        rows = [tuple(r) for r in conn.execute(
            "SELECT role, tier, roll_min, roll_max, result FROM roll_tables WHERE book_id = 'herois-de-arton' "
            "ORDER BY role, tier, roll_min")]
    assert rows == [
        ("acessorio_medio", "", 1, 100, "Amuleto do amparo"),
        ("acessorio_menor", "", 1, 50, "Algibeira mordedora"),
        ("acessorio_menor", "", 51, 100, "Amuleto da visão etérea"),
        ("arma_especifica", "maior", 1, 100, "Azagaia fantasma"),
        ("arma_especifica", "media", 1, 100, "Adaga da bruma"),
    ]


def test_d100_do_livro_escolhe_entre_basico_e_suplemento(heroes):
    # acessório menor: Básico tem 1 item e Heróis tem 2 -> livro: 01-33 Básico, 34-100 Heróis
    dice = treasure.TypedDice([50, 60])
    conn, roller = _roller(dice, ["t20-basico", "herois-de-arton"])
    with closing(conn):
        row, _, source = roller.pick("acessorio_menor", purpose="acessório")
    assert row["result"] == "Amuleto da visão etérea"
    assert source == "Heróis de Arton, Tabela 3-11, p. 321"
    assert "01-33: Livro Básico; 34-100: Heróis de Arton" in dice.log[0]["purpose"]
    assert roller.extra == {"Heróis de Arton"}

    conn, roller = _roller(treasure.TypedDice([10, 1]), ["t20-basico", "herois-de-arton"])
    with closing(conn):
        assert roller.pick("acessorio_menor")[0]["result"] == "Anel do sustento"


def test_item_especifico_do_suplemento_respeita_a_categoria(heroes):
    conn, roller = _roller(treasure.TypedDice([1]), ["t20-basico", "herois-de-arton"])
    with closing(conn):
        # arma específica de item menor: Heróis não tem nenhuma, só o Básico entra (sem d% de livro)
        assert roller.pick("arma_especifica", tier="menor")[0]["result"] == "Espada baronial"
    dice = treasure.TypedDice([100, 1])
    conn, roller = _roller(dice, ["t20-basico", "herois-de-arton"])
    with closing(conn):
        assert roller.pick("arma_especifica", tier="maior")[0]["result"] == "Azagaia fantasma"
    assert "categoria maior" in dice.log[1]["purpose"]


def test_suplemento_nao_liberado_fica_fora_do_sorteio(heroes):
    dice = treasure.TypedDice([1])
    conn, roller = _roller(dice, ["t20-basico"])
    with closing(conn):
        assert roller.pick("acessorio_menor")[0]["result"] == "Anel do sustento"
    assert len(dice.log) == 1 and not roller.extra

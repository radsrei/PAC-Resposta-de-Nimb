"""
Busca em vários livros: cada livro tem o seu banco (Chroma + chunks.jsonl), e a
classificação dos trechos é uma só para todos os livros consultados.

Os bancos são gravados de verdade (vector_builder.store) com vetores pequenos e
fixos; só o embedding da pergunta é simulado (sem Ollama).
"""

import math

import pytest

from app.services import lexical, retrieval
from app.services.embeddings import EmbeddingInfo

INFO = EmbeddingInfo(provider="ollama", model="fake-3d", dimension=3, passage_prefix="", query_prefix="")
QUESTION_VECTOR = [1.0, 0.0, 0.0]


def _unit(*values: float) -> list[float]:
    norm = math.sqrt(sum(v * v for v in values))
    return [v / norm for v in values]


def _write_book(book_id: str, title: str, entries: list[tuple[str, str, list[float]]]) -> None:
    from vector_builder.chunking import Chunk
    from vector_builder.store import write_book_store

    chunks = [
        Chunk(index=i, title=name, path=name, chapter="Capítulo 1", kind="geral", text=text,
              page_start=10 + i, page_end=10 + i, printed_start=str(8 + i), printed_end=str(8 + i))
        for i, (name, text, _) in enumerate(entries)
    ]
    write_book_store(
        {"id": book_id, "title": title}, chunks, [vector for _, _, vector in entries], INFO,
        params={}, source_sha256="0" * 64, page_count=100, profile={"name": "teste", "source": "teste"}, tables=[],
    )


class _FakeEmbedder:
    def embed_query(self, question: str) -> list[float]:
        return QUESTION_VECTOR


@pytest.fixture()
def books(monkeypatch):
    pytest.importorskip("chromadb")
    monkeypatch.setattr(retrieval, "query_embedder", lambda info: _FakeEmbedder())
    # Livro A: dois trechos muito próximos da pergunta
    _write_book("livro-a", "Livro A", [
        ("Bola de Fogo", "Bola de Fogo causa dano de fogo em área.", _unit(1, 0.05, 0)),
        ("Relâmpago", "Relâmpago causa dano de eletricidade em linha.", _unit(1, 0.2, 0)),
        ("Escudo", "Escudo concede bônus na Defesa.", _unit(0, 1, 0)),
    ])
    # Livro B: nada parecido com a pergunta
    _write_book("livro-b", "Livro B", [
        ("Taverna", "A taverna serve cerveja e ensopado.", _unit(0.3, 0, 1)),
        ("Estrada", "A estrada liga duas cidades do reino.", _unit(0.25, 1, 0)),
        ("Mapa", "O mapa mostra montanhas ao norte.", _unit(0.2, 0.5, 1)),
    ])
    yield ["livro-a", "livro-b"]
    # Fecha o Chroma: no Windows, a limpeza do vector_store falha com o arquivo aberto
    import gc

    from chromadb.api.client import SharedSystemClient

    retrieval._collection.cache_clear()
    lexical.book_index.cache_clear()
    SharedSystemClient.clear_system_cache()
    gc.collect()


def test_ranking_global_entre_livros(books):
    """O 1º lugar de um livro irrelevante não empata com o 1º lugar do livro certo."""
    passages = retrieval.search(books, "dano de fogo", k=3, hybrid=False, min_similarity=-1)
    assert [p.title for p in passages[:2]] == ["Bola de Fogo", "Relâmpago"]
    assert all(p.book_id == "livro-a" for p in passages[:2])


def test_resultado_igual_com_um_livro(books):
    """Com um livro só, a busca global dá o mesmo resultado da busca daquele livro."""
    alone = retrieval.search(["livro-a"], "dano de fogo", k=3, hybrid=True, min_similarity=-1)
    together = retrieval.search(books, "dano de fogo", k=10, hybrid=True, min_similarity=-1)
    assert [p.title for p in alone] == [p.title for p in together if p.book_id == "livro-a"][: len(alone)]


def test_similaridade_minima_filtra_livro_fora_do_tema(books):
    passages = retrieval.search(books, "dano de fogo", k=5, hybrid=True, min_similarity=0.9)
    assert passages and {p.book_id for p in passages} == {"livro-a"}


def test_livro_sem_banco_e_ignorado(books):
    passages = retrieval.search(["livro-a", "livro-inexistente"], "dano de fogo", k=2, hybrid=False, min_similarity=-1)
    assert {p.book_id for p in passages} == {"livro-a"}


def test_bm25_de_varios_livros_igual_a_indice_unico():
    docs_a = {"a:000000": lexical.tokens("bola de fogo dano fogo"), "a:000001": lexical.tokens("escudo defesa")}
    docs_b = {"b:000000": lexical.tokens("taverna cerveja"), "b:000001": lexical.tokens("fogo na lareira da taverna")}
    many = lexical.search_many([lexical.Bm25(docs_a), lexical.Bm25(docs_b)], "fogo taverna", 10)
    single = lexical.Bm25({**docs_a, **docs_b}).search("fogo taverna", 10)
    assert [d for d, _ in many] == [d for d, _ in single]
    assert all(math.isclose(x, y) for (_, x), (_, y) in zip(many, single))


def test_bm25_de_um_livro_igual_ao_search():
    index = lexical.Bm25({"a:0": lexical.tokens("bola de fogo"), "a:1": lexical.tokens("escudo de fogo e gelo")})
    assert lexical.search_many([index], "fogo gelo", 5) == index.search("fogo gelo", 5)

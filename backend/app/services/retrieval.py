"""
Busca dos trechos mais próximos da pergunta nos livros liberados.

Híbrida: os candidatos da busca vetorial (sentido) e da busca por palavras (BM25:
nomes, tabelas, termos exatos) são combinados por RRF. Cada livro tem o seu banco,
mas as duas classificações são globais (todos os livros consultados juntos), para
que a nota de um trecho dependa da relevância e não de quantos livros entraram. Todo trecho passa pelo
mesmo filtro de similaridade vetorial mínima, que barra perguntas fora do livro.
Trechos de tabela (a tabela ou uma linha dela) viram a tabela organizada do SQLite
do livro, com só as linhas encontradas quando a tabela é grande.
"""

import logging
import time
from collections import defaultdict
from dataclasses import dataclass, replace
from functools import lru_cache

from app.core.config import settings
from app.core.exceptions import RetrievalError
from app.services import book_catalog, book_tables, lexical
from app.services.embeddings import query_embedder

logger = logging.getLogger("nimb.rag")
RRF_K = 60


@dataclass(frozen=True)
class Passage:
    book_id: str
    book_title: str
    title: str
    path: str
    chapter: str
    kind: str
    page: str
    text: str
    similarity: float
    score: float = 0.0
    table: str = ""
    rows: tuple[int, ...] = ()

    @property
    def label(self) -> str:
        where = " > ".join(p for p in (self.chapter, self.path) if p)
        return f"{self.book_title} > {where}, p. {self.page}" if self.page else f"{self.book_title} > {where}"


@lru_cache(maxsize=16)
def _collection(chroma_dir: str, name: str):
    try:
        import chromadb
        from chromadb.config import Settings
    except ImportError as exc:
        raise RetrievalError("Pacote 'chromadb' não instalado na API: busca nos livros indisponível.") from exc
    client = chromadb.PersistentClient(path=chroma_dir, settings=Settings(anonymized_telemetry=False))
    return client.get_collection(name)


@dataclass
class _Book:
    """Um livro na busca: manifesto, coleção do Chroma e o vetor da pergunta no modelo dele."""
    book_id: str
    manifest: dict
    collection: object
    vector: list[float]


def _open_book(book_id: str, question: str, vectors: dict) -> _Book | None:
    manifest = book_catalog.vector_manifest(book_id)
    if manifest is None:
        return None
    info = manifest["embedding"]
    key = (info.get("provider"), info["model"], info.get("query_prefix", ""))
    if key not in vectors:
        vectors[key] = query_embedder(info).embed_query(question)
    try:
        collection = _collection(str(book_catalog.chroma_path(book_id)), manifest["collection"])
    except RetrievalError:
        raise
    except Exception as exc:
        logger.exception("Falha ao abrir o banco do livro %s", book_id)
        raise RetrievalError(f"Não foi possível consultar o banco do livro '{manifest['title']}'.") from exc
    return _Book(book_id, manifest, collection, vectors[key])


def _guarded(book: _Book, action):
    try:
        return action()
    except RetrievalError:
        raise
    except Exception as exc:
        logger.exception("Falha ao consultar o banco do livro %s", book.book_id)
        raise RetrievalError(f"Não foi possível consultar o banco do livro '{book.manifest['title']}'.") from exc


def _dense(books: list[_Book], candidates: int) -> list[str]:
    """
    Os `candidates` trechos mais próximos entre todos os livros. Os vetores são
    normalizados e o Chroma usa distância cosseno: similaridade = 1 - distância,
    comparável entre livros construídos com o mesmo modelo.
    """
    found: list[tuple[float, str]] = []
    for book in books:
        result = _guarded(book, lambda: book.collection.query(
            query_embeddings=[book.vector], n_results=candidates, include=["distances"]))
        found += [(1 - distance, doc_id) for doc_id, distance in zip(result["ids"][0], result["distances"][0])]
    found.sort(key=lambda item: item[0], reverse=True)
    return [doc_id for _, doc_id in found[:candidates]]


def _lexical(books: list[_Book], question: str, candidates: int) -> list[str]:
    indexes = [
        lexical.book_index(b.book_id, str(book_catalog.book_dir(b.book_id) / "chunks.jsonl"), b.manifest["built_at"])
        for b in books
    ]
    return [doc_id for doc_id, _ in lexical.search_many(indexes, question, candidates)]


def _ranked(books: list[_Book], question: str, hybrid: bool, candidates: int) -> dict[str, float]:
    """RRF sobre as posições globais (todos os livros juntos) da busca vetorial e da busca por palavras."""
    scores: dict[str, float] = defaultdict(float)
    for rank, doc_id in enumerate(_dense(books, candidates), start=1):
        scores[doc_id] += 1 / (RRF_K + rank)
    if hybrid:
        for rank, doc_id in enumerate(_lexical(books, question, candidates), start=1):
            scores[doc_id] += settings.rag_lexical_weight / (RRF_K + rank)
    return scores


def _passages(book: _Book, scores: dict[str, float], ids: list[str]) -> list[Passage]:
    found = _guarded(book, lambda: book.collection.get(ids=ids, include=["documents", "metadatas", "embeddings"]))
    return [
        Passage(
            book_id=book.book_id,
            book_title=book.manifest["title"],
            title=meta.get("title", ""),
            path=meta.get("path", ""),
            chapter=meta.get("chapter", ""),
            kind=meta.get("kind", ""),
            page=str(meta.get("printed_start") or meta.get("page_start") or ""),
            text=document,
            similarity=round(sum(a * b for a, b in zip(book.vector, embedding)), 4),
            score=scores[doc_id],
            table=meta.get("table") or "",
            rows=(meta["row"],) if meta.get("row") else (),
        )
        for doc_id, document, meta, embedding in zip(found["ids"], found["documents"], found["metadatas"], found["embeddings"])
    ]


def _with_table(passage: Passage) -> Passage:
    found = book_tables.table_text(passage.book_id, passage.table, set(passage.rows) or None)
    if found is None:
        return passage
    text, page = found
    return replace(passage, text=text, page=page or passage.page)


def _merge_tables(passages: list[Passage]) -> list[Passage]:
    """Uma passagem por tabela: as linhas achadas se somam; um trecho da tabela inteira vale a tabela toda."""
    result: list[Passage] = []
    position: dict[tuple[str, str], int] = {}
    for passage in passages:
        key = (passage.book_id, passage.table)
        if not passage.table or key not in position:
            position[key] = len(result)
            result.append(passage)
            continue
        first = result[position[key]]
        rows = first.rows + passage.rows if first.rows and passage.rows else ()
        result[position[key]] = replace(first, rows=rows)
    return [_with_table(p) if p.table else p for p in result]


def warm_up() -> None:
    """Carrega o modelo de embeddings, o banco e o índice de palavras de cada livro, para a 1ª pergunta não esperar."""
    started = time.monotonic()
    for book in book_catalog.load_catalog():
        if book_catalog.vector_manifest(book["id"]) is None:
            continue
        try:
            search([book["id"]], "aquecimento", k=1, min_similarity=-1)
        except Exception as exc:
            logger.warning("Aquecimento da busca falhou para %s: %s", book["id"], getattr(exc, "message", exc))
            return
    logger.info("Busca nos livros pronta (%.1fs).", time.monotonic() - started)


def search(book_ids: list[str], question: str, k: int | None = None, hybrid: bool | None = None,
           min_similarity: float | None = None, candidates: int | None = None) -> list[Passage]:
    """
    Os `k` trechos mais bem colocados entre todos os livros, acima da similaridade mínima.

    Cada livro tem o seu banco; a classificação é uma só para todos: um livro que não
    tem nada sobre a pergunta não ganha vaga só por ter sido consultado.
    """
    k = k or settings.rag_top_k
    hybrid = settings.rag_hybrid if hybrid is None else hybrid
    floor = settings.rag_min_similarity if min_similarity is None else min_similarity
    candidates = candidates or settings.rag_candidates
    vectors: dict = {}
    books = [book for book_id in dict.fromkeys(book_ids) if (book := _open_book(book_id, question, vectors))]
    if not books:
        return []
    scores = _ranked(books, question, hybrid, candidates)
    by_book: dict[str, list[str]] = defaultdict(list)
    for doc_id in scores:
        by_book[doc_id.split(":", 1)[0]].append(doc_id)
    passages = [p for book in books if by_book.get(book.book_id) for p in _passages(book, scores, by_book[book.book_id])]
    relevant = sorted((p for p in passages if p.similarity >= floor), key=lambda p: p.score, reverse=True)
    return _merge_tables(relevant[: k * 3])[:k]

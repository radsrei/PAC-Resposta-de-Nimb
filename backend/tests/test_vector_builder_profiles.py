"""
Perfis tipográficos dos livros e recursos do extrator usados pelos suplementos
(Ameaças, Deuses e Heróis de Arton): títulos que sobem na página (`hoist`), abas na
borda lateral (`side_margin`), várias faixas de texto corrido e a lista de livros
do `build-all`.
"""

import json
from pathlib import Path

import pytest

from vector_builder import extract
from vector_builder.extract import _hoisted, _Line, _zone
from vector_builder.profile import PROFILES_DIR, FontRule, load_profile

BOOKS_FILE = Path(extract.__file__).parent / "books.json"


def _line(text: str, bbox, hoist: bool = False) -> _Line:
    return _Line(text=text, rule=None, body=True, indent=False, cells=[], block=0, bold=False, hoist=hoist, bbox=bbox)


def test_hoist_sobe_titulo_para_antes_da_linha_mais_proxima_abaixo():
    # O PDF grava o título decorativo (topo da página) depois do texto que ele abre
    lines = [
        _line("texto da coluna 1", (50, 300, 280, 312)),
        _line("texto da coluna 2", (290, 300, 520, 312)),
        _line("Aharadak", (60, 60, 500, 160), hoist=True),
        _line("DEUS DA TORMENTA", (190, 220, 400, 240), hoist=True),
    ]
    assert [l.text for l in _hoisted(lines)] == ["Aharadak", "DEUS DA TORMENTA", "texto da coluna 1", "texto da coluna 2"]


def test_hoist_titulo_de_tabela_fica_antes_do_cabecalho_dela():
    lines = [
        _line("poder no pé da página", (70, 420, 290, 440)),
        _line("Divindade | Poderes", (75, 84, 420, 96)),
        _line("Aharadak | Corromper Equipamento", (75, 103, 420, 115)),
        _line("Tabela 1-2: Novos Poderes", (174, 64, 426, 76), hoist=True),
    ]
    assert [l.text for l in _hoisted(lines)][:2] == ["poder no pé da página", "Tabela 1-2: Novos Poderes"]


def test_hoist_sem_linha_abaixo_fica_no_fim():
    lines = [_line("texto", (50, 100, 280, 112)), _line("Título", (300, 600, 500, 650), hoist=True)]
    assert [l.text for l in _hoisted(lines)] == ["texto", "Título"]


def test_zona_lateral_so_com_side_margin():
    tab = (8, 248, 18, 300)  # aba vertical na borda esquerda
    assert _zone(tab, 780, 0.08) == "body"
    assert _zone(tab, 780, 0.08, 581, 0.06) == "side"
    # topo e rodapé têm prioridade (número da página fica no canto)
    assert _zone((16, 750, 28, 762), 780, 0.08, 581, 0.06) == "bottom"


def test_perfil_aceita_varias_faixas_de_corpo(tmp_path):
    path = tmp_path / "livro.json"
    path.write_text(json.dumps({
        "name": "teste",
        "body": [{"font": "^Iowan-Roman$", "size": [9.25, 10.3]}, {"font": "^Iowan-Bold$", "size": [9.25, 9.85]}],
        "rules": [{"role": "heading", "font": "^Big$", "size": [38, 999], "level": 0, "hoist": True},
                  {"role": "text", "font": "^Epiteto$", "hoist": True}],
    }), encoding="utf-8")
    profile = load_profile(path)
    assert profile.is_body("Iowan-Roman", 10.2)
    assert profile.is_body("Iowan-Bold", 9.5)
    assert not profile.is_body("Iowan-Bold", 10.0)  # cabeçalho de tabela não é texto corrido
    assert profile.rule_for("Big", 100, "body").hoist


def test_perfil_antigo_continua_valido():
    profile = load_profile(PROFILES_DIR / "t20-basico.json")
    assert profile.is_body("IowanOldStyle-Roman", 9.5) and profile.extra_body == []
    assert profile.side_margin == 0.0 and not any(r.hoist for r in profile.rules)


def test_regra_invalida_recusada(tmp_path):
    path = tmp_path / "ruim.json"
    path.write_text(json.dumps({"name": "x", "body": {"font": ".", "size": [9, 10]},
                                "rules": [{"role": "heading", "zone": "meio"}]}), encoding="utf-8")
    with pytest.raises(ValueError):
        load_profile(path)


def test_livros_do_build_all_tem_perfil():
    from vector_builder.cli import load_books_list

    books = load_books_list(BOOKS_FILE)
    assert {b["id"] for b in books} >= {"t20-basico", "ameacas-de-arton", "deuses-de-arton", "herois-de-arton"}
    for book in books:
        profile = load_profile(PROFILES_DIR / f"{book['id']}.json")
        assert profile.rules, book["id"]


def test_capitular_e_numero_de_capitulo_nao_viram_titulo():
    rule = FontRule("heading", font="^Big$", size=(38, 999), level=0, hoist=True)

    class Page:
        number = 0
        rect = type("R", (), {"height": 780, "width": 581})()

    class Profile:
        margin, side_margin, drop_unmatched_margin = 0.08, 0.0, False

        def rule_for(self, font, size, zone, text=""):
            return rule

    reader = extract._PageReader(Page(), Profile(), {})
    span = {"font": "Big", "size": 80, "bbox": (50, 100, 90, 180)}
    assert reader._keep({**span, "text": "Q"}) is None and reader.dropcap == "Q"
    assert reader._keep({**span, "text": "2"}) is None
    assert reader._keep({**span, "text": "Dragões"}) == ("Dragões", rule, True)

"""
Montagem das tabelas dos livros (vector_builder): nomes em duas linhas, cabeçalho numa
célula só, texto longo numa coluna de dentro e o "ND" ao lado do nome da criatura.
Casos vistos no Heróis de Arton (Tabelas 3-9 e 3-11) e no Livro Básico (Tabela 8-2).
"""

from vector_builder.chunking import _Entry, _entries
from vector_builder.extract import Element, _add, _hoisted, _Line
from vector_builder.profile import FontRule
from vector_builder.tables import build_tables

HEADING = FontRule(role="heading", font=".", size=(10.0, 12.0), level=3, kind="tabela", detour="body", hoist=True)


def _el(cells, row=None, bold=False, body=False) -> Element:
    text = " | ".join(t for _, _, t in cells)
    return Element("text", text, "Cap", 1, 1, body=body, row=len(cells) > 1 if row is None else row,
                   bold=bold, cells=list(cells))


def _table(*elements: Element, title="Tabela 3-11: Acessórios específicos"):
    entry = _Entry([title], "Cap", "tabela", list(elements))
    return build_tables([entry], {1: "265"})[0]


def _line(text, cells, bbox=(0, 0, 0, 0), rule=None, hoist=False) -> _Line:
    return _Line(text=text, rule=rule, body=False, indent=False, cells=cells, block=1, bold=False,
                 hoist=hoist, bbox=bbox)


def test_nome_em_duas_linhas_vira_uma_linha_so_da_tabela():
    # "Ampulheta da / harmonia temporal": categoria e preço vêm numa linha à parte, centralizados
    table = _table(
        _el([(79, 133, "Acessório"), (186, 282, "Categoria Preço")], bold=True),
        _el([(79, 156, "Algibeira mordedora"), (201, 225, "Menor"), (251, 282, "T$ 1.000")]),
        _el([(79, 152, "Ampulheta da harmonia temporal")], row=False),
        _el([(201, 224, "Média"), (249, 284, "T$ 10.500")]),
        _el([(79, 169, "Amuleto da visão etérea"), (201, 225, "Menor"), (251, 282, "T$ 3.000")]),
    )
    assert [list(r.cells.values()) for r in table.rows] == [
        ["Algibeira mordedora", "Menor", "T$ 1.000"],
        ["Ampulheta da harmonia temporal", "Média", "T$ 10.500"],
        ["Amuleto da visão etérea", "Menor", "T$ 3.000"],
    ]


def test_continuacao_minuscula_entra_na_celula_do_nome():
    elements: list[Element] = []
    first = _line("Ampulheta da", [(79, 134, "Ampulheta da")])
    _add(elements, first, 1, "Cap", None, None)
    _add(elements, _line("harmonia temporal", [(79, 152, "harmonia temporal")]), 1, "Cap", first, None)
    assert elements[0].cells == [(79, 152, "Ampulheta da harmonia temporal")]


def test_linha_de_outra_coluna_nao_entra_na_celula():
    # tabela de classe: "1º" sozinho e o texto da 2ª coluna logo abaixo, mais à direita
    elements: list[Element] = []
    first = _line("1º", [(70, 80, "1º")])
    _add(elements, first, 1, "Cap", None, None)
    _add(elements, _line("magias (1º círculo)", [(140, 230, "magias (1º círculo)")]), 1, "Cap", first, None)
    assert elements[0].cells == [(70, 80, "1º")]


def test_cabecalho_numa_celula_so_espera_a_linha_com_todas_as_colunas():
    # Tabela 3-9: "Armadura/Escudo Categoria Preço" vem numa célula; a 1ª armadura tem o nome em duas linhas
    table = _table(
        _el([(318, 520, "Armadura/Escudo Categoria Preço")], row=False, bold=True, body=True),
        _el([(318, 380, "Armadura das sombras profundas")], row=False),
        _el([(440, 461, "Maior"), (487, 522, "T$ 40.500")]),
        _el([(318, 422, "Armadura do dragão ancião"), (440, 461, "Maior"), (484, 525, "T$ 100.000")]),
        title="Tabela 3-9: Armaduras & Escudos Específicos",
    )
    assert table.columns == ["Armadura/Escudo", "Categoria", "Preço"]
    assert [list(r.cells.values()) for r in table.rows] == [
        ["Armadura das sombras profundas", "Maior", "T$ 40.500"],
        ["Armadura do dragão ancião", "Maior", "T$ 100.000"],
    ]


def test_cabecalho_em_negrito_apos_o_titulo_nao_encerra_a_tabela():
    elements = [
        Element("heading", "Tabela 3-9: Armaduras", "Cap", 1, 1, 3, "tabela", "body"),
        _el([(318, 520, "Armadura/Escudo Categoria Preço")], row=False, bold=True, body=True),
        _el([(318, 422, "Armadura do dragão ancião"), (440, 461, "Maior"), (484, 525, "T$ 100.000")]),
    ]
    entry = _entries(elements)[0]
    assert entry.heading_kind == "tabela" and len(entry.paragraphs) == 2


def test_texto_longo_em_coluna_de_dentro_continua_a_linha_e_rodape_vira_nota():
    # Tabela 8-2: "Exemplos" em várias linhas; o rodapé com marcador continua sendo nota
    table = _table(
        _el([(55, 80, "Menor"), (183, 230, "Valor (T$)"), (350, 380, "Exemplos")], bold=True),
        _el([(63, 90, "56-70"), (198, 240, "4d6x10 (140)")]),
        _el([(253, 520, "Ametista ou pérola branca (1/2); lingote de prata ou cálice de prata com gemas (1).")],
            row=False),
        _el([(60, 520, "1Apenas escudos. Para armaduras, role novamente e anote o resultado na ficha.")], row=False),
        title="Tabela 8-2: Riquezas",
    )
    assert table.rows[0].cells["Exemplos"].startswith("Ametista ou pérola branca")
    assert table.notes == ["1Apenas escudos. Para armaduras, role novamente e anote o resultado na ficha."]


def test_nd_ao_lado_do_nome_mas_titulo_de_tabela_nao():
    name = _line("Goblin", [], bbox=(60, 100, 140, 116), rule=HEADING)
    other = _line("Texto", [], bbox=(60, 130, 280, 142))
    nd = _line("ND 3", [], bbox=(230, 100, 280, 116), hoist=True)
    assert [l.text for l in _hoisted([name, other, nd])] == ["Goblin", "ND 3", "Texto"]
    # título de tabela (com regra) na mesma altura de um título da outra coluna: sobe para antes do texto abaixo dele
    table = _line("Tabela 3-2: Munições", [], bbox=(320, 100, 520, 116), rule=HEADING, hoist=True)
    below = _line("Item | Preço", [], bbox=(320, 130, 520, 142))
    assert [l.text for l in _hoisted([name, other, below, table])] == ["Goblin", "Texto", "Tabela 3-2: Munições", "Item | Preço"]

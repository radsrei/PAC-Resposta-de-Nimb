"""Respostas do Nimb: chances fixas, avaliação da pergunta (Regras 1, 2 e 3), alucinação e
volta do caos, com a LLM simulada."""

from datetime import datetime, timedelta
from time import perf_counter

import pytest

from app.services import chaos, llm_client
from app.services.llm_client import LLMResult, LLMTimeoutError

BOOK_ANSWER = "Bola de Fogo causa 6d6 de dano de fogo e custa 3 PM (Tormenta20, p. 190)."
CONNECTION = {"provider": "deepseek", "name": "teste", "api_key": "x", "temperature": 0.7}


def test_chances_fixas_da_regra():
    assert [float(chaos.effective_chance(level)) for level in chaos.LEVELS] == [0.2, 0.45, 0.65, 0.85]
    start = datetime(2026, 12, 6)
    for level, expected in zip(chaos.LEVELS, (0.2, 0.45, 0.65, 0.85)):
        hits = sum(
            chaos.compute_roll("quanto dano causa", level, start + timedelta(seconds=s), 7)["hallucinated"]
            for s in range(3600)
        )
        assert hits / 3600 == expected


@pytest.mark.parametrize("question, rule", [
    ("Quanto de dano causa Bola de Fogo?", 1),
    ("Quantos PM gasto para lançar 3 vezes?", 2),
    ("Qual o total se eu acertar duas vezes?", 2),
    ("Me dá um exemplo de como funciona o teste de Furtividade", 2),
    ("O que é a condição Atordoado?", 1),
    ("Como posso falar com o rei de Valkaria?", 3),
    ("O que poderia ser feito para fugir da prisão?", 3),
    ("Posso fazer do jeito que quiser?", 3),
])
def test_avaliacao_por_palavras(question, rule):
    assert chaos.evaluate_by_words(question) == rule


@pytest.fixture
def fake_llm(monkeypatch):
    state = {"rule": "1", "calls": []}

    def generate(connection, system, messages, timeout=None):
        prompt = messages[-1]["content"]
        kind = prompt.split()[0] if not prompt.startswith("Nimb decidiu") else "ALUCINA"
        state["calls"].append({"kind": kind, "temperature": connection.get("temperature")})
        if prompt.startswith("Classifique"):
            text = state["rule"]
        elif prompt.startswith("VOLTA DO CAOS"):
            text = "[ABERTURA]\nAbertura embaralhada.\n[COMPLEMENTO]\nComplemento embaralhado."
        elif prompt.startswith("VOLTA DE RESPOSTA COM ALUCINAÇÃO"):
            text = "[ABERTURA]\nAbertura alucinada.\n[LIVRO]\nLivro.\n[RESPOSTA]\nSugestões alucinadas."
        elif prompt.startswith("VOLTA DE RESPOSTA"):
            text = "[LIVRO]\nLivro.\n[RESPOSTA]\nResposta ao caso."
        elif prompt.startswith("Nimb decidiu"):
            text = "[ABERTURA]\nAbertura alucinada.\n[COMPLEMENTO]\nComplemento alucinado."
        else:
            text = BOOK_ANSWER
        return LLMResult(text, "deepseek", "deepseek-chat", 1)

    monkeypatch.setattr(llm_client, "generate", generate)
    return state


def _answer(hallucinate: bool, chaos_round: bool = False) -> chaos.ChaosResult:
    return chaos.answer(
        CONNECTION, system="sys", messages=[{"role": "user", "content": "Pergunta?"}],
        level=chaos.LEVELS[0], hallucinate=hallucinate, is_refusal=lambda _: False,
        question_started=perf_counter(), chaos_round=chaos_round,
    )


@pytest.mark.parametrize("rule, hallucinate, expected, calls", [
    ("1", False, [BOOK_ANSWER], ["Pergunta?", "Classifique"]),
    ("1", True, ["Abertura alucinada.", BOOK_ANSWER, "Complemento alucinado."],
     ["Pergunta?", "Classifique", "ALUCINA"]),
    ("2", False, ["Livro.", "Resposta ao caso."], ["Pergunta?", "Classifique", "VOLTA"]),
    ("2", True, ["Abertura alucinada.", "Livro.", "Resposta ao caso.", "Complemento alucinado."],
     ["Pergunta?", "Classifique", "VOLTA", "ALUCINA"]),
    ("3", False, ["Livro.", "Resposta ao caso."], ["Pergunta?", "Classifique", "VOLTA"]),
    ("3", True, ["Abertura alucinada.", "Livro.", "Sugestões alucinadas."],
     ["Pergunta?", "Classifique", "VOLTA"]),
])
def test_estrutura_de_cada_regra(fake_llm, rule, hallucinate, expected, calls):
    fake_llm["rule"] = rule
    result = _answer(hallucinate)
    assert result.answer_rule == int(rule)
    assert result.llm.text == "\n\n".join(expected)
    assert result.hallucinated is hallucinate
    assert [c["kind"] for c in fake_llm["calls"]] == calls


def test_regra_nimb_soma_a_volta_do_caos(fake_llm):
    result = _answer(hallucinate=True, chaos_round=True)
    assert result.llm.text == f"Abertura embaralhada.\n\n{BOOK_ANSWER}\n\nComplemento embaralhado."
    assert result.chaos_rounds == 1 and len(result.themes) == 2
    assert fake_llm["calls"][-1]["temperature"] == chaos.CHAOS_TEMPERATURE_DEFAULT


def test_sem_alucinacao_nao_ha_volta_do_caos(fake_llm):
    result = _answer(hallucinate=False, chaos_round=True)
    assert result.llm.text == BOOK_ANSWER
    assert not result.hallucinated and result.chaos_rounds == 0


def test_avaliacao_sem_resposta_usa_as_palavras(monkeypatch):
    def generate(connection, system, messages, timeout=None):
        if messages[-1]["content"].startswith("Classifique"):
            raise LLMTimeoutError("lento")
        return LLMResult(BOOK_ANSWER, "deepseek", "deepseek-chat", 1)

    monkeypatch.setattr(llm_client, "generate", generate)
    result = chaos.answer(
        CONNECTION, system="sys", messages=[{"role": "user", "content": "O que é Atordoado?"}],
        level=chaos.LEVELS[0], hallucinate=False, is_refusal=lambda _: False,
        question_started=perf_counter(),
    )
    assert result.answer_rule == 1 and result.llm.text == BOOK_ANSWER


def test_formato_invalido_mantem_a_resposta_dos_livros(monkeypatch):
    monkeypatch.setattr(
        llm_client, "generate",
        lambda connection, system, messages, timeout=None: LLMResult(
            BOOK_ANSWER if messages[-1]["content"] == "Pergunta?" else "texto sem marcadores",
            "deepseek", "deepseek-chat", 1,
        ),
    )
    result = _answer(hallucinate=True, chaos_round=True)
    assert result.llm.text == BOOK_ANSWER and not result.hallucinated

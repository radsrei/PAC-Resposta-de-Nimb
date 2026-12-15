"""
Níveis de caos do Nimb: Baixo, Médio, Alto e Louco.

Cada nível define:
- `harness_rounds`: voltas de revisão da resposta contra os trechos dos livros
  (Baixo 0, Médio 1, Alto 2, Louco 3). Cada volta é uma chamada extra à LLM que
  confere regras, números e citações e devolve a resposta corrigida;
- `hallucination_chance`: chance fixa de alucinar, definida no código (HALLUCINATION_CHANCES):
  Baixo 20%, Médio 45%, Alto 65%, Louco 85%.

Fluxo de uma pergunta (`answer`):
  resposta -> voltas de harness -> avaliação da escrita da pergunta (`_evaluate`) ->
  volta de resposta e/ou alucinação conforme a regra -> volta do caos (Regra Nimb ligada).

A avaliação escolhe uma de três regras de resposta (LLM rápida; sem tempo ou sem resposta
válida, `evaluate_by_words`). Partes montadas pelo código (`_assemble`), cada uma em seu parágrafo:

  Regra 1 - objetiva ("quanto de dano causa Bola de Fogo?"):
    normal:    livro
    alucinada: alucina + livro + resto da alucinação
  Regra 2 - dúvida e exemplificação/cálculo ("quantos PM gasto para lançar 3 vezes?"):
    normal:    livro + resposta da pergunta (conta ou exemplo no contexto pedido)
    alucinada: alucina + livro + resposta da pergunta + resto da alucinação
               (duas voltas: uma de resposta, outra de alucinação)
  Regra 3 - contexto ou cenário hipotético ("o que poderia ser feito?", "como posso falar?"):
    normal:    livro + resposta com as sugestões pedidas
    alucinada: alucina + livro + alucinação com a resposta do que pediu
               (resposta e alucinação na mesma volta, `_hallucinate_scenario`)

Respostas e sugestões ficam no sistema Tormenta20 e no mundo de Arton, com as regras dos trechos.
O texto alucinado traz um tema sorteado de HALLUCINATION_THEMES: fato curioso (do Brasil) ou
científico, trecho de livro famoso de fantasia, bordão da cultura brasileira ou letra/artista
de música brasileira. Nas Regras 1 e 2 a LLM da alucinação só escreve abertura e complemento:
livro e resposta ficam entre eles sem passar por ela.

Com a Regra Nimb ligada, a alucinação ganha mais uma volta, a "volta do caos" (`_chaos_round`):
não melhora a resposta, só reescreve abertura e complemento misturando um segundo tema
sorteado, com a temperatura ajustada pelo admin (0,5 a 1,5; padrão 1,0), para deixar a
alucinação mais aleatória.

Há dois modos, escolhidos no front (botão "Regra Nimb"):

1. Regra Nimb ligada: resultado = (A + B / C) % 42, com divisão decimal, onde
     A = palavras da pergunta (cada separação por espaço) x primo sorteado de 2 a 97,
     B = dia + mês + ano + hora + minuto + segundo do registro da rolagem (CHAOS_TIMEZONE),
     C = DIVISOR = 20, igual para todos os níveis.
   Nimb alucina se a parte decimal do resultado for MENOR que `hallucination_chance`.
   Como A é inteiro, a parte decimal é (B mod 20) / 20: vale 0,00; 0,05; ... 0,95, cada valor
   com a mesma chance (o segundo percorre 0 a 59, múltiplo de 20). Assim a chance real é
   exatamente a do nível: 4/20 = 20%, 9/20 = 45%, 13/20 = 65% e 17/20 = 85%.
   Ex.: 7 palavras x 3 às 27/10/2026 14:05:09 -> (21 + 2091 / 20) % 42 = 41,55; decimal 0,55:
   alucina no Alto (0,55 < 0,65) e no Louco, não no Baixo nem no Médio.
   A rolagem é feita antes da pergunta (`POST /api/rag/roll`), para o front já mostrar o
   "pensamento" da alucinação.
2. Regra Nimb desligada: depois da busca nos livros, sorteia com `hallucination_chance`
   como probabilidade (`roll_by_chance`).

No modo 1, o resultado vai num token assinado que o front devolve na pergunta,
sem poder alterá-lo (`create_roll` / `read_roll`).

As voltas de revisão são configuráveis no `.env` (CHAOS_HARNESS_ROUNDS); as chances de
alucinação são estáticas. A pergunta inteira tem ANSWER_TIME_BUDGET segundos: cada chamada
à LLM recebe só o tempo que resta e uma volta só começa se couber. Antes das revisões fica
reservado o tempo da avaliação, de uma volta de resposta e, quando o dado manda alucinar, da
alucinação (e da volta do caos). Assim a requisição termina antes do limite de ~100 s do
Cloudflare (erro 524).
"""

import logging
import random
import re
from dataclasses import dataclass
from datetime import datetime
from fractions import Fraction
from time import perf_counter
from typing import Any, Callable
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.core.config import settings
from app.core.crypto import seal, unseal
from app.core.exceptions import AppError
from app.repositories import settings_repository
from app.services import llm_client
from app.services.llm_client import LLMError, LLMResult, LLMTimeoutError, Message

logger = logging.getLogger("nimb.chaos")

# Menor tempo (s) que vale dar a uma chamada extra à LLM (revisão ou alucinação)
MIN_EXTRA_CALL_SECONDS = 15.0


@dataclass(frozen=True)
class ChaosLevel:
    id: int
    label: str
    tone: str
    harness_rounds: int
    hallucination_chance: Fraction


_TONES = (
    ("Baixo", "responda de forma objetiva, precisa e direta, sem floreios."),
    ("Médio", "responda com clareza, com um leve toque da personalidade excêntrica de Nimb."),
    ("Alto", "responda com bastante personalidade caótica e humor."),
    ("Louco", "responda de forma teatral e imprevisível, como o próprio Deus do Caos."),
)

# Chance (%) de alucinar de cada nível: Baixo, Médio, Alto, Louco. Estática, fora do `.env`.
HALLUCINATION_CHANCES = (20, 45, 65, 85)

LEVELS: tuple[ChaosLevel, ...] = tuple(
    ChaosLevel(
        i,
        label,
        tone,
        settings.chaos_harness_rounds[i],
        Fraction(HALLUCINATION_CHANCES[i], 100),
    )
    for i, (label, tone) in enumerate(_TONES)
)


def get_level(level: int) -> ChaosLevel:
    return LEVELS[max(0, min(level, len(LEVELS) - 1))]


# C da regra: fixo em 20, a parte decimal anda de 0,05 em 0,05 e as chances acima saem exatas
DIVISOR = 20
# Multiplicadores de A: primos de 1 a 100
PRIMES = tuple(p for p in range(2, 101) if all(p % d for d in range(2, int(p**0.5) + 1)))


def effective_chance(level: ChaosLevel) -> Fraction:
    """Chance real da regra: a parte decimal é k/DIVISOR, com k de 0 a DIVISOR-1 igualmente provável."""
    return Fraction(sum(Fraction(k, DIVISOR) < level.hallucination_chance for k in range(DIVISOR)), DIVISOR)


ROLL_TTL = 300  # segundos para usar a rolagem na pergunta


MODULUS = 42


def count_words(prompt: str) -> int:
    return len(prompt.split())


def _now() -> datetime:
    try:
        return datetime.now(ZoneInfo(settings.chaos_timezone))
    except ZoneInfoNotFoundError:
        return datetime.now()  # sem base de fusos no sistema: hora local do servidor


def compute_roll(prompt: str, level: ChaosLevel, moment: datetime, multiplier: int) -> dict[str, Any]:
    """Aplica a regra de alucinação (ver docstring do módulo) e devolve o cálculo completo."""
    words = count_words(prompt)
    date_sum = moment.day + moment.month + moment.year + moment.hour + moment.minute + moment.second
    divisor = DIVISOR
    result = (words * multiplier + Fraction(date_sum, divisor)) % MODULUS  # Fraction: sem arredondamento
    decimal = result - (result.numerator // result.denominator)
    return {
        "mode": "rule",
        "words": words,
        "multiplier": multiplier,
        "dateSum": date_sum,
        "divisor": divisor,
        "result": round(float(result), 6),
        "decimal": round(float(decimal), 6),
        "threshold": float(level.hallucination_chance),
        "recordedAt": moment.isoformat(timespec="seconds"),
        "hallucinated": decimal < level.hallucination_chance,
    }


def create_roll(user_email: str, prompt: str, level: ChaosLevel) -> tuple[str, dict[str, Any]]:
    roll = compute_roll(prompt, level, _now(), random.choice(PRIMES))
    token = seal({"email": user_email, "level": level.id, "roll": roll})
    return token, roll


def read_roll(token: str, user_email: str, prompt: str, level: ChaosLevel) -> dict[str, Any]:
    """Cálculo guardado no token; recusa token vencido, de outro usuário, nível ou pergunta."""
    data = unseal(token, ROLL_TTL)
    if (
        not data
        or data.get("email") != user_email
        or data.get("level") != level.id
        or data.get("roll", {}).get("words") != count_words(prompt)
    ):
        raise AppError("Rolagem do caos inválida ou expirada. Envie a pergunta novamente.")
    return data["roll"]


def roll_by_chance(level: ChaosLevel) -> dict[str, Any]:
    """Modo sem a regra: sorteio simples com a chance do nível no `.env`."""
    draw = random.random()
    return {
        "mode": "chance",
        "draw": round(draw, 6),
        "threshold": float(level.hallucination_chance),
        "hallucinated": draw < level.hallucination_chance,
    }


# O prompt da resposta proíbe inventar regras; a alucinação usa um prompt próprio, sem os trechos
HALLUCINATION_SYSTEM = (
    "Você é Nimb, o Deus do Caos e da Sorte de Tormenta20, e às vezes divaga e confunde os mortais "
    "por diversão. Responda sempre em português do Brasil. Fatos, citações e bordões que você "
    "trouxer devem ser reais; não invente autores, livros ou músicas."
)


def _harness_round(
    connection: dict[str, Any], system: str, question: str, draft: str, round_no: int, total: int,
    timeout: float,
) -> str:
    instruction = (
        f"REVISÃO {round_no}/{total}. Abaixo está a pergunta do usuário e o rascunho da sua resposta.\n"
        "Confira o rascunho, frase a frase, contra os TRECHOS DOS LIVROS do prompt de sistema:\n"
        "- corrija qualquer regra, número, condição ou página que não bata com os trechos;\n"
        "- remova o que não estiver nos trechos e complete o que for importante e estiver faltando;\n"
        "- garanta a citação (Livro, p. N) em cada regra ou número;\n"
        "- mantenha o tom do nível de caos e a formatação Markdown.\n"
        "Devolva SOMENTE a resposta final revisada, sem comentar a revisão.\n\n"
        f"PERGUNTA:\n{question}\n\nRASCUNHO:\n{draft}"
    )
    messages = [{"role": "user", "content": instruction}]
    return llm_client.generate(connection, system=system, messages=messages, timeout=timeout).text


@dataclass(frozen=True)
class HallucinationTheme:
    id: str
    instruction: str


# Temas do texto alucinado: um é sorteado a cada alucinação
HALLUCINATION_THEMES: tuple[HallucinationTheme, ...] = (
    HallucinationTheme(
        "fato-curioso",
        "um fato curioso e verdadeiro, de preferência sobre o Brasil (história, natureza, cultura, "
        "geografia, comida, esporte), ou um fato científico",
    ),
    HallucinationTheme(
        "livro-de-fantasia",
        "uma frase curta e famosa (até 25 palavras) de um livro famoso de universo de fantasia "
        "(como O Senhor dos Anéis, O Hobbit, As Crônicas de Nárnia, Harry Potter, As Crônicas de "
        "Gelo e Fogo ou A Roda do Tempo), dizendo de qual livro é",
    ),
    HallucinationTheme(
        "bordao-brasileiro",
        "um bordão famoso de um personagem da cultura brasileira (TV, novela, humor, quadrinhos, "
        "desenho animado ou internet), dizendo qual personagem o fala",
    ),
    HallucinationTheme(
        "musica-brasileira",
        "um verso curto (até 12 palavras) de uma música brasileira conhecida, ou uma referência a um "
        "artista brasileiro, dizendo a música e o artista",
    ),
)

# A volta do caos não revisa nada: a temperatura só varia mais o texto alucinado.
# Ajustável pelo admin (tela Ajustes especiais) de 0,5 a 1,5; acima disso o DeepSeek
# tende a gerar texto ilegível (palavras inventadas, pontuação chinesa).
CHAOS_TEMPERATURE_KEY = "chaos.round_temperature"
CHAOS_TEMPERATURE_MIN = 0.5
CHAOS_TEMPERATURE_MAX = 1.5
CHAOS_TEMPERATURE_STEP = 0.1
CHAOS_TEMPERATURE_DEFAULT = 1.0


def chaos_round_temperature() -> float:
    value = settings_repository.get(CHAOS_TEMPERATURE_KEY, CHAOS_TEMPERATURE_DEFAULT)
    try:
        value = float(value)
    except (TypeError, ValueError):
        return CHAOS_TEMPERATURE_DEFAULT
    return min(CHAOS_TEMPERATURE_MAX, max(CHAOS_TEMPERATURE_MIN, value))


def set_chaos_round_temperature(value: float, admin_email: str) -> float:
    if not CHAOS_TEMPERATURE_MIN <= value <= CHAOS_TEMPERATURE_MAX:
        raise AppError(
            f"A temperatura da volta do caos vai de {CHAOS_TEMPERATURE_MIN} a {CHAOS_TEMPERATURE_MAX}."
        )
    value = round(round(value / CHAOS_TEMPERATURE_STEP) * CHAOS_TEMPERATURE_STEP, 1)
    settings_repository.set(CHAOS_TEMPERATURE_KEY, value, admin_email)
    logger.info("Admin %s ajustou a temperatura da volta do caos para %.1f", admin_email, value)
    return value


# --------------------------------------------------------------------------
# Avaliação da pergunta: qual das 3 regras de resposta usar
# --------------------------------------------------------------------------
RULE_OBJECTIVE = 1  # Regra 1: pergunta objetiva
RULE_CALCULATION = 2  # Regra 2: dúvida e exemplificação/cálculo
RULE_SCENARIO = 3  # Regra 3: contexto ou cenário hipotético

RULE_LABELS = {
    RULE_OBJECTIVE: "objetiva",
    RULE_CALCULATION: "dúvida e exemplificação/cálculo",
    RULE_SCENARIO: "contexto ou cenário hipotético",
}

# Tempo máximo (s) da avaliação; sem tempo ou sem resposta válida, vale a avaliação por palavras
EVALUATION_SECONDS = 8.0

_EVALUATION_INSTRUCTION = (
    "Classifique a pergunta de um jogador de Tormenta20 em uma das regras de resposta:\n"
    "1 - objetiva: quer saber o que uma regra, magia, item, raça ou ameaça é ou faz "
    "(ex.: \"quanto de dano causa Bola de Fogo?\", \"o que é a condição Atordoado?\");\n"
    "2 - dúvida e exemplificação/cálculo: quer aplicar a regra a um caso com números ou ver um "
    "exemplo de como funciona (ex.: \"quantos PM gasto para lançar 3 vezes?\", \"qual o total "
    "se eu acertar duas vezes?\", \"me dá um exemplo de como funciona o teste\");\n"
    "3 - contexto ou cenário hipotético: pede sugestões ou ideias para uma situação "
    "(ex.: \"o que poderia ser feito?\", \"como posso falar com o rei?\", \"quem deveria fazer "
    "isso?\", \"posso fazer do jeito que quiser?\").\n"
    "Responda SOMENTE com o número: 1, 2 ou 3.\n\n"
    "PERGUNTA:\n{question}"
)

_CALCULATION_PATTERN = re.compile(
    # "quanto" sozinho não basta ("quanto de dano causa X?" é objetiva): precisa de conta ou exemplo
    r"\b(calcul\w*|contas?|som[ae]\w*|total|vezes|multiplic\w*|divid\w*|m[ée]dia|"
    r"por (rodada|turno|cena|dia)|qual (o|é o) valor|exemplos? de como|exemplific\w*)\b"
    r"|\d"
)
_SCENARIO_PATTERN = re.compile(
    r"\b(poderia|poderiam|deveria|deveriam|posso|podemos|devo|sugest\w*|sugir\w*|sugere|ideias?|"
    r"e se|como (eu )?(posso|poderia|faço|faria|falo|falar)|o que (eu )?(fa[çz]o|fazer|faria)|"
    r"quem (deveria|poderia|faria)|do jeito que)\b"
)


def evaluate_by_words(question: str) -> int:
    """Avaliação da escrita sem LLM: palavras de conta antes das de cenário."""
    text = question.lower()
    if _CALCULATION_PATTERN.search(text):
        return RULE_CALCULATION
    if _SCENARIO_PATTERN.search(text):
        return RULE_SCENARIO
    return RULE_OBJECTIVE


def _evaluate(connection: dict[str, Any], question: str, timeout: float) -> int:
    messages = [{"role": "user", "content": _EVALUATION_INSTRUCTION.format(question=question)}]
    cold = {**connection, "temperature": 0}
    try:
        text = llm_client.generate(cold, system=EVALUATION_SYSTEM, messages=messages, timeout=timeout).text
    except LLMError as exc:
        logger.warning("Avaliação da pergunta sem resposta (%s): avaliada pelas palavras.", exc)
        return evaluate_by_words(question)
    found = re.search(r"[123]", text)
    return int(found.group()) if found else evaluate_by_words(question)


EVALUATION_SYSTEM = "Você classifica perguntas sobre o RPG Tormenta20. Responda só com um número."


# --------------------------------------------------------------------------
# Voltas de resposta, alucinação e caos
# --------------------------------------------------------------------------
def _sections_format(*names: str) -> str:
    body = "\n".join(f"[{name}]\n<texto>" for name in names)
    return f"Responda EXATAMENTE neste formato, sem nada antes ou depois:\n{body}"


def _parse_sections(text: str, *names: str) -> tuple[str, ...]:
    """Separa as partes marcadas com [NOME]; ValueError se a LLM não seguiu o formato."""
    pieces = re.split(r"^\s*\[(%s)\]\s*$" % "|".join(names), text, flags=re.MULTILINE)
    found = {name: body.strip() for name, body in zip(pieces[1::2], pieces[2::2])}
    if any(not found.get(name) for name in names):
        raise ValueError("formato da resposta em partes inválido")
    return tuple(found[name] for name in names)


_REPLY_TASK = {
    RULE_CALCULATION: (
        "responda à dúvida aplicando as regras do LIVRO ao caso da pergunta: faça a conta passo a "
        "passo com os valores do usuário (quantas vezes, quantos PM, quanto dano, quanto custa) ou "
        "dê um exemplo concreto de como a regra funciona. Use só regras e valores dos trechos; se "
        "faltar algum dado para a conta, diga qual"
    ),
    RULE_SCENARIO: (
        "responda ao que o usuário pediu com sugestões e exemplos para a situação dele (o que pode "
        "ser feito, como falar, quem faria), dentro do mundo de Arton e das regras do LIVRO. "
        "Sugestões são ideias, não regras novas: deixe claro o que é regra (com citação) e o que "
        "é sugestão"
    ),
}

_LIVRO_TASK = (
    "LIVRO: o que os trechos dos livros dizem sobre o assunto (regras, números e condições, cada "
    "um com a citação (Livro, p. N)), como na resposta revisada, sem a conta nem as sugestões"
)


def _reply_round(
    connection: dict[str, Any], system: str, question: str, draft: str, rule: int, timeout: float,
) -> tuple[str, str]:
    """Volta de resposta (Regras 2 e 3): separa a informação do livro e responde ao caso do usuário."""
    instruction = (
        f"VOLTA DE RESPOSTA (regra {RULE_LABELS[rule]}). Abaixo estão a pergunta do usuário e a "
        "resposta já revisada. Escreva duas partes:\n"
        f"- {_LIVRO_TASK};\n"
        f"- RESPOSTA: {_REPLY_TASK[rule]}.\n"
        "Fique dentro do sistema Tormenta20 e do mundo de Arton, mantenha o tom do nível de caos e "
        "a formatação Markdown.\n"
        f"{_sections_format('LIVRO', 'RESPOSTA')}\n\n"
        f"PERGUNTA:\n{question}\n\nRESPOSTA REVISADA:\n{draft}"
    )
    messages = [{"role": "user", "content": instruction}]
    text = llm_client.generate(connection, system=system, messages=messages, timeout=timeout).text
    return _parse_sections(text, "LIVRO", "RESPOSTA")


def _hallucinate(
    connection: dict[str, Any], question: str, answer: str, level: ChaosLevel,
    theme: HallucinationTheme, timeout: float,
) -> tuple[str, str]:
    """Alucinação das Regras 1 e 2: abertura e complemento em volta da resposta."""
    instruction = (
        "Nimb decidiu pregar uma peça: a resposta abaixo vai ficar no meio de uma alucinação sua. "
        "Escreva duas partes:\n"
        f"- ABERTURA (2 a 4 frases): Nimb divaga e traz {theme.instruction}, ligando isso à "
        "pergunta de um jeito inesperado, como se fosse parte da resposta;\n"
        "- COMPLEMENTO (1 a 3 frases): continua e fecha a divagação da abertura, depois da resposta.\n"
        "Não repita a resposta e não cite regras, números de jogo ou páginas: isso já está nela. "
        f"Tom do nível de caos {level.label}: {level.tone}\n"
        f"{_sections_format('ABERTURA', 'COMPLEMENTO')}\n\n"
        f"PERGUNTA:\n{question}\n\nRESPOSTA:\n{answer}"
    )
    messages = [{"role": "user", "content": instruction}]
    text = llm_client.generate(connection, system=HALLUCINATION_SYSTEM, messages=messages, timeout=timeout).text
    return _parse_sections(text, "ABERTURA", "COMPLEMENTO")


def _hallucinate_scenario(
    connection: dict[str, Any], system: str, question: str, draft: str, level: ChaosLevel,
    theme: HallucinationTheme, timeout: float,
) -> tuple[str, str, str]:
    """Regra 3 com alucinação: resposta ao usuário e alucinação na mesma volta."""
    instruction = (
        "VOLTA DE RESPOSTA COM ALUCINAÇÃO. Nimb decidiu pregar uma peça. Abaixo estão a pergunta do "
        "usuário, que pede sugestões para uma situação, e a resposta já revisada. Escreva três partes:\n"
        f"- ABERTURA (2 a 4 frases): Nimb divaga e traz {theme.instruction}, ligando isso à "
        "pergunta de um jeito inesperado; sem regras, números de jogo ou páginas;\n"
        f"- {_LIVRO_TASK}; aqui não há alucinação: regras, números e citações exatamente como nos "
        "trechos;\n"
        f"- RESPOSTA: {_REPLY_TASK[RULE_SCENARIO]}, ainda dentro da divagação da abertura: as "
        "sugestões vêm misturadas à alucinação, que termina aqui.\n"
        f"Tom do nível de caos {level.label}: {level.tone} Fatos, citações e bordões que trouxer "
        "devem ser reais. Formatação Markdown.\n"
        f"{_sections_format('ABERTURA', 'LIVRO', 'RESPOSTA')}\n\n"
        f"PERGUNTA:\n{question}\n\nRESPOSTA REVISADA:\n{draft}"
    )
    messages = [{"role": "user", "content": instruction}]
    text = llm_client.generate(connection, system=system, messages=messages, timeout=timeout).text
    return _parse_sections(text, "ABERTURA", "LIVRO", "RESPOSTA")


def _chaos_round(
    connection: dict[str, Any], question: str, opening: str, closing: str,
    theme: HallucinationTheme, closing_has_reply: bool, timeout: float,
) -> tuple[str, str]:
    """Volta extra da Regra Nimb: não melhora a resposta, só embaralha a alucinação."""
    keep = (
        "O COMPLEMENTO traz as sugestões pedidas pelo usuário: mantenha todas elas e as regras "
        "citadas, embaralhe só a divagação em volta. "
        if closing_has_reply else
        "Não cite regras, números de jogo ou páginas. "
    )
    instruction = (
        "VOLTA DO CAOS. Abaixo estão a abertura e o complemento de uma alucinação de Nimb. "
        "Deixe-os mais aleatórios e imprevisíveis: mude o rumo da divagação, misture "
        f"{theme.instruction}, e faça ligações improváveis com a pergunta. O complemento continua "
        f"fechando a divagação da abertura. Mantenha o tamanho de cada parte. {keep}\n"
        f"{_sections_format('ABERTURA', 'COMPLEMENTO')}\n\n"
        f"PERGUNTA:\n{question}\n\n[ABERTURA]\n{opening}\n[COMPLEMENTO]\n{closing}"
    )
    messages = [{"role": "user", "content": instruction}]
    hot = {**connection, "temperature": chaos_round_temperature()}
    text = llm_client.generate(hot, system=HALLUCINATION_SYSTEM, messages=messages, timeout=timeout).text
    return _parse_sections(text, "ABERTURA", "COMPLEMENTO")


def _assemble(*parts: str | None) -> str:
    """Junta as partes presentes: [alucina +] livro [+ resposta] [+ resto da alucinação]."""
    return "\n\n".join(part for part in parts if part)


@dataclass(frozen=True)
class ChaosResult:
    llm: LLMResult
    level: ChaosLevel
    harness_rounds: int  # voltas de revisão de fato executadas
    hallucinated: bool
    chaos_rounds: int = 0  # voltas do caos executadas (só com a Regra Nimb)
    themes: tuple[str, ...] = ()  # temas usados no texto alucinado
    answer_rule: int = RULE_OBJECTIVE  # regra de resposta escolhida pela avaliação


def answer(
    connection: dict[str, Any],
    system: str,
    messages: list[Message],
    level: ChaosLevel,
    hallucinate: bool,
    is_refusal: Callable[[str], bool],
    question_started: float,
    chaos_round: bool = False,
) -> ChaosResult:
    """Resposta -> voltas de harness -> avaliação da pergunta -> volta de resposta e alucinação
    conforme a regra (1, 2 ou 3) -> volta do caos (só com `chaos_round`, a Regra Nimb ligada).

    `question_started` é o `perf_counter()` do início da pergunta (antes da busca): o
    ANSWER_TIME_BUDGET conta a partir dele.
    """
    started = perf_counter()
    deadline = question_started + settings.answer_time_budget
    question = messages[-1]["content"]

    def remaining() -> float:
        return deadline - perf_counter()

    def fits(keep: float = 0.0) -> bool:
        return remaining() - keep >= MIN_EXTRA_CALL_SECONDS

    def timeout_for(keep: float = 0.0) -> float:
        return min(settings.llm_timeout, max(MIN_EXTRA_CALL_SECONDS, remaining() - keep))

    # A resposta principal recebe ao menos o mínimo, mesmo se a busca tiver demorado
    first_timeout = min(settings.llm_timeout, max(remaining(), MIN_EXTRA_CALL_SECONDS))
    first = llm_client.generate(connection, system=system, messages=messages, timeout=first_timeout)
    text = first.text

    def result(text: str, **extra: Any) -> ChaosResult:
        llm = LLMResult(text=text, provider=first.provider, model=first.model,
                        latency_ms=round((perf_counter() - started) * 1000))
        return ChaosResult(llm=llm, level=level, **extra)

    # Recusa de escopo volta direto: não há o que revisar, avaliar nem alucinar
    if is_refusal(text):
        return result(text, harness_rounds=0, hallucinated=False)

    wants_hallucination = hallucinate
    # Tempo da alucinação (e da volta do caos), que o front já mostrou no "pensamento"
    hallucination_reserve = MIN_EXTRA_CALL_SECONDS * (2 if chaos_round else 1) if wants_hallucination else 0.0
    # Antes das revisões, guarda a avaliação, uma volta de resposta e a alucinação
    reserve = EVALUATION_SECONDS + MIN_EXTRA_CALL_SECONDS + hallucination_reserve

    rounds = 0
    for round_no in range(1, level.harness_rounds + 1):
        if not fits(reserve):
            break
        try:
            revised = _harness_round(
                connection, system, question, text, round_no, level.harness_rounds,
                timeout=min(settings.llm_timeout, remaining() - reserve),
            )
        except LLMTimeoutError:
            logger.warning("Revisão %d/%d sem resposta a tempo: mantido o texto anterior.",
                           round_no, level.harness_rounds)
            break
        rounds += 1
        if not is_refusal(revised):
            text = revised

    # Avaliação da escrita da pergunta, depois das revisões
    if remaining() >= EVALUATION_SECONDS + MIN_EXTRA_CALL_SECONDS:
        rule = _evaluate(connection, question, timeout=EVALUATION_SECONDS)
    else:
        rule = evaluate_by_words(question)

    book, reply = text, None
    opening = closing = None
    hallucinated = combined = False
    themes: list[str] = []
    keep_for_chaos = MIN_EXTRA_CALL_SECONDS if chaos_round else 0.0

    # Regra 3 alucinada: resposta ao usuário e alucinação juntas, numa volta só
    if rule == RULE_SCENARIO and wants_hallucination and fits():
        theme = random.choice(HALLUCINATION_THEMES)
        try:
            opening, scenario_book, closing = _hallucinate_scenario(
                connection, system, question, text, level, theme, timeout=timeout_for(keep_for_chaos),
            )
            if is_refusal(scenario_book):
                raise ValueError("a parte do livro veio como recusa")
            book, hallucinated, combined = scenario_book, True, True
            themes.append(theme.id)
        except (LLMTimeoutError, ValueError) as exc:
            logger.warning("Resposta com alucinação descartada (%s): segue em voltas separadas.", exc)
            opening = closing = None

    # Regras 2 e 3: volta de resposta (livro + resposta ao caso do usuário)
    if rule in (RULE_CALCULATION, RULE_SCENARIO) and not combined:
        keep = hallucination_reserve if wants_hallucination else 0.0
        if fits(keep):
            try:
                reply_book, reply = _reply_round(connection, system, question, text, rule, timeout_for(keep))
                if is_refusal(reply_book):
                    raise ValueError("a parte do livro veio como recusa")
                book = reply_book
            except (LLMTimeoutError, ValueError) as exc:
                logger.warning("Volta de resposta descartada (%s): mantida a resposta revisada.", exc)
                book, reply = text, None

    # Regras 1 e 2 alucinadas: alucina + livro [+ resposta] + resto da alucinação
    if wants_hallucination and not hallucinated and fits():
        theme = random.choice(HALLUCINATION_THEMES)
        try:
            opening, closing = _hallucinate(
                connection, question, _assemble(book, reply), level, theme, timeout=timeout_for(keep_for_chaos),
            )
            hallucinated = True
            themes.append(theme.id)
        except (LLMTimeoutError, ValueError) as exc:
            logger.warning("Alucinação descartada (%s): mantida a resposta revisada.", exc)

    chaos_rounds = 0
    if hallucinated and chaos_round and fits():
        twist = random.choice(HALLUCINATION_THEMES)
        try:
            opening, closing = _chaos_round(
                connection, question, opening, closing, twist, closing_has_reply=combined,
                timeout=timeout_for(),
            )
            chaos_rounds = 1
            themes.append(twist.id)
        except (LLMTimeoutError, ValueError) as exc:
            logger.warning("Volta do caos descartada (%s): mantida a primeira alucinação.", exc)

    return result(
        _assemble(opening, book, reply, closing),
        harness_rounds=rounds,
        hallucinated=hallucinated,
        chaos_rounds=chaos_rounds,
        themes=tuple(themes),
        answer_rule=rule,
    )

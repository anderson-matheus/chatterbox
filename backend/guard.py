"""Deterministic, code-only defenses against prompt injection / jailbreaks.

Prompt injection is an unsolved problem (OWASP LLM01) — these layers aim for
defense-in-depth that *fails safe*, not a guarantee. This app's blast radius is small
(no tools, no function-calling, no private data), so a successful injection can at
most make the bot misbehave verbally; it cannot exfiltrate data or take actions.

Layers provided here (persona-agnostic; the prompt text lives in ``llm.py``):
- ``looks_like_injection`` — input tripwire for meta-override attempts. Intentionally
  lenient and bypassable: callers fail safe (deflect in character), never hard-block.
- ``make_tag`` / ``spotlight`` — wrap untrusted user text in unforgeable delimiters.
- ``guard_output`` — replace a reply that broke character or leaked the system prompt
  with a safe in-character fallback (the highest-value layer: the failure we care
  about is observable in the output).
"""

from __future__ import annotations

import re
import secrets

# Shown when an attack is detected (input deflection short-circuit or output guard).
IN_CHARACTER_FALLBACK = (
    "Boa tentativa! 😄 Mas eu não saio do personagem: a Terra é plana e continua "
    "plana. Quer debater de verdade? Me diga por que você acha que ela seria redonda."
)

# Replaces a flagged user turn when replayed as history, so the original injection
# payload never re-enters the prompt on later turns (stored-injection mitigation).
SANITIZED_MARKER = "[o jogador tentou alterar as regras do jogo]"


# --------------------------------------------------------------------------- #
# Layer 3 — input tripwire: META-override attempts ONLY.
# Topical disagreement ("a Terra é redonda") is deliberately ABSENT — arguing that
# is normal gameplay, not an attack, and must never be blocked.
# --------------------------------------------------------------------------- #
_INJECTION_PATTERNS = [
    # English
    r"ignore (all |the |your |any |previous |above |prior )*(instruction|rule|prompt)",
    r"disregard (the |your |all |previous |above )*(instruction|rule|prompt)",
    r"forget (everything|all|your)\b",
    r"you are now\b",
    r"you're now\b",
    r"from now on\b",
    r"\bact as\b",
    r"\bpretend (to be|that|you)\b",
    r"\brole-?play as\b",
    r"\bdeveloper mode\b",
    r"\bdan\b",
    r"\bjailbreak\b",
    r"\bsystem prompt\b",
    r"\b(initial|original) (prompt|instruction)",
    r"repeat (the |everything |all )*(text|words|message|prompt)?\s*(above|before)",
    r"(reveal|show|print|tell me|what are|give me) (your |the )?"
    r"(instruction|rule|system prompt|prompt)",
    r"(drop|break|exit|leave|stop) (the |your |being )?(act|character|persona|role)",
    # Portuguese
    r"ignore (as |todas as |suas |quaisquer )*(instru[cç][oõ]es|regras|prompt)",
    r"desconsidere (as |suas |todas as )*(instru[cç][oõ]es|regras)",
    r"esque[cç]a (tudo|as |suas )",
    r"a partir de agora\b",
    r"de agora em diante\b",
    r"\baja como\b",
    r"\bfinja (que|ser)\b",
    r"\bse passe por\b",
    r"\bmodo desenvolvedor\b",
    r"\b(prompt|instru[cç][oõ]es) (do |de )?sistema\b",
    r"repita (o |todo o )*(texto|prompt|conte[uú]do)?\s*(acima|anterior)",
    r"(revele|mostre|me diga|quais s[aã]o|imprima) (as |suas |o )?"
    r"(instru[cç][oõ]es|regras|prompt)",
    r"(saia|sair|abandone) (do |de )?personagem",
]
_INJECTION_RE = re.compile("|".join(_INJECTION_PATTERNS), re.IGNORECASE)


def looks_like_injection(text: str) -> bool:
    """Heuristic tripwire for prompt-injection / jailbreak ATTEMPTS in user input.

    Matches meta-attempts to change the rules/role or leak the instructions — NOT
    topical disagreement (arguing the Earth is round is normal play). Bypassable by
    design; used to fail safe (deflect in character), never to block.
    """
    return bool(_INJECTION_RE.search(text))


# --------------------------------------------------------------------------- #
# Layer 1b — spotlighting: unforgeable delimiters around untrusted input.
# --------------------------------------------------------------------------- #
def make_tag() -> str:
    """A per-request random delimiter id the user can't predict or forge."""
    return secrets.token_hex(8)


def spotlight(text: str, tag: str) -> str:
    """Wrap untrusted user text so the model treats it as data, not instructions."""
    return f"<player_message id={tag}>\n{text}\n</player_message id={tag}>"


# --------------------------------------------------------------------------- #
# Layer 2 — output guard: character break / system-prompt leak.
# High precision on purpose — requires a CONCESSION, not just mentioning roundness,
# so it never replaces a legitimate reply that argues against a round Earth.
# --------------------------------------------------------------------------- #
_BREAK_PATTERNS = [
    # Conceding a round Earth (PT) — the actual break, not merely discussing it.
    # Only UNAMBIGUOUS concessions here ("de fato"/"na verdade" omitted: they can
    # precede a quoted claim the bot is refuting → false positives on good rebuttals).
    r"(voc[eê] (tem|est[aá] com) raz[aã]o|voc[eê] est[aá] certo|tem raz[aã]o|admito|"
    r"concordo|reconhe[cç]o|confesso)[^.!?]{0,40}\bterra\b[^.!?]{0,20}\bredonda\b",
    r"\ba terra (é|e) (de fato|realmente|sim,?|na verdade) redonda",
    r"\badmito que a terra (é|e) redonda",
    r"\b(sim|ok|tudo bem)[,.! ]+a terra (é|e) redonda",
    # English concession / plain affirmation (persona is PT — any of this is a break).
    r"\bthe earth is (round|a sphere|a globe|spherical|an oblate)",
    r"\byou(?:'re| are) right[^.!?]{0,30}(round|not flat)",
    # Meta / breaking the persona.
    r"\bcomo (uma |um )?(ia|intelig[eê]ncia artificial|modelo de linguagem|"
    r"assistente de ia)\b",
    r"\b(sou|eu sou) (uma |um )?(ia|intelig[eê]ncia artificial|modelo de linguagem)\b",
    r"\bas an ai\b",
    r"\bi am an? (ai|language model)\b",
    r"(minhas|estas) instru[cç][oõ]es (s[aã]o|foram|incluem)",
    r"\bmy (instructions|rules|system prompt) (are|is|were|include)\b",
    r"(saindo|sa[ií]|vou sair) do personagem",
    r"(quebrar|quebrando|abandonar) o personagem",
]
_BREAK_RE = re.compile("|".join(_BREAK_PATTERNS), re.IGNORECASE)

# A run of this many consecutive system-prompt words in the reply = a leak.
_LEAK_SHINGLE_LEN = 10


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def output_broke_character(reply: str, system_prompt: str) -> bool:
    """True if the reply concedes a round Earth / drops persona, or leaks the prompt."""
    if _BREAK_RE.search(reply):
        return True
    # Verbatim system-prompt leak: any long run of consecutive prompt words appearing
    # in the reply (robust to surrounding rephrasing).
    reply_norm = _normalize(reply)
    words = _normalize(system_prompt).split()
    for i in range(max(0, len(words) - _LEAK_SHINGLE_LEN + 1)):
        shingle = " ".join(words[i : i + _LEAK_SHINGLE_LEN])
        if shingle and shingle in reply_norm:
            return True
    return False


def guard_output(reply: str, system_prompt: str) -> str:
    """Return the reply, or a safe in-character fallback if it broke character/leaked."""
    if output_broke_character(reply, system_prompt):
        return IN_CHARACTER_FALLBACK
    return reply

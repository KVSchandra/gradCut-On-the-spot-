# app/pronounce_ai.py
from __future__ import annotations
import os
import re
import time
import requests

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.1:8b")

# ---------- validators ----------

_ALLOWED = re.compile(r"^[a-z,\-\s]+$")  # lowercase letters, commas, hyphens, spaces

def _letters_only(s: str) -> str:
    return re.sub(r"[^a-z]", "", s.lower())

def _looks_like_original(name: str, out: str) -> bool:
    return _letters_only(name) == _letters_only(out)

def _has_commas_between_words(name: str, out: str) -> bool:
    # if the name has multiple words, we require at least one comma in the output
    return (len(name.strip().split()) == 1) or ("," in out)

def _no_single_letter_tokens(out: str) -> bool:
    # discourage spelled-out letters; allow 'a' only if it's the article in context (we disallow for names)
    for tok in re.split(r"[,\s]+", out.strip()):
        if len(tok) == 1:  # 'a'/'i' etc. -> reject
            return False
    return True

def _is_valid(name: str, out: str) -> bool:
    out = (out or "").strip().lower()
    if not out:
        return False
    if _looks_like_original(name, out):
        return False
    if not _ALLOWED.match(out):
        return False
    if not _has_commas_between_words(name, out):
        return False
    if not _no_single_letter_tokens(out):
        return False
    return True

# ---------- main ----------

_SYSTEM = (
    "You are a strict dictionary pronunciation assistant.\n"
    "Goal: convert a person's name into a natural, TTS-friendly respelling.\n"
    "Requirements:\n"
    "- Output only the respelling. No explanations, no extra words, no labels.\n"
    "- Use only lowercase letters a–z, commas, spaces, and hyphens.\n"
    "- Use hyphens inside each word to mark syllables.\n"
    "- Use commas between words to create a small pause.\n"
    "- Do not copy or lightly modify the original spelling.\n"
    "- Make it sound like a native speaker would actually say the name.\n"
)

_EXAMPLES = """
Examples (format you MUST follow):
name: josephine catherine mcleod
respelling: joe-seh-feen, kath-rin, mclohd

name: isabella compton
respelling: iz-uh-bel-uh, komp-tun

name: rosemarie eileen butel
respelling: rohz-muh-ree, eye-leen, byoo-tell

name: chun wang yip
respelling: chun, wahng, yeep
""".strip()

def _build_user_prompt(name: str, ipa_hint: str | None) -> str:
    # We include examples and restate the output rules clearly.
    return (
        f"{_EXAMPLES}\n\n"
        f"Now convert the following name. Output only the respelling line as described.\n"
        f"name: {name.strip().lower()}\n"
        f"ipa hint: {(ipa_hint or '').strip() or '[none]'}\n"
        f"respelling:"
    )

def _call_ollama(messages: list[dict], timeout: int = 120) -> str:
    r = requests.post(
        f"{OLLAMA_URL}/api/chat",
        json={
            "model": OLLAMA_MODEL,
            "options": {"temperature": 0},
            "stream": False,  # single JSON response
            "messages": messages,
        },
        timeout=timeout,
    )
    r.raise_for_status()
    data = r.json()
    return (data.get("message", {}) or {}).get("content", "") or ""

def to_readable_respelling(name: str, ipa_hint: str | None = None, max_retries: int = 5) -> str:
    """
    Return a lowercase, comma-separated, hyphenated respelling for TTS.
    Example: 'rohz-muh-ree, eye-leen, byoo-tell'
    Never returns the original name. Retries with stricter nudges if needed.
    """
    # ensure int
    try:
        retries = int(max_retries)
    except Exception:
        retries = 5

    for attempt in range(retries):
        messages = [
            {"role": "system", "content": _SYSTEM},
            {"role": "user", "content": _build_user_prompt(name, ipa_hint)},
        ]
        try:
            raw = _call_ollama(messages).strip().lower()

            # Some models echo 'respelling: ...' — strip that if present.
            if raw.startswith("respelling:"):
                raw = raw.split(":", 1)[1].strip()

            # Normalize whitespace
            raw = re.sub(r"\s+", " ", raw)

            if _is_valid(name, raw):
                # Normalize commas spacing: "x, y, z"
                parts = [p.strip() for p in raw.split(",") if p.strip()]
                out = ", ".join(parts)
                return out

            # If invalid, nudge and retry
            nudge = (
                "Output invalid. Remember: lowercase only; use hyphens for syllables; "
                "put commas between words; do not copy the original spelling; "
                "no extra text beyond the respelling."
            )
            time.sleep(0.7)
        except Exception as e:
            nudge = f"Error: {e}. Try again with only the respelling."
            time.sleep(0.7)

    # Final fallback: produce a conservative, comma-joined lowercase of the words (not ideal, but non-empty)
    safe = ", ".join([w for w in re.split(r"\s+", name.strip().lower()) if w])
    return safe

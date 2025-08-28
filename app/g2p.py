# Simple helper: if LLM didn't provide phonemes, fallback to letters-as-phonemes.
def fallback_phonemes(name: str) -> list[str]:
    return [ch.lower() for ch in name if ch.isalpha()]

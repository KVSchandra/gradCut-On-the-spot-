# app/ipa_eng.py
from __future__ import annotations
import re
from typing import Optional, List

# ----------------------------
# Helpers: ARPAbet -> IPA map
# ----------------------------
_ARPA_TO_IPA = {
    "AA": "ɑ",   "AE": "æ",   "AH": "ʌ",   "AO": "ɔ",   "AW": "aʊ",
    "AY": "aɪ",  "B": "b",    "CH": "tʃ",  "D": "d",    "DH": "ð",
    "EH": "ɛ",   "ER": "ɝ",   "EY": "eɪ",  "F": "f",    "G": "ɡ",
    "HH": "h",   "IH": "ɪ",   "IY": "i",   "JH": "dʒ",  "K": "k",
    "L": "l",    "M": "m",    "N": "n",    "NG": "ŋ",   "OW": "oʊ",
    "OY": "ɔɪ",  "P": "p",    "R": "ɹ",    "S": "s",    "SH": "ʃ",
    "T": "t",    "TH": "θ",   "UH": "ʊ",   "UW": "u",   "V": "v",
    "W": "w",    "Y": "j",    "Z": "z",    "ZH": "ʒ",
}
_STRESS = {"0": "", "1": "ˈ", "2": "ˌ"}

_VOWELS = {"AA","AE","AH","AO","AW","AY","EH","ER","EY","IH","IY","OW","OY","UH","UW"}

def _arpa_word_to_ipa(tokens: List[str]) -> str:
    # tokens like ['JH', 'OW1', 'S', 'AH0', 'F', 'IY2', 'N']
    out = []
    pending_stress = ""
    for tok in tokens:
        m = re.fullmatch(r"([A-Z]+)([012])?", tok)
        if not m:
            continue
        ph, stress = m.group(1), m.group(2)
        if stress and ph in _VOWELS:
            pending_stress = _STRESS.get(stress, "")
        ipa = _ARPA_TO_IPA.get(ph, "")
        if ipa:
            if pending_stress and ph in _VOWELS:
                out.append(pending_stress + ipa)
                pending_stress = ""
            else:
                out.append(ipa)
    return "".join(out)

def _arpa_to_ipa(arpa: str) -> str:
    # "JH OW1 S AH0 F IY2 N" -> "ˈdʒoʊsəfiˌn"
    words = [" ".join([t for t in w.split() if t]) for w in arpa.split(" | ")]
    ipa_words = []
    for w in words:
        toks = w.split()
        ipa_words.append(_arpa_word_to_ipa(toks))
    return " ".join(ipa_words).strip()

# ----------------------------
# Normalizers / Validators
# ----------------------------
_IPA_SIGNS = r"[ˈˌːɪʊɛæɑɒʌəʃʒŋθðɹʔɲʎdʒtʃɔɝɚ]"
def looks_like_ipa(s: str) -> bool:
    return bool(re.search(_IPA_SIGNS, (s or "")))

def clean_ipa_spaces(s: str) -> str:
    s = (s or "").strip()
    s = re.sub(r"\s{2,}", " ", s)
    return s

def normalize_hint_ipa(hint: str) -> str:
    """Light clean of user-provided IPA: fix r->ɹ, remove stray letters, tidy stress."""
    if not hint: return ""
    s = hint.strip()
    s = s.replace("r", "ɹ")  # American r
    s = s.replace("ːː", "ː").replace("ˌˌ", "ˌ").replace("ˈˈ", "ˈ")
    # collapse spaces and remove brackets
    s = s.replace("["," ").replace("]"," ").replace("/"," ")
    s = clean_ipa_spaces(s)
    return s

# ----------------------------
# Main: English IPA generator
# ----------------------------
def to_ipa_en(name: str, hint_ipa: Optional[str] = None) -> str:
    """
    Deterministic English IPA from multiple FREE sources:
      1) eng_to_ipa (dictionary-based)     → best when available
      2) g2p_en (ARPAbet) + map to IPA     → solid fallback
      3) phonemizer (espeak-ng, en-us)     → last fallback
    If hint_ipa is provided and looks valid, it is cleaned and preferred.
    """
    # 0) Use hint if it looks like IPA
    hint = normalize_hint_ipa(hint_ipa or "")
    if looks_like_ipa(hint):
        return hint

    # 1) eng_to_ipa
    try:
        import eng_to_ipa as e2i  # pip install eng-to-ipa
        ipa = e2i.convert(name)
        ipa = clean_ipa_spaces(ipa)
        if looks_like_ipa(ipa):
            return ipa
    except Exception:
        pass

    # 2) g2p_en → ARPAbet → IPA
    try:
        from g2p_en import G2p  # pip install g2p-en
        g2p = G2p()
        # returns tokens per char/word, with '|' between words
        arpa_tokens = g2p(name)
        # Join tokens to words with separator ' | '
        buf = []
        word = []
        for tok in arpa_tokens:
            if tok == " ":
                if word:
                    buf.append(" ".join(word))
                    word = []
                buf.append("|")
            else:
                word.append(tok)
        if word:
            buf.append(" ".join(word))
        arpa = " ".join(buf).replace(" | ", " | ").strip(" |")
        ipa = _arpa_to_ipa(arpa)
        ipa = clean_ipa_spaces(ipa)
        if looks_like_ipa(ipa):
            return ipa
    except Exception:
        pass

    # 3) phonemizer + espeak (en-us)
    try:
        from phonemizer import phonemize
        ipa = phonemize(name, language="en-us", backend="espeak", with_stress=True, strip=True)
        ipa = clean_ipa_spaces(ipa)
        if looks_like_ipa(ipa):
            return ipa
    except Exception:
        pass

    # 4) never return empty
    return name.lower()

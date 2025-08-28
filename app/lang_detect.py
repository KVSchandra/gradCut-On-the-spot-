# app/lang_detect.py
from __future__ import annotations
from langdetect import detect_langs, DetectorFactory

DetectorFactory.seed = 0  # deterministic like temp=0

_ALLOWED = {
    "en","fr","de","es","it","pt","nl","sv","da","no","fi","pl","cs","sk","sl","hr",
    "ro","hu","tr","ru","uk","el","ar","fa","ur","hi","bn","ta","te","mr","gu","pa",
    "ko","ja","zh","id","vi"
}

def detect_lang(text: str, fallback: str = "en") -> str:
    t = (text or "").strip()
    if not t:
        return fallback
    try:
        cand = detect_langs(t)
        if not cand:
            return fallback
        code = cand[0].lang.lower()
        return code if code in _ALLOWED else fallback
    except Exception:
        return fallback

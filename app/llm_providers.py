# app/llm_providers.py
from __future__ import annotations
from typing import Dict
import os, requests

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "phi3:mini")  # small, free model

def analyze_name(name: str) -> Dict[str, str]:
    """
    Use Ollama LLM to produce English respelling of a name.
    Example: Josephine -> JOE-seh-feen
    """
    prompt = f"""
You are a pronunciation assistant.
Task:
1. Take the input name.
2. Detect how it is pronounced in its native language.
3. Convert that into a clear English respelling (syllable-by-syllable, like in a dictionary).
4. Return ONLY the respelling, prefixed with 'RESP:'.

Name: {name}
    """

    respelling = ""
    try:
        r = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "options": {"temperature": 0}
            },
            stream=False,
            timeout=60,
        )
        txt = r.json().get("response", "").strip()
        for line in txt.splitlines():
            if line.strip().lower().startswith("resp:"):
                respelling = line.split(":",1)[1].strip()
                break
    except Exception as e:
        respelling = name  # fallback: just return name

    return {"lang": "und", "ipa": respelling}

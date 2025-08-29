# app/tts.py
from __future__ import annotations
from pathlib import Path
from typing import Optional
from app.config import cfg
from app.utils import ensure_dir, sanitize_filename
from pydub import AudioSegment
import asyncio
import os
import re
import edge_tts

# ── Voice & pacing ─────────────────────────────────────────────────────────────
VOICE = os.environ.get("TTS_VOICE", "en-US-JennyNeural")  # stick to Jenny
EDGE_RATE = os.environ.get("TTS_RATE", "-6%")             # a tad slower = clearer

# (optional) honor ffmpeg env vars so pydub always works
if os.environ.get("FFMPEG_BINARY"):
    AudioSegment.converter = os.environ["FFMPEG_BINARY"]
if os.environ.get("FFPROBE_BINARY"):
    AudioSegment.ffprobe = os.environ["FFPROBE_BINARY"]

# ── Sanitizer: keep ONLY the pronunciation line/characters Jenny should see ───
LABELS = re.compile(r"(?i)\b(actual\s*name|name|ipa)\s*:\s*")
URLS   = re.compile(r"http[s]?://\S+|www\.\S+", re.I)
TAGS   = re.compile(r"[<>].*?[<>]")  # kill any accidental tags/brackets
ALLOWED = re.compile(r"[^a-zA-Z,\-\s]")  # keep letters, commas, hyphens, spaces
SPACES = re.compile(r"\s+")

def _extract_pron_source(raw: str) -> str:
    """Prefer the text after 'IPA:' if present; else use the whole string."""
    if not raw:
        return ""
    m = re.search(r"(?is)\bIPA\s*:\s*(.+)", raw)
    return (m.group(1) if m else raw)

def _collapse_spelled_letters(line: str) -> str:
    """
    If someone passed 't s' or 't s h', collapse runs of single-letter tokens -> 'ts'/'tsh'.
    Repeat until stable; preserves ordinary words.
    """
    # tokenization by spaces only (commas/hyphens stay attached to words)
    tokens = line.split()
    out = []
    i = 0
    while i < len(tokens):
        # start collapsing if we see a single-letter token
        if len(tokens[i]) == 1 and tokens[i].isalpha():
            j = i
            buf = []
            while j < len(tokens) and len(tokens[j]) == 1 and tokens[j].isalpha():
                buf.append(tokens[j])
                j += 1
            # join the run of single letters with no spaces
            out.append("".join(buf))
            i = j
        else:
            out.append(tokens[i])
            i += 1
    return " ".join(out)

def _prepare_text_for_jenny(raw: str) -> str:
    """
    Aggressively clean so Jenny never sees junk or isolated letters.
    - picks the IPA line
    - strips labels/URLs/tags
    - keeps only letters/comma/hyphen/space
    - normalizes spaces
    - collapses sequences like 't s' -> 'ts' and 't s h' -> 'tsh'
    """
    text = _extract_pron_source(raw)
    text = LABELS.sub("", text)
    text = URLS.sub("", text)
    text = TAGS.sub("", text)
    text = ALLOWED.sub(" ", text)
    text = SPACES.sub(" ", text).strip()

    # normalize commas spacing for natural flow
    text = re.sub(r"\s*,\s*", ", ", text)

    # collapse spelled-out letters (prevents “tee ess” etc.)
    text = _collapse_spelled_letters(text)

    return text

# ── TTS core (unchanged) ───────────────────────────────────────────────────────
async def _speak_text(text: str, voice: str, rate: str, mp3_path: Path) -> None:
    """Speak a single clean line with Jenny (no SSML; plain text)."""
    communicate = edge_tts.Communicate(text, voice=voice, rate=rate)
    await communicate.save(str(mp3_path))

def synthesize(
    name: str,
    lang: str,
    out_dir: str,
    ipa: Optional[str] = None,
    speak_text: Optional[str] = None,  # your pipeline passes this
    serial: int = 0
) -> str:
    """
    Generate audio that speaks ONLY the pronunciation/respelling line.
    - NEVER speak labels like 'Actual Name:' or 'IPA:' or URLs.
    - If 'speak_text' provided, we use it; else fall back to 'ipa', else 'name'.
    - Output: WAV mono @ cfg.sample_rate, filename = '<Actual Name>.wav'
    """
    out_dir = ensure_dir(out_dir)

    # Build paths
    fname = sanitize_filename(name)
    wav_path = Path(out_dir) / f"{fname}.wav"
    tmp_mp3 = Path(out_dir) / f".__{fname}.tmp.mp3"
    sent_txt = Path(out_dir) / f".__{fname}.sent.txt"  # debug: exactly what we spoke

    # Choose exactly what to speak (one clean line)
    text = (speak_text or ipa or name or "").strip()

    # Pick first non-empty line only (defensive)
    if "\n" in text:
        for line in text.splitlines():
            line = line.strip()
            if line:
                text = line
                break
        text = text.strip()

    # *** CRITICAL: sanitize to avoid any single-letter spelling or junk ***
    text = _prepare_text_for_jenny(text)

    # Write a sidecar so you can verify the exact line Jenny said
    try:
        sent_txt.write_text(text, encoding="utf-8")
    except Exception:
        pass

    # If target wav already exists and is locked, write to an alternate name
    if wav_path.exists():
        try:
            os.remove(wav_path)
        except PermissionError:
            wav_path = wav_path.with_name(f"{fname}_{serial}.wav")

    # 1) TTS -> MP3 (plain text)
    asyncio.run(_speak_text(text, VOICE, EDGE_RATE, tmp_mp3))

    # 2) MP3 -> WAV (mono, project rate)
    audio = AudioSegment.from_file(tmp_mp3).set_frame_rate(cfg.sample_rate).set_channels(1)
    audio.export(wav_path, format="wav")

    # 3) Cleanup temp
    try:
        os.remove(tmp_mp3)
    except FileNotFoundError:
        pass

    return str(wav_path)

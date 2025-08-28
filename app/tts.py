# app/tts.py
from __future__ import annotations
from pathlib import Path
from typing import Optional
from app.config import cfg
from app.utils import ensure_dir, sanitize_filename
from pydub import AudioSegment
import asyncio
import os
import edge_tts

# ── Voice & pacing ─────────────────────────────────────────────────────────────

# Force Jenny by default (you can override with $env:TTS_VOICE if you ever need)
VOICE = os.environ.get("TTS_VOICE", "en-US-JennyNeural")

# Slower = clearer. You can override with $env:TTS_RATE (e.g. "-30%".."-40%")
EDGE_RATE = os.environ.get("TTS_RATE", "-1%")

# ── TTS core ───────────────────────────────────────────────────────────────────

async def _speak_text(text: str, voice: str, rate: str, mp3_path: Path) -> None:
    """Speak plain text (already a respelling/IPA-like line) with Jenny."""
    communicate = edge_tts.Communicate(text, voice=voice, rate=rate)
    await communicate.save(str(mp3_path))

def synthesize(
    name: str,
    lang: str,
    out_dir: str,
    ipa: Optional[str] = None,
    speak_text: Optional[str] = None,  # <-- your pipeline passes this
    serial: int = 0
) -> str:
    """
    Generate audio that speaks ONLY the IPA/respelling line.
    - We NEVER speak labels like 'Actual Name:' or 'IPA:'.
    - If 'speak_text' is provided, we use it. Else fall back to 'ipa', else 'name'.
    - Output: WAV mono @ cfg.sample_rate, filename = '<Actual Name>.wav'
    """
    out_dir = ensure_dir(out_dir)

    # Build paths
    fname = sanitize_filename(name)
    wav_path = Path(out_dir) / f"{fname}.wav"
    tmp_mp3 = Path(out_dir) / f".__{fname}.tmp.mp3"

    # Choose exactly what to speak (one clean line)
    text = (speak_text or ipa or name or "").strip()
    # Guard against accidental multi-line/metadata blocks:
    # If someone passed a block with lines, pick just the first non-empty line.
    if "\n" in text:
        for line in text.splitlines():
            line = line.strip()
            if line:
                text = line
                break
        text = text.strip()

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

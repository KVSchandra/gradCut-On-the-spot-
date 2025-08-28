# app/pipeline.py
from __future__ import annotations
from pathlib import Path
from typing import Callable, Optional, List, Dict

from app.db import Base, engine, SessionLocal
from app.models import Record
from app.ingest import load_input
from app.tts import synthesize
from app.audio_utils import normalize_wav
from app.validate import asr_transcribe, similarity
from app.config import cfg
from app.export_jsonl import export_jsonl
from app.llm_providers import analyze_name
from app.pronounce_ai import to_readable_respelling


def _write_master_notepad(audio_root: str, name: str, ipa: str, pron: str) -> None:
    """
    Append name + respelling into a single notepad stored inside audio folder.
    """
    out_file = Path(audio_root) / "pronunciations.txt"
    with out_file.open("a", encoding="utf-8") as f:
        f.write(f"Actual Name: {name}\n")
        f.write(f"IPA: {pron}\n\n")  # we only keep the respelling for Jenny
        

def _process_row(idx: int, name: str, extra: Dict) -> Dict:
    # 1) LLM: detect language + IPA (best-effort)
    out = analyze_name(name)
    lang = out.get("lang", "und")
    ipa = out.get("ipa", "")

    # 2) LLM: convert name + IPA -> realistic respelling for TTS
    pron = to_readable_respelling(name, ipa)

    # 3) Generate audio (Jenny reads respelling, not raw IPA)
    wav_path = synthesize(
        name=name, lang=lang, ipa=ipa, speak_text=pron,
        out_dir=cfg.audio_root, serial=idx
    )

    # 4) Normalize + quick ASR
    normalize_wav(wav_path)
    asr_text, lang_prob = asr_transcribe(wav_path)
    conf = max(lang_prob, similarity(asr_text, name))

    # 5) Save in DB
    with SessionLocal() as s:
        rec = Record(
            name=name, lang=lang, ipa=ipa, phonemes=ipa,
            wav_path=wav_path, asr_text=asr_text, asr_confidence=float(conf),
        )
        s.add(rec); s.commit()

    # 6) Append to master notepad
    _write_master_notepad(cfg.audio_root, name, ipa, pron)

    # 7) Return payload
    payload = dict(extra); payload.update({
        "name": name, "lang": lang, "ipa": ipa, "respelling": pron,
        "audio_path": wav_path, "asr_text": asr_text, "asr_confidence": conf,
    })
    return payload


def process_file(input_path: str | Path, progress_cb: Optional[Callable[[int,int,str], None]] = None, name_col: str | None = "Official name") -> str:
    Path("db").mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)

    # wipe master notepad at start
    Path(cfg.audio_root).mkdir(parents=True, exist_ok=True)
    master_file = Path(cfg.audio_root) / "pronunciations.txt"
    master_file.write_text("", encoding="utf-8")

    df = load_input(str(input_path), name_col=name_col)
    total = len(df); results: List[Dict] = []

    for idx, (_, row) in enumerate(df.iterrows(), start=1):
        name = str(row["name"]).strip()
        payload = _process_row(idx, name, row.to_dict())
        results.append(payload)
        if progress_cb: progress_cb(idx, total, name)

    return export_jsonl(results)

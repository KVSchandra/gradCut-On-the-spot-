from faster_whisper import WhisperModel
from app.config import cfg
from difflib import SequenceMatcher
_model = None
def _get_model():
    global _model
    if _model is None:
        _model = WhisperModel(cfg.whisper_model_size, device="cpu", compute_type="int8")
    return _model
def asr_transcribe(wav_path: str) -> tuple[str, float]:
    model = _get_model()
    segments, info = model.transcribe(wav_path, beam_size=1)
    text = "".join([s.text for s in segments]).strip()
    return text, info.language_probability or 0.0
def similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()

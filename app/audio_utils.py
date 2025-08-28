from pydub import AudioSegment
from pathlib import Path
from app.config import cfg

PAD_MS = 250           # 250ms silence at start & end for clarity
CLIP_HEADROOM_DB = -0.1  # leave headroom to avoid clipping

def _apply_gain_to_target_dbfs(seg: AudioSegment, target_dbfs: float) -> AudioSegment:
    # bring average loudness to target, then guard against clipping
    change = target_dbfs - seg.dBFS
    boosted = seg.apply_gain(change)
    if boosted.max_dBFS > CLIP_HEADROOM_DB:
        boosted = boosted.apply_gain(CLIP_HEADROOM_DB - boosted.max_dBFS)
    return boosted

def normalize_wav(path: str | Path) -> None:
    p = Path(path)
    audio = AudioSegment.from_file(p).set_channels(1).set_frame_rate(cfg.sample_rate)

    # smooth edges (clicks) and pad a little
    audio = audio.fade_in(10).fade_out(20)
    silence = AudioSegment.silent(duration=PAD_MS, frame_rate=cfg.sample_rate)
    audio = silence + audio + silence

    # normalize to your target (set in .env)
    audio = _apply_gain_to_target_dbfs(audio, cfg.target_loudness)

    # Always export WAV (no MP3 kept anywhere)
    audio.export(p, format="wav")

from dataclasses import dataclass
import os
from dotenv import load_dotenv
load_dotenv()
@dataclass
class Config:
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY")
    ollama_base_url: str | None = os.getenv("OLLAMA_BASE_URL")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "llama3.1:latest")
    db_url: str = os.getenv("DB_URL", "sqlite:///db/app.db")
    audio_root: str = os.getenv("AUDIO_ROOT", "data/audio")
    export_dir: str = os.getenv("EXPORT_DIR", "data/export")
    sample_rate: int = int(os.getenv("SAMPLE_RATE", "16000"))
    target_loudness: float = float(os.getenv("TARGET_LOUDNESS", "-20.0"))
    whisper_model_size: str = os.getenv("WHISPER_MODEL_SIZE", "small")
cfg = Config()

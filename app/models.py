from sqlalchemy import String, Integer, Float, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from app.db import Base
class Record(Base):
    __tablename__ = "records"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(256), index=True)
    lang: Mapped[str] = mapped_column(String(16))
    ipa: Mapped[str] = mapped_column(String(512))
    phonemes: Mapped[str] = mapped_column(Text)
    wav_path: Mapped[str] = mapped_column(String(512))
    asr_text: Mapped[str] = mapped_column(Text, default="")
    asr_confidence: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

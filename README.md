# Name Pronunciation Pipeline (no override / no plagiarism check)

End-to-end: ingest CSV/XLSX → LLM (lang + IPA) → TTS (XTTS v2) → audio cleanup → Whisper validation → JSONL export.

## Quick Start (Windows PowerShell)
choco install ffmpeg -y
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env   # set OPENAI_API_KEY
python -m app.cli run "data\input\names.xlsx"

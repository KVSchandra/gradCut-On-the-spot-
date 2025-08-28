import json
from pathlib import Path
from app.config import cfg
def export_jsonl(records: list[dict]) -> str:
    out_dir = Path(cfg.export_dir); out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "dataset.jsonl"
    with out_path.open("w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return str(out_path)

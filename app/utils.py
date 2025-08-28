from pathlib import Path
import pandas as pd
from typing import Iterable

def ensure_dir(p: str | Path) -> Path:
    p = Path(p); p.mkdir(parents=True, exist_ok=True); return p

def read_table(path: str | Path) -> pd.DataFrame:
    p = Path(path)
    if p.suffix.lower() in [".xlsx", ".xls"]:
        return pd.read_excel(p, dtype=str).fillna("")
    elif p.suffix.lower() == ".csv":
        return pd.read_csv(p, dtype=str, keep_default_na=False).fillna("")
    else:
        raise ValueError("Please provide .csv or .xlsx file")

def to_csv_safe(df: pd.DataFrame, path: str | Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True); df.to_csv(path, index=False)

def sanitize_filename(s: str) -> str:
    return "".join(c for c in s if c.isalnum() or c in ("-", "_", " ")).rstrip()

def join_phonemes(phs: Iterable[str]) -> str:
    return ",".join([p.strip() for p in phs if str(p).strip()])

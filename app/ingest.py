import re
import pandas as pd
from app.utils import read_table

DIGIT_ONLY_RE = re.compile(r"^\s*\d+(?:\.\d+)?\s*$")

def load_input(path: str, name_col: str | None = "Official name") -> pd.DataFrame:
    df = read_table(path)  # reads with dtype=str, no numeric coercion

    # find "Official name" case-insensitively
    selected = None
    if name_col:
        want = name_col.strip().lower()
        for c in df.columns:
            if c.strip().lower() == want:
                selected = c
                break
    if not selected:
        raise ValueError("Column 'Official name' not found in the file.")

    # normalize to 'name'
    df = df.rename(columns={selected: "name"})
    # clean text: collapse spaces/hyphens/apostrophes sensibly
    def _clean(s: str) -> str:
        s = str(s).replace("\u00A0"," ").strip()       # non-breaking spaces
        s = re.sub(r"\s+", " ", s)                    # collapse spaces
        s = s.strip("-–—'")                          # trim stray punct
        return s
    df["name"] = df["name"].map(_clean)

    # drop empty / numeric-only rows
    df = df[~df["name"].str.match(DIGIT_ONLY_RE, na=False)]
    df = df[df["name"] != ""].reset_index(drop=True)
    return df

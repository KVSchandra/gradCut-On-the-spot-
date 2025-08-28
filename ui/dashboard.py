import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st
import json, pandas as pd
from datetime import datetime
from app.pipeline import process_file

st.set_page_config(page_title="Pronunciations Uploader", layout="wide")
st.title("Name Pronunciation Pipeline (Upload → Process)")

uploaded = st.file_uploader("Upload CSV/XLSX with an 'Official name' column", type=["csv","xlsx","xls"])
status = st.empty()
prog = st.progress(0, text="Idle")
result_placeholder = st.container()

def _progress_cb(current:int, total:int, name:str):
    pct = int(current/total*100) if total else 0
    prog.progress(pct, text=f"Processing {current}/{total}: {name}")

if uploaded is not None:
    # Preview without saving yet
    try:
        ext = Path(uploaded.name).suffix.lower()
        if ext == ".csv":
            preview_df = pd.read_csv(uploaded, dtype=str, keep_default_na=False).fillna("")
        else:
            preview_df = pd.read_excel(uploaded, dtype=str).fillna("")
        st.subheader("Preview (first 20 rows)")
        st.dataframe(preview_df.head(20), use_container_width=True)
    except Exception as e:
        st.error(f"Could not read file: {e}")
        preview_df = None

    if preview_df is not None:
        has_official = any(c.strip().lower()=="official name" for c in preview_df.columns)
        if not has_official:
            st.error("Column 'Official name' not found. Please add it to your file.")
        else:
            if st.button("Process file", type="primary"):
                # Save to disk then process
                input_dir = Path("data/input"); input_dir.mkdir(parents=True, exist_ok=True)
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                safe = uploaded.name.replace(" ", "_")
                dest = input_dir / f"{timestamp}_{safe}"
                with dest.open("wb") as f: f.write(uploaded.getbuffer())
                status.info(f"Saved to: {dest}")

                try:
                    out_jsonl = process_file(str(dest), progress_cb=_progress_cb, name_col="Official name")
                    status.success(f"Done! Export at: {out_jsonl}")
                    prog.progress(100, text="Completed ✅")

                    result_placeholder.divider()
                    st.subheader("Results")
                    rows = [json.loads(l) for l in Path(out_jsonl).read_text(encoding="utf-8").splitlines()]
                    st.dataframe(
                        [{"name": r.get("name",""),
                          "lang": r.get("lang",""),
                          "ipa": r.get("ipa",""),
                          "asr_confidence": round(float(r.get("asr_confidence",0)),2),
                          "audio_path": r.get("audio_path","")} for r in rows],
                        use_container_width=True
                    )
                    names = [r["name"] for r in rows]
                    sel = st.selectbox("Pick a name to listen", names)
                    rec = next(r for r in rows if r["name"] == sel)
                    st.write(f"**Origin language (ISO):** {rec.get('lang','')}")
                    st.write(f"**IPA:** {rec.get('ipa','')}")
                    st.write(f"**Phonemes:** {', '.join(rec.get('phonemes', []))}")
                    ap = rec.get("audio_path")
                    if ap and Path(ap).exists():
                        st.audio(ap)
                    with open(out_jsonl, "rb") as f:
                        st.download_button("Download JSONL", data=f, file_name=Path(out_jsonl).name, mime="application/json")

                except Exception as e:
                    status.error(f"Error: {e}")
                    st.exception(e)

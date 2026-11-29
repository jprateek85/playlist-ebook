"""Playlist -> transcripts -> ebook/playbook draft. Run: uv run streamlit run app.py --server.address 127.0.0.1 --server.headless true"""
import re
from typing import Any
import tempfile
from pathlib import Path

import streamlit as st
import yt_dlp
from faster_whisper import WhisperModel

OUT = Path(__file__).parent / "output"
PROMPT = """Turn the attached ebook draft into a structured playbook.
Per chapter: 1) a 3-line summary, 2) key rules/steps as a checklist, 3) examples, 4) mistakes to avoid.
Then add: an executive summary, a glossary, and a one-page cheat sheet.
Use only what the transcripts say; mark anything unclear as [unclear] instead of guessing."""


def slug(s: str) -> str:
    return re.sub(r"[^\w\- ]+", "", s).strip()[:80] or "untitled"


@st.cache_data(show_spinner=False)
def list_playlist(url: str) -> tuple[str, list]:
    with yt_dlp.YoutubeDL({"extract_flat": True, "quiet": True}) as y:  # type: ignore[arg-type]
        info = y.extract_info(url, download=False) or {}
    vids = [e for e in info.get("entries", []) if e and e.get("id")]
    return info.get("title") or "playlist", vids


@st.cache_resource(show_spinner="Loading Whisper model (first run downloads it)...")
def load_model(size: str) -> WhisperModel:
    return WhisperModel(size, device="cpu", compute_type="int8")


def transcribe(vid: dict, model: WhisperModel, dest: Path) -> None:
    # faster-whisper decodes audio itself (PyAV), so no system ffmpeg is needed.
    with tempfile.TemporaryDirectory() as tmp:
        opts: Any = {"format": "bestaudio", "outtmpl": f"{tmp}/a.%(ext)s", "quiet": True}
        with yt_dlp.YoutubeDL(opts) as y:
            y.download([f"https://www.youtube.com/watch?v={vid['id']}"])
        segs, _ = model.transcribe(str(next(Path(tmp).iterdir())), vad_filter=True)
        texts = [s.text.strip() for s in segs]
    paras = [" ".join(texts[i:i + 6]) for i in range(0, len(texts), 6)]
    dest.write_text("\n\n".join(paras), encoding="utf-8")


st.set_page_config(page_title="Playlist → Ebook", layout="centered")
st.title("Playlist → Ebook / Playbook")
url = st.text_input("YouTube playlist URL")
size = st.selectbox("Whisper model", ["tiny", "base", "small"], index=1,
                    help="Bigger = more accurate, slower. All run locally on CPU.")

if st.button("1. List videos", disabled=not url):
    try:
        st.session_state["pl"] = list_playlist(url)
    except Exception as e:
        st.error(f"Could not read playlist: {e}")

if "pl" in st.session_state:
    title, vids = st.session_state["pl"]
    folder = OUT / slug(title)
    st.subheader(f"{title} — {len(vids)} videos")
    with st.expander("Videos"):
        for i, v in enumerate(vids, 1):
            st.write(f"{i}. {v.get('title')}")

    if st.button("2. Transcribe playlist"):
        folder.mkdir(parents=True, exist_ok=True)
        model = load_model(size)
        bar = st.progress(0.0)
        for i, v in enumerate(vids, 1):
            f = folder / f"{i:03d} {slug(v.get('title') or v['id'])}.txt"
            bar.progress((i - 1) / len(vids), text=f"{i}/{len(vids)}: {v.get('title')}")
            if f.exists():  # resume: skip finished videos
                continue
            try:
                transcribe(v, model, f)
            except Exception as e:
                st.warning(f"Skipped '{v.get('title')}': {e}")
        bar.progress(1.0, text="Done")

    done = sorted(folder.glob("*.txt")) if folder.exists() else []
    st.caption(f"{len(done)} transcripts saved in {folder}")

    if done and st.button("3. Build ebook"):
        parts = [f"# {title}\n", "## Contents\n"]
        parts += [f"{i}. {p.stem[4:]}" for i, p in enumerate(done, 1)]
        for i, p in enumerate(done, 1):
            parts.append(f"\n\n## Chapter {i}: {p.stem[4:]}\n\n{p.read_text(encoding='utf-8')}")
        (folder / "ebook.md").write_text("\n".join(parts), encoding="utf-8")
        (folder / "claude_prompt.md").write_text(PROMPT, encoding="utf-8")
        st.success(f"Saved ebook.md and claude_prompt.md in {folder}")

    if (folder / "ebook.md").exists():
        c1, c2 = st.columns(2)
        c1.download_button("Download ebook.md", (folder / "ebook.md").read_bytes(), "ebook.md")
        c2.download_button("Download Claude prompt", PROMPT, "claude_prompt.md")
        st.info("Final step: give ebook.md and the prompt to Claude to turn the draft into the playbook.")

"""Playlist -> transcripts -> ebook/playbook draft. Run: uv run streamlit run app.py --server.address 127.0.0.1 --server.headless true"""
import os
import re
import time
from typing import Any
import tempfile
from pathlib import Path

import streamlit as st
import yt_dlp
from faster_whisper import WhisperModel

OUT = Path(__file__).parent / "output"
RULE = "Use only what the transcripts say; mark anything unclear as [unclear] instead of guessing."
PROMPTS = {
    "Ebook / playbook": f"""Turn the attached ebook draft into a structured playbook.
Per chapter: 1) a 3-line summary, 2) key rules/steps as a checklist, 3) examples, 4) mistakes to avoid.
Then add: an executive summary, a glossary, and a one-page cheat sheet. {RULE}""",
    "Social media content": f"""From the attached transcripts, write social posts: 10 short X/Twitter posts, 3 LinkedIn posts,
and 5 short-video scripts (hook, 3 points, call to action). Each must trace to a specific video. {RULE}""",
    "Strategy development": f"""From the attached transcripts, extract every trading strategy and rule: entry, exit, stop, sizing,
market conditions, claimed results. List contradictions between videos. Flag every claim that needs
independent backtesting before use. {RULE}""",
    "Routines": f"""From the attached transcripts, build daily/weekly routines: pre-market checklist, in-session rules,
post-market review, and a weekly review template. {RULE}""",
}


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


def transcribe(vid: dict, model: WhisperModel, dest: Path, on=lambda frac, stage: None) -> None:
    """on(frac 0..1 for this video, stage text) is called as work progresses."""
    # faster-whisper decodes audio itself (PyAV), so no system ffmpeg is needed.
    def hook(d: dict) -> None:
        total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
        if total:
            on(0.1 * d.get("downloaded_bytes", 0) / total, "Downloading audio")

    with tempfile.TemporaryDirectory() as tmp:
        opts: Any = {"format": "bestaudio", "outtmpl": f"{tmp}/a.%(ext)s", "quiet": True,
                     "noprogress": True, "progress_hooks": [hook]}
        with yt_dlp.YoutubeDL(opts) as y:
            y.download([f"https://www.youtube.com/watch?v={vid['id']}"])
        segs, info = model.transcribe(str(next(Path(tmp).iterdir())), vad_filter=True)
        texts = []
        for s in segs:  # lazy generator: audio position gives real progress
            texts.append(s.text.strip())
            on(0.1 + 0.9 * min(s.end / (info.duration or s.end or 1), 1), "Transcribing")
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
        n, t0 = len(vids), time.time()
        bar = st.progress(0.0)
        status = st.empty()
        for i, v in enumerate(vids, 1):
            f = folder / f"{i:03d} {slug(v.get('title') or v['id'])}.txt"
            if f.exists():  # resume: skip finished videos
                continue

            def show(frac: float, stage: str, i=i, v=v) -> None:
                done = (i - 1 + frac) / n
                mins = int((time.time() - t0) // 60)
                bar.progress(done, text=f"Video {i}/{n} — {stage} {int(frac * 100)}%  ·  overall {int(done * 100)}%")
                status.caption(f"⏱ {mins} min elapsed · {v.get('title')}")

            show(0.0, "Starting")
            try:
                transcribe(v, model, f, show)
            except Exception as e:
                st.warning(f"Skipped '{v.get('title')}': {e}")
        bar.progress(1.0, text="Done — all videos processed")
        status.empty()

    done = sorted(folder.glob("*.txt")) if folder.exists() else []
    st.caption(f"{len(done)} transcripts saved in {folder} (never deleted by this app)")
    if done:
        if st.button("Open transcripts folder"):
            os.startfile(folder)  # Windows only
        st.subheader("Use the transcripts")
        purpose = st.selectbox("Purpose", list(PROMPTS))
        NL = chr(10)
        parts = [f"# {title}" + NL, "## Contents" + NL]
        parts += [f"{i}. {p.stem[4:]}" for i, p in enumerate(done, 1)]
        for i, p in enumerate(done, 1):
            parts.append(NL * 2 + f"## Chapter {i}: {p.stem[4:]}" + NL * 2 + p.read_text(encoding="utf-8"))
        book = NL.join(parts)
        if st.button("3. Save combined file + prompt"):
            (folder / "ebook.md").write_text(book, encoding="utf-8")
            (folder / f"prompt - {slug(purpose)}.md").write_text(PROMPTS[purpose], encoding="utf-8")
            st.success(f"Saved ebook.md and the prompt in {folder}")
        c1, c2 = st.columns(2)
        c1.download_button("Download combined transcripts", book, "ebook.md")
        c2.download_button("Download prompt", PROMPTS[purpose], f"prompt - {slug(purpose)}.md")
        st.info("Give the combined file and the prompt to Claude. Run it again with another purpose any time.")

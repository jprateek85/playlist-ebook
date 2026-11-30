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
RULE = "Use only what the transcripts say; silently leave out numbers that are unclear instead of guessing."
COACH = ("Write in a practical coaching style: second person, confident, encouraging, concrete, detailed. "
         "Teach, do not critique. One short disclaimer at the front only; keep risks to a few short watch-outs.")
PROMPTS = {
    "Ebook / playbook": f"""Turn the attached ebook draft into a detailed playbook. {COACH}
Per chapter: the idea, setup checklist, numbered rules with explanations, a worked example, what the data showed,
the sweet spot, 6-8 coaching notes, mistakes and how to fix them, and a 2-week practice drill.
Then add: an executive summary, a which-strategy-when guide, daily routine, glossary and a one-page cheat sheet. {RULE}""",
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


def ydl_opts(browser: str, **extra) -> Any:
    o: dict = {"quiet": True, **extra}
    if browser != "None":  # opt-in: reuse your own logged-in browser session (needed for most Instagram)
        o["cookiesfrombrowser"] = (browser.lower(),)
    return o


@st.cache_data(show_spinner=False)
def list_links(urls: tuple, name: str, browser: str) -> tuple[str, list]:
    """Each link may be a playlist/profile (expanded) or a single video/reel (kept as is)."""
    vids, title = [], ""
    for u in urls:
        with yt_dlp.YoutubeDL(ydl_opts(browser, extract_flat=True)) as y:
            info = y.extract_info(u, download=False) or {}
        entries = info.get("entries")
        if entries is None:
            entries, title = [info], title or ""
        elif len(urls) == 1:
            title = info.get("title") or ""
        for e in entries:
            if e and e.get("id"):
                link = e.get("webpage_url") or e.get("url") or u
                vids.append({"id": e["id"], "title": e.get("title") or f"{e.get('extractor_key', 'video')} {e['id']}", "url": link})
    return title or name or "My links", vids


MEDIA = {".mp4", ".mkv", ".mov", ".avi", ".webm", ".m4v", ".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".opus"}


def list_folder(folder: str) -> list:
    root = Path(folder.strip().strip('"'))
    if not root.is_dir():
        raise ValueError(f"Not a folder: {root}")
    files = sorted(p for p in root.rglob("*") if p.suffix.lower() in MEDIA)
    return [{"id": p.stem, "title": p.stem, "path": str(p)} for p in files]


@st.cache_resource(show_spinner="Loading Whisper model (first run downloads it)...")
def load_model(size: str) -> WhisperModel:
    return WhisperModel(size, device="cpu", compute_type="int8")


def transcribe(vid: dict, model: WhisperModel, dest: Path, on=lambda frac, stage: None, browser: str = "None") -> None:
    """on(frac 0..1 for this video, stage text) is called as work progresses."""
    # faster-whisper decodes audio itself (PyAV), so no system ffmpeg is needed.
    def hook(d: dict) -> None:
        total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
        if total:
            on(0.1 * d.get("downloaded_bytes", 0) / total, "Downloading audio")

    with tempfile.TemporaryDirectory() as tmp:
        if vid.get("path"):  # local file: no download needed
            src = vid["path"]
        else:
            opts = ydl_opts(browser, format="bestaudio/best", outtmpl=f"{tmp}/a.%(ext)s",
                            noprogress=True, progress_hooks=[hook])
            with yt_dlp.YoutubeDL(opts) as y:
                y.download([vid.get("url") or f"https://www.youtube.com/watch?v={vid['id']}"])
            src = str(next(Path(tmp).iterdir()))
        segs, info = model.transcribe(src, vad_filter=True)
        texts = []
        for s in segs:  # lazy generator: audio position gives real progress
            texts.append(s.text.strip())
            on(0.1 + 0.9 * min(s.end / (info.duration or s.end or 1), 1), "Transcribing")
    paras = [" ".join(texts[i:i + 6]) for i in range(0, len(texts), 6)]
    dest.write_text("\n\n".join(paras), encoding="utf-8")


st.set_page_config(page_title="Playlist → Ebook", layout="centered")
st.title("Playlist → Ebook / Playbook")
links = st.text_area("Links, one per line", height=120,
                     help="YouTube playlist or video, Instagram reel/post/profile. Mix freely. "
                          "Instagram has no playlists: paste the reel links you want, one per line.")
name = st.text_input("Collection name (for a list of single links)", "My links")
c1, c2 = st.columns(2)
size = c1.selectbox("Whisper model", ["tiny", "base", "small"], index=1,
                    help="Bigger = more accurate, slower. All run locally on CPU.")
browser = c2.selectbox("Use my browser login (Instagram)", ["None", "Edge", "Chrome", "Firefox"],
                       help="Instagram usually needs you logged in. This lets yt-dlp read your own browser's "
                            "cookies on this PC only. Close the browser first on Windows if it errors.")
folder_in = st.text_input("Or a folder on this PC with your videos/audio",
                          help="Example: C:/Users/you/Videos/trading. Subfolders are included. Files are read in place, never changed.")
urls = tuple(u.strip() for u in links.splitlines() if u.strip())

if st.button("1. List videos", disabled=not (urls or folder_in.strip())):
    try:
        t, vs = list_links(urls, name, browser) if urls else (name or "My links", [])
        if folder_in.strip():
            vs = vs + list_folder(folder_in)
            if not urls:
                t = Path(folder_in.strip().strip('"')).name or name
        st.session_state["pl"] = (t, vs)
    except Exception as e:
        st.error(f"Could not read links/folder: {e}")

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
        n, t0, failed = len(vids), time.time(), []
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

            for attempt in (1, 2, 3):  # YouTube 403s are usually temporary
                show(0.0, "Starting" if attempt == 1 else f"Retry {attempt}/3")
                try:
                    transcribe(v, model, f, show, browser)
                    break
                except Exception as e:
                    if attempt == 3:
                        failed.append(f"{v.get('title')} — {e}")
                    else:
                        time.sleep(5 * attempt)
        bar.progress(1.0, text=f"Done — {n - len(failed)}/{n} videos transcribed")
        if failed:
            nl2 = chr(10) * 2
            st.warning("Failed after 3 tries (click 'Transcribe playlist' again to retry only these):"
                       + nl2 + nl2.join(failed))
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

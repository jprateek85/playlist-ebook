# Playlist Ebook

Playlist Ebook turns a video playlist (YouTube, Instagram, or a local folder of video/audio files) into chapter-ordered text transcripts and one combined `ebook.md`, plus a ready-made prompt you can give to an AI assistant. Transcription runs locally with [faster-whisper](https://github.com/SYSTRAN/faster-whisper), so there is no paid transcription API.

## What it does

1. Collects links (YouTube playlists or videos, Instagram reels/posts/profiles) or a folder of video/audio files on your PC.
2. Transcribes each video locally with a Whisper model of your choice (`tiny`, `base` or `small`; bigger is more accurate but slower). It runs on the CPU.
3. Combines the transcripts, in order, into a single `ebook.md` with a contents list and one chapter per video.
4. Lets you pick a purpose (**Ebook / playbook**, **Social media content**, **Strategy development**, **Routines**) and saves a matching prompt file next to the combined transcripts.

The app does **not** write the ebook itself. It prepares the source material and the prompt; you give both to an AI assistant of your choice.

## Built for long playlists

- A progress bar shows the current video, stage and overall progress.
- Resumable: videos that already have a transcript are skipped, so you can stop and continue later.
- Each video is retried automatically up to 3 times (downloads fail temporarily now and then).
- Videos that still fail are listed, and clicking **Transcribe playlist** again retries only those.

## Requirements

- Python 3.13 or newer
- [uv](https://docs.astral.sh/uv/)
- No system ffmpeg needed: audio is decoded by [PyAV](https://github.com/PyAV-Org/PyAV).

The first run downloads the chosen Whisper model.

## Quick start

```bash
git clone https://github.com/jprateek85/playlist-ebook.git
cd playlist-ebook
uv run streamlit run app.py --server.address 127.0.0.1 --server.headless true
```

Then open <http://localhost:8501>.

On Windows you can instead double-click `Playlist Ebook.bat`. It starts the app on port 8601 and opens <http://127.0.0.1:8601>.

## Usage

1. Paste links, one per line, and/or enter a folder path on your PC (subfolders are included; files are read in place and never changed).
2. Choose the Whisper model and give the collection a name (used for a list of single links).
3. Click **1. List videos**.
4. Click **2. Transcribe playlist**.
5. Choose a **Purpose**, then click **3. Save combined file + prompt** (or use the download buttons).
6. Give `ebook.md` and the prompt file to your AI assistant.

Output is written to `output/<collection>/`:

```text
output/<collection>/
  001 First video title.txt
  002 Second video title.txt
  ...
  ebook.md
  prompt - <purpose>.md
```

The app never deletes transcripts. To redo one, move or rename its `.txt` file.

## Instagram

Instagram usually needs a logged-in session. Pick Edge, Chrome or Firefox under "Use my browser login" and [yt-dlp](https://github.com/yt-dlp/yt-dlp) reads that browser's cookies on your own computer only. Nothing is sent anywhere else. On Windows, close the browser first if it errors. Instagram has no playlists, so paste the individual reel links you want.

## Optional: example downstream scripts

`build_playbook.py`, `build_docx.py` and `make_diagrams.py` are examples of what one specific project did after the transcripts were turned into finished playbook chapters. They are not general tools and are hard-coded to that project's folders.

- They need chapter files under `output/` (for example `output/Backtested by Groww/playbook_source`), which you must write first.
- `build_playbook.py` assembles chapters and diagrams into Markdown and HTML.
- `build_docx.py` makes an editable Word file.
- `make_diagrams.py` generates SVG diagrams. Converting them to PNG for Word uses Microsoft Edge on Windows.

## Responsible use

Only transcribe content you have the right to use. Respect each platform's terms of service and creators' copyright, and credit your sources.

## Tech stack

Python, [Streamlit](https://streamlit.io/), [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [yt-dlp](https://github.com/yt-dlp/yt-dlp), [PyAV](https://github.com/PyAV-Org/PyAV), managed with [uv](https://docs.astral.sh/uv/).

## Contributing

Issues and pull requests are welcome. Good first issues:

- Linux/macOS support for the "Open transcripts folder" button (it currently uses Windows-only `os.startfile`).
- More languages and a spoken-language setting.
- EPUB export.
- Tests.

## Licence

MIT. See [LICENSE](LICENSE).

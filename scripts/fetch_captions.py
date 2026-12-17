#!/usr/bin/env python3
"""Fetch YouTube captions (never the video) and emit a timestamped transcript.

Usage:
    python3 fetch_captions.py "https://www.youtube.com/watch?v=VIDEO_ID" --out ./transcript
    python3 fetch_captions.py path/to/captions.vtt --out ./transcript
    python3 fetch_captions.py path/to/captions.srt --out ./transcript

Writes transcript.json and transcript.md into the output directory.
Python standard library only. URL mode shells out to yt-dlp if available.
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import parse_qs, urlparse

TIMESTAMP_RE = re.compile(
    r"(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{1,3})"
)
TAG_RE = re.compile(r"<[^>]+>")
YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be", "www.youtu.be"}


class CaptionError(Exception):
    """A user-facing failure with a clear message."""


def parse_timestamp(value):
    """Parse 'HH:MM:SS.mmm' / 'MM:SS,mmm' into seconds (float)."""
    match = TIMESTAMP_RE.fullmatch(value.strip())
    if not match:
        raise CaptionError(f"Unrecognized timestamp: {value!r}")
    hours, minutes, seconds, millis = match.groups()
    return (
        int(hours or 0) * 3600
        + int(minutes) * 60
        + int(seconds)
        + int(millis.ljust(3, "0")) / 1000.0
    )


def format_timestamp(seconds):
    """Format seconds as MM:SS, or HH:MM:SS when over an hour."""
    total = int(seconds)
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def clean_text(raw):
    text = TAG_RE.sub("", raw)
    text = text.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    text = text.replace("&quot;", '"').replace("&#39;", "'").replace("&nbsp;", " ")
    return re.sub(r"\s+", " ", text).strip()


def _dedupe(cues):
    """Drop empty cues and rolling-caption repeats (same or contained text)."""
    result = []
    for cue in cues:
        if not cue["text"]:
            continue
        if result:
            prev = result[-1]["text"]
            norm = lambda s: s.lower().strip(" .!?")
            if norm(cue["text"]) == norm(prev):
                result[-1]["end"] = cue["end"]
                continue
            if norm(cue["text"]).startswith(norm(prev)) and cue["start"] - result[-1]["start"] < 10:
                # Rolling auto-captions: keep only the newest, fullest line.
                result[-1] = cue
                continue
        result.append(cue)
    return result


def parse_vtt(text):
    """Parse WebVTT caption text into a list of {start, end, text} cues."""
    cues = []
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if "-->" in line:
            start_raw, _, rest = line.partition("-->")
            end_raw = rest.strip().split()[0] if rest.strip() else ""
            body = []
            i += 1
            while i < len(lines) and lines[i].strip():
                body.append(lines[i].strip())
                i += 1
            cues.append(
                {
                    "start": parse_timestamp(start_raw),
                    "end": parse_timestamp(end_raw),
                    "text": clean_text(" ".join(body)),
                }
            )
        else:
            i += 1
    return _dedupe(cues)


def parse_srt(text):
    """Parse SubRip (.srt) caption text into a list of {start, end, text} cues."""
    cues = []
    blocks = re.split(r"\n\s*\n", text.replace("\r\n", "\n").replace("\r", "\n").strip())
    for block in blocks:
        lines = [ln.strip() for ln in block.split("\n") if ln.strip()]
        timing = next((ln for ln in lines if "-->" in ln), None)
        if timing is None:
            continue
        start_raw, _, rest = timing.partition("-->")
        end_raw = rest.strip().split()[0] if rest.strip() else ""
        body = [ln for ln in lines if "-->" not in ln and not ln.isdigit()]
        cues.append(
            {
                "start": parse_timestamp(start_raw),
                "end": parse_timestamp(end_raw),
                "text": clean_text(" ".join(body)),
            }
        )
    return _dedupe(cues)


def parse_caption_file(path):
    text = Path(path).read_text(encoding="utf-8-sig", errors="replace")
    suffix = Path(path).suffix.lower()
    if suffix == ".vtt":
        return parse_vtt(text)
    if suffix == ".srt":
        return parse_srt(text)
    raise CaptionError(f"Unsupported caption file type: {suffix or '(none)'} — use .vtt or .srt")


def youtube_video_id(url):
    parsed = urlparse(url)
    if parsed.hostname not in YOUTUBE_HOSTS:
        return None
    if parsed.hostname.endswith("youtu.be"):
        return parsed.path.strip("/") or None
    if parsed.path.startswith("/shorts/") or parsed.path.startswith("/live/"):
        return parsed.path.split("/")[2] or None
    values = parse_qs(parsed.query).get("v")
    return values[0] if values else None


def fetch_from_youtube(url):
    """Return (metadata, cues) using yt-dlp. Captions only, never the video."""
    if youtube_video_id(url) is None:
        raise CaptionError(
            "That does not look like a YouTube video URL. "
            "Expected something like https://www.youtube.com/watch?v=VIDEO_ID"
        )
    yt_dlp = shutil.which("yt-dlp")
    if yt_dlp is None:
        raise CaptionError(
            "yt-dlp is not installed or not on PATH, so captions cannot be fetched.\n"
            "Install it with:  pipx install yt-dlp   (or: brew install yt-dlp)\n"
            "Or download a .vtt/.srt caption file yourself and pass its path instead."
        )

    meta_proc = subprocess.run(
        [yt_dlp, "--skip-download", "--dump-single-json", "--no-warnings", url],
        capture_output=True, text=True, timeout=120,
    )
    if meta_proc.returncode != 0:
        raise CaptionError(
            "yt-dlp could not read that video. It may be private, removed, or region-locked.\n"
            + (meta_proc.stderr.strip().splitlines() or [""])[-1]
        )
    info = json.loads(meta_proc.stdout)
    metadata = {
        "title": info.get("title"),
        "url": info.get("webpage_url") or url,
        "video_id": info.get("id"),
        "duration_seconds": info.get("duration"),
        "uploader": info.get("uploader"),
    }

    with tempfile.TemporaryDirectory() as tmp:
        sub_proc = subprocess.run(
            [
                yt_dlp, "--skip-download", "--no-warnings",
                "--write-subs", "--write-auto-subs",
                "--sub-langs", "en.*,en",
                "--sub-format", "vtt",
                "-o", str(Path(tmp) / "captions.%(ext)s"),
                url,
            ],
            capture_output=True, text=True, timeout=180,
        )
        caption_files = sorted(Path(tmp).glob("captions*.vtt"))
        # yt-dlp may download one caption track (e.g. en-orig) and then fail
        # on another (e.g. en, HTTP 429). A downloaded track is success —
        # only fail when nothing was downloaded at all.
        if not caption_files:
            raise CaptionError(
                "No English captions (manual or automatic) were found for this video, "
                "so Tube2Repo cannot build steps from it. Try a video with captions, "
                "or pass a local .vtt/.srt file."
            )
        cues = parse_caption_file(caption_files[0])

    if not cues:
        raise CaptionError("Captions were downloaded but contained no readable cues.")
    return metadata, cues


def render_markdown(metadata, cues):
    lines = []
    title = metadata.get("title") or "Tutorial transcript"
    lines.append(f"# {title}")
    lines.append("")
    if metadata.get("url"):
        lines.append(f"Source: {metadata['url']}")
    if metadata.get("uploader"):
        lines.append(f"Creator: {metadata['uploader']}")
    lines.append("")
    lines.append("> Timestamped captions for study use. Summarize and link timestamps;")
    lines.append("> do not republish this transcript.")
    lines.append("")
    video_id = metadata.get("video_id")
    for cue in cues:
        stamp = format_timestamp(cue["start"])
        if video_id:
            link = f"https://www.youtube.com/watch?v={video_id}&t={int(cue['start'])}s"
            lines.append(f"- [{stamp}]({link}) {cue['text']}")
        else:
            lines.append(f"- [{stamp}] {cue['text']}")
    lines.append("")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Fetch YouTube captions (never the video) as a timestamped transcript."
    )
    parser.add_argument("source", help="YouTube video URL, or a local .vtt/.srt caption file")
    parser.add_argument("--out", default="./tube2repo-transcript",
                        help="Output directory (default: ./tube2repo-transcript)")
    args = parser.parse_args(argv)

    try:
        source_path = Path(args.source)
        if source_path.is_file():
            cues = parse_caption_file(source_path)
            if not cues:
                raise CaptionError(f"No readable cues found in {source_path}")
            metadata = {"title": source_path.stem, "url": None, "video_id": None,
                        "duration_seconds": cues[-1]["end"], "uploader": None}
        elif args.source.startswith(("http://", "https://")):
            metadata, cues = fetch_from_youtube(args.source)
        else:
            raise CaptionError(
                f"Source not found: {args.source!r}. Pass a YouTube URL or an existing .vtt/.srt file."
            )
    except CaptionError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except subprocess.TimeoutExpired:
        print("error: yt-dlp timed out. Check your connection and try again.", file=sys.stderr)
        return 1

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {"metadata": metadata, "cues": cues}
    (out_dir / "transcript.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (out_dir / "transcript.md").write_text(
        render_markdown(metadata, cues), encoding="utf-8"
    )
    print(f"Wrote {len(cues)} cues to {out_dir}/transcript.json and {out_dir}/transcript.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())

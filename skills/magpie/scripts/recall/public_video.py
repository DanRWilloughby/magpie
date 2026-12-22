"""Read one public YouTube watch page and its English caption track.

The public reader pins public destinations and refuses redirects. Only it
touches the network. The capture engine receives the VTT and metadata over
stdin, so no downloader, downloader config or browser session is involved.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

from connections import SLUG
from public_article import get, validate_url

ENGINE = Path(__file__).resolve().parents[1] / "capture/capture.py"
WATCH = "https://www.youtube.com/watch?v="
GAP = "No usable public English captions. Offer a saved transcript."


def canonical_url(url: str) -> str:
    """Convert only unambiguous item links. Never fetch a short link or playlist."""
    validate_url(url)
    parsed = urlsplit(url)
    host = parsed.netloc.lower()
    videos = parse_qs(parsed.query, keep_blank_values=True).get("v", [])
    video = ""
    if host == "youtu.be" and not videos:
        video = parsed.path.removeprefix("/")
    elif host in ("www.youtube.com", "m.youtube.com", "youtube.com"):
        if parsed.path == "/watch" and len(videos) == 1:
            video = videos[0]
        elif not videos and parsed.path.startswith(("/shorts/", "/embed/", "/live/")):
            video = parsed.path.split("/", 2)[2]
    if parsed.scheme != "https" or not re.fullmatch(r"[\w-]{11}", video, re.ASCII):
        raise ValueError("Choose a single public HTTPS YouTube video or offer a saved transcript.")
    return WATCH + video


def _player(html: str, video: str) -> tuple[dict[str, Any], list[Any]]:
    marker = re.search(r"\bytInitialPlayerResponse\s*=\s*", html)
    if not marker:
        raise ValueError(GAP)
    try:
        data, _ = json.JSONDecoder().raw_decode(html, marker.end())
        details = data["videoDetails"]
        tracks = data["captions"]["playerCaptionsTracklistRenderer"]["captionTracks"]
        if details["videoId"] != video or not isinstance(tracks, list):
            raise ValueError(GAP)
        return details, tracks
    except (KeyError, TypeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError(GAP) from exc


def _track(tracks: list[Any], video: str) -> tuple[str, str]:
    choices: list[tuple[str, str]] = []
    for track in tracks:
        if not isinstance(track, dict):
            continue
        lang, url = track.get("languageCode"), track.get("baseUrl")
        if (not isinstance(lang, str) or not re.fullmatch(r"en(?:-[A-Za-z0-9]+)*", lang)
                or not isinstance(url, str)):
            continue
        parsed = urlsplit(url)
        params = parse_qs(parsed.query, keep_blank_values=True)
        if (parsed.scheme != "https" or parsed.netloc != "www.youtube.com"
                or parsed.path != "/api/timedtext" or parsed.fragment
                or params.get("v") != [video] or params.get("lang") != [lang]
                or "tlang" in params or params.get("fmt", ["vtt"]) != ["vtt"]):
            raise ValueError("Caption destination or video differs from the approved item.")
        if track.get("kind") == "asr" or params.get("kind") == ["asr"]:
            origin = "automatic"
        elif not track.get("kind") and "kind" not in params and track.get("vssId") == "." + lang:
            origin = "manual"
        else:
            origin = "unknown"
        choices.append((url if "fmt" in params else url + "&fmt=vtt", origin))
    if not choices:
        raise ValueError(GAP)
    return min(choices, key=lambda item: ("manual", "automatic", "unknown").index(item[1]))


def capture(root: Path, url: str, slug: str) -> dict[str, Any]:
    url = canonical_url(url)
    raw = root.absolute() / "raw"
    dest = raw / slug
    if not SLUG.fullmatch(slug) or raw.is_symlink() or (raw.exists() and not raw.is_dir()):
        raise ValueError("Choose a new, unlinked video capture folder in the library.")
    for path in (dest, raw / f".{slug}.partial", root / f"notes/{slug}.md", root / f"rivals/{slug}.md"):
        if path.is_symlink() or path.exists():
            raise ValueError("This library name is already in use. Check for an existing capture.")
    video = url.removeprefix(WATCH)
    _, html = get(url, types=("text/html",))
    details, tracks = _player(html, video)
    track_url, origin = _track(tracks, video)
    try:
        _, vtt = get(track_url, types=("text/vtt", "text/plain", "application/octet-stream"))
    except ValueError as exc:
        raise ValueError(f"{GAP} {exc}") from exc
    if not vtt.startswith("WEBVTT"):
        raise ValueError(GAP)
    title = details.get("title")
    duration = str(details.get("lengthSeconds", ""))
    data = {"title": title if isinstance(title, str) and title.strip() else video,
            "duration": int(duration) if re.fullmatch("[0-9]{1,9}", duration) else 0,
            "channel": details.get("author"), "channel_id": details.get("channelId"),
            "origin": origin, "vtt": vtt}
    try:
        with tempfile.TemporaryDirectory(prefix="magpie-video-") as cwd:
            process = subprocess.run(
                [sys.executable, "-I", "-S", "-X", "utf8", str(ENGINE), url,
                 "--captions-stdin", "--transcript-only", "--no-whisper", "--json",
                 "--slug", slug, "--out", str(dest)],
                input=json.dumps(data), encoding="utf-8", capture_output=True, timeout=30,
                cwd=cwd, env={"HOME": cwd, "TMPDIR": cwd}, check=False)
        if process.returncode:
            raise ValueError("Could not save usable captions. Check the library or offer a saved transcript.")
        receipt = json.loads(process.stdout)
        transcript = receipt["transcript"]
        if (transcript["method"] != "captions" or transcript["chars"] <= 0
                or not (dest / "transcript.md").is_file()):
            raise ValueError(GAP)
        return {"path": f"raw/{slug}/transcript.md", "title": receipt["title"],
                "captured": date.today().isoformat(), "url": url, "captions": transcript["origin"]}
    except (OSError, subprocess.TimeoutExpired, KeyError, TypeError, json.JSONDecodeError) as exc:
        raise ValueError("Could not save the caption capture. Check the library.") from exc

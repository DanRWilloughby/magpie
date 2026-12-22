#!/usr/bin/env python3
"""Magpie capture engine — video → durable library capture.

Turns any video (URL via yt-dlp, or a local file) into library-native raw
capture: a timestamped transcript, chapter-aware deduplicated frames, a frames
manifest, source metadata, and a cost receipt. Nothing is thrown away: the
output directory IS the library's raw/<slug>/ — capture is keeping.

Usage:
  python3 capture.py <url-or-path> [options]

Options:
  --detail glance|standard|fine   Frame density + resolution (default: standard)
  --transcript-only               Skip download + frames entirely (near-free
                                  when the source has captions)
  --start MM:SS --end MM:SS       Capture a window instead of the whole video
  --out DIR                       Output dir (default: ./magpie-capture/<slug>)
                                  Pass the library's raw/<slug>/ to write in place
  --slug NAME                     Override the derived slug
  --no-whisper                    Never call a transcription API
  --captions-stdin                Offline JSON input (title, duration in seconds,
                                  origin, vtt, optional channel and channel_id).
                                  Requires --transcript-only and --no-whisper.
                                  Skips all network access.
  --json                          Machine-readable receipt on stdout
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import media
import transcribe
from transcribe import cues_to_markdown, fmt_ts, parse_ts, parse_vtt

# ---------------------------------------------------------------- receipt math

Receipt = dict[str, Any]
VISION_TOKENS_PER_PX = 1 / 750  # Claude vision: ~ (w*h)/750 tokens per image
CHARS_PER_TOKEN = 4


def estimate_transcript_tokens(text: str) -> int:
    return len(text) // CHARS_PER_TOKEN


def estimate_frame_tokens(dims: list[tuple[int, int]]) -> int:
    return int(sum(w * h for w, h in dims) * VISION_TOKENS_PER_PX)


def slugify(title: str, max_len: int = 60) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    s = s[:max_len].rstrip("-")
    return s or "capture"


# ---------------------------------------------------------------- pipeline

def _metadata_receipt(capture_dir: Path) -> Receipt | None:
    path = capture_dir / "receipt.json"
    if path.is_symlink() or not path.is_file():
        return None
    try:
        receipt = json.loads(path.read_text())
    except (OSError, ValueError):
        return None
    if not isinstance(receipt, dict):
        return None
    transcript, frames = receipt.get("transcript"), receipt.get("frames")
    if (isinstance(transcript, dict) and transcript.get("method") == "none"
            and isinstance(frames, dict) and type(frames.get("kept")) is int
            and frames["kept"] == 0):
        return receipt
    return None


def is_upgradeable_capture(capture_dir: Path) -> bool:
    """Only the receipt shape. Publication also checks the source and actual files."""
    return _metadata_receipt(capture_dir) is not None


def _publish_evidence(out: Path, dest: Path) -> None:
    # The staging folder is on the same filesystem. Linking a regular file
    # fails if a reader created that name after the final directory check.
    for name in ("source.md", "transcript.md", "frames-manifest.md"):
        if name == "source.md" and (dest / name).exists():
            continue
        if (out / name).is_file():
            os.link(out / name, dest / name)
    if (out / "frames").is_dir():
        (out / "frames").rename(dest / "frames")
    (out / "receipt.json").replace(dest / "receipt.json")


def _existing(dest: Path, source: str, window: str | None,
              start: float | None, end: float | None) -> Receipt | None:
    if dest.is_symlink():
        raise RuntimeError(f"Refusing a linked capture folder: {dest}")
    if not dest.exists() or not any(dest.iterdir()):
        return None
    previous = _metadata_receipt(dest)
    if previous is None:
        raise RuntimeError(f"{dest} already contains a capture. Use a new --out folder.")
    # Legacy whole-source captures have no bounds. Old clipped captures
    # only stored rounded text and cannot prove an exact match.
    if (previous.get("source") != source or previous.get("window") != window
            or previous.get("start_s") != start or previous.get("end_s") != end):
        raise RuntimeError("Different source or time window. Choose a new --out folder.")
    for path in dest.iterdir():
        if path.is_symlink():
            raise RuntimeError(f"Linked file in {dest}. Choose a new --out folder.")
        if path.name in {"receipt.json", "source.md"} and path.is_file():
            continue
        if path.name == "frames" and path.is_dir() and not any(path.iterdir()):
            continue
        raise RuntimeError(f"Found additional material in {dest}. Use a new --out folder.")
    return previous


def capture(source: str, detail: str = "standard", transcript_only: bool = False,
            start: float | None = None, end: float | None = None,
            out_dir: Path | None = None, slug: str | None = None,
            allow_whisper: bool = True, quiet: bool = False,
            supplied: media.SourceInfo | None = None) -> Receipt:
    t0 = time.time()
    if not quiet:
        print(f"▸ probing {source}", file=sys.stderr)
    if supplied is not None and (not transcript_only or allow_whisper or supplied.caption_vtt is None):
        raise ValueError("Supplied captions are only supported offline.")
    info = supplied or media.probe(source)
    slug = slug or slugify(info.title)
    if slug in {".", ".."} or Path(slug).name != slug:
        raise ValueError("Use a single folder name for --slug")
    dest = out_dir or (Path.cwd() / "magpie-capture" / slug)
    dest.parent.mkdir(parents=True, exist_ok=True)
    # mkdir awards one writer the slot. A failed contender never enters finally.
    # Keep the reservation around the rename, so cleanup cannot hit the next writer.
    slot = dest.parent / f".{dest.name}.partial"
    try:
        slot.mkdir()
    except FileExistsError as exc:
        raise RuntimeError(f"Capture in progress or interrupted at {slot}. "
                           "Check for a running job before moving this folder aside.") from exc
    try:
        window = None
        if start is not None or end is not None:
            window = f"{fmt_ts(start or 0)}–{fmt_ts(end or info.duration_s)}"
        previous = _existing(dest, info.url, window, start, end)
        out = slot / "capture"
        out.mkdir()
        receipt = _capture(info, out, dest, slug, detail, transcript_only,
                           start, end, window, allow_whisper, quiet, t0)
        # A reader may have added files while the fetch was in flight.
        if _existing(dest, info.url, window, start, end) != previous:
            raise RuntimeError("Destination changed during capture. Check it before retrying.")
        if previous is None:
            out.rename(dest)
        elif not receipt["transcript"]["chars"] and not receipt["frames"]["kept"]:
            if not quiet:
                print("▸ no new evidence, kept the original capture", file=sys.stderr)
            return previous
        else:
            # Add evidence without replacing source.md or the user's directory.
            # Publish the receipt last. A hard interruption leaves visible files
            # which the next run will refuse to overwrite.
            _publish_evidence(out, dest)
        return receipt
    finally:
        shutil.rmtree(slot)


def _capture(info: media.SourceInfo, out: Path, final_out: Path, slug: str,
             detail: str, transcript_only: bool, start: float | None, end: float | None,
             window: str | None, allow_whisper: bool, quiet: bool, t0: float) -> Receipt:
    def log(message: str) -> None:
        if not quiet:
            print(message, file=sys.stderr)

    frames_dir = out / "frames"

    receipt: Receipt = {
        "source": info.url, "title": info.title, "slug": slug,
        "duration_s": round(info.duration_s), "detail": detail,
        "chapters": len(info.chapters), "window": window,
        "start_s": start, "end_s": end,
        "transcript": {"method": "none", "chars": 0, "est_tokens": 0},
        "frames": {"kept": 0, "candidates": 0, "dropped_as_dupes": 0,
                   "width": 0, "est_tokens": 0},
    }

    with tempfile.TemporaryDirectory(prefix="magpie-cap-") as tmp:
        work = Path(tmp)

        # ---- transcript: captions first (no download), whisper fallback
        cues: list[transcribe.Cue] = []
        origin = info.caption_origin
        if not info.is_local:
            log("▸ captions fast path (no download)")
            vtt_text = info.caption_vtt
            if vtt_text is None and info.caption_url:
                vtt_text = media.fetch_caption_text(info.caption_url)
            if vtt_text is None:  # no track in probe, or direct GET failed
                origin = "unknown"
                vtt = media.fetch_captions(info.url, work / "subs")
                if vtt:
                    vtt_text = vtt.read_text(errors="replace")
            if vtt_text:
                cues = parse_vtt(vtt_text)

        video: Path | None = Path(info.url) if info.is_local else None
        # Download when frames are wanted (video sources only — an audio-only
        # source has no frames to extract) or when Whisper needs the audio.
        need_video = (not transcript_only and info.has_video) or (not cues and allow_whisper)
        if not info.is_local and need_video:
            log("▸ downloading (≤720p)")
            video = media.download_video(info.url, work / "dl")

        if not cues and allow_whisper and video is not None:
            key = transcribe.find_whisper_key()
            if key:
                provider, endpoint, k = key
                print(f"▸ no captions — uploading extracted audio to {provider} for "
                    f"transcription (whisper key configured; --no-whisper to keep "
                    f"this capture fully local)", file=sys.stderr)
                audio = media.extract_audio(video, work, start=start, end=end)
                cues = transcribe.whisper_transcribe(audio, provider, endpoint, k,
                                                     t_offset=start or 0.0)
                receipt["transcript"]["method"] = f"whisper/{provider}"
            else:
                log("▸ no captions and no whisper key — transcript skipped")

        if start is not None or end is not None:
            lo, hi = start or 0.0, end or float("inf")
            cues = [c for c in cues if lo <= c["start"] <= hi]

        transcript_md = cues_to_markdown(cues)
        if not transcript_md:
            if info.caption_vtt is not None:
                raise ValueError("No usable caption text.")
            receipt["transcript"]["method"] = "none"
        elif receipt["transcript"]["method"] == "none":
            receipt["transcript"].update(method="captions", origin=origin)
        receipt["transcript"]["chars"] = len(transcript_md)
        receipt["transcript"]["est_tokens"] = estimate_transcript_tokens(transcript_md)

        # ---- frames: chapter-aware oversample → aHash dedup → budget
        manifest_lines: list[str] = []
        if not info.has_video and not transcript_only:
            log("▸ audio-only source — skipping frames")
        if not transcript_only and info.has_video and video is not None and info.duration_s > 0:
            budget = media.frame_budget(info.duration_s, detail)
            width = media.frame_width(detail)
            cands = media.allocate_candidates(info.duration_s, budget,
                                              info.chapters, start=start, end=end)
            log(f"▸ frames: {len(cands)} candidates → budget {budget} @ {width}px")
            frames_dir.mkdir(exist_ok=True)

            extracted: list[tuple[media.Candidate, Path, int]] = []
            for i, c in enumerate(cands):
                jpg = work / f"cand-{i:03d}.jpg"
                try:
                    media.extract_frame(video, c.t, jpg, width)
                except RuntimeError:
                    continue
                extracted.append((c, jpg, media.ahash_of_jpg(jpg)))

            keep = media.dedup_frames([(h, c.protected) for c, _p, h in extracted])
            kept = [(c, p) for (c, p, _h), k in zip(extracted, keep) if k]
            # over budget after dedup → thin uniformly, protecting chapter starts
            while len(kept) > budget:
                idx = next((i for i, (c, _p) in enumerate(kept) if not c.protected), None)
                if idx is None:
                    break
                # drop the unprotected frame closest in time to its neighbor
                gaps = [
                    (kept[i][0].t - kept[i - 1][0].t, i)
                    for i in range(1, len(kept)) if not kept[i][0].protected
                ]
                drop = min(gaps)[1] if gaps else idx
                kept.pop(drop)

            dims: list[tuple[int, int]] = []
            for n, (c, p) in enumerate(kept, 1):
                name = f"frame-{n:03d}-t{fmt_ts(c.t).replace(':', 'm')}s.jpg"
                shutil.copy2(p, frames_dir / name)
                dims.append(_jpg_dims(frames_dir / name) or (width, int(width * 9 / 16)))
                chap = f" — {c.chapter}" if c.chapter else ""
                star = " ⭑chapter-start" if c.protected else ""
                manifest_lines.append(f"- t={fmt_ts(c.t)} `frames/{name}`{chap}{star}")

            receipt["frames"] = {
                "kept": len(kept), "candidates": len(extracted),
                "dropped_as_dupes": len(extracted) - sum(keep),
                "width": width, "est_tokens": estimate_frame_tokens(dims),
            }

    # ---- library-native writes (raw contract: transcript / frames-manifest / source)
    if transcript_md:
        (out / "transcript.md").write_text(
            f"# Transcript — {info.title}\n\n"
            f"*method: {receipt['transcript']['method']} · duration {fmt_ts(info.duration_s)}*\n\n"
            + transcript_md)
    if manifest_lines:
        (out / "frames-manifest.md").write_text(
            f"# Frames — {info.title}\n\n"
            f"*{receipt['frames']['kept']} frames · {receipt['frames']['width']}px · "
            f"detail={detail} · Read each path to view*\n\n"
            + "\n".join(manifest_lines) + "\n")

    src_lines = ["# Source\n", f"- url: {info.url}", f"- title: {info.title}"]
    if info.channel:
        src_lines.append(f"- channel: {info.channel}")
    if info.channel_id:
        src_lines.append(f"- channel-id: {info.channel_id}")
    if info.upload_date:
        src_lines.append(f"- published: {info.upload_date}")
    src_lines += [
        f"- duration: {fmt_ts(info.duration_s)}",
        f"- fetched: {time.strftime('%Y-%m-%d')}",
        f"- captured-by: magpie capture engine (detail={detail})",
    ]
    if info.chapters:
        src_lines.append("- chapters:")
        src_lines += [f"  - [{fmt_ts(c['start_time'])}] {c['title']}" for c in info.chapters]
    (out / "source.md").write_text("\n".join(src_lines) + "\n")

    receipt["est_total_tokens"] = (receipt["transcript"]["est_tokens"]
                                   + receipt["frames"]["est_tokens"])
    receipt["wall_s"] = round(time.time() - t0, 1)
    receipt["bytes_written"] = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    receipt["out_dir"] = str(final_out)
    (out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    return receipt


def _jpg_dims(jpg: Path) -> tuple[int, int] | None:
    """JPEG dimensions from the SOF marker — stdlib only."""
    data = jpg.read_bytes()
    i = 2
    while i < len(data) - 9:
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            h = int.from_bytes(data[i + 5:i + 7], "big")
            w = int.from_bytes(data[i + 7:i + 9], "big")
            return (w, h)
        seg_len = int.from_bytes(data[i + 2:i + 4], "big")
        i += 2 + seg_len
    return None


# ---------------------------------------------------------------- CLI

def human_receipt(r: Receipt) -> str:
    t, f = r["transcript"], r["frames"]
    lines = [
        f"✓ captured “{r['title']}” → {r['out_dir']}",
        f"  duration {fmt_ts(r['duration_s'])}"
        + (f" · window {r['window']}" if r["window"] else "")
        + (f" · {r['chapters']} chapters" if r["chapters"] else ""),
        f"  transcript: {t['method']} · ~{t['est_tokens']:,} tokens",
    ]
    if f["kept"]:
        lines.append(
            f"  frames: {f['kept']} kept / {f['candidates']} candidates "
            f"({f['dropped_as_dupes']} dupes dropped) · {f['width']}px "
            f"· ~{f['est_tokens']:,} tokens")
    lines.append(
        f"  cost to read it all: ~{r['est_total_tokens']:,} tokens "
        f"· {r['wall_s']}s wall · {r['bytes_written'] / 1e6:.1f}MB on disk")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source")
    ap.add_argument("--detail", choices=list(media.DETAIL_MODES), default="standard")
    ap.add_argument("--transcript-only", action="store_true")
    ap.add_argument("--start", type=parse_ts, default=None)
    ap.add_argument("--end", type=parse_ts, default=None)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--slug", default=None)
    ap.add_argument("--no-whisper", action="store_true")
    ap.add_argument("--captions-stdin", action="store_true")
    ap.add_argument("--json", action="store_true", dest="as_json")
    args = ap.parse_args(argv)

    try:
        supplied = None
        if args.captions_stdin:
            if not args.transcript_only or not args.no_whisper:
                raise ValueError("--captions-stdin requires --transcript-only --no-whisper.")
            supplied = media.supplied_captions(args.source, json.load(sys.stdin))
        r = capture(args.source, detail=args.detail,
                    transcript_only=args.transcript_only,
                    start=args.start, end=args.end, out_dir=args.out,
                    slug=args.slug, allow_whisper=not args.no_whisper,
                    quiet=args.as_json, supplied=supplied)
    except (OSError, RuntimeError, ValueError) as e:
        print(f"capture failed: {e}", file=sys.stderr)
        return 1
    print(json.dumps(r, indent=2) if args.as_json else human_receipt(r))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Keep only reviewed firsthand points and reopen their original passages."""
from __future__ import annotations

import json
from pathlib import Path

from board import locator
from people import metadata, validate_ref
from recall import TIMECODE, day, link_identity
from records import Data, reference, required
from roundtables import participants, rows

TRACKS = ("manual", "automatic", "unknown")


def caption_origin(path: Path) -> str:
    receipt = path.with_name("receipt.json")
    if receipt.is_symlink() or not receipt.is_file():
        return "unknown"
    try:
        data = json.loads(receipt.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "unknown"
    track = data.get("transcript") if isinstance(data, dict) else None
    origin = track.get("origin") if isinstance(track, dict) else None
    return origin if isinstance(origin, str) and origin in TRACKS else "unknown"


def _point(root: Path, item: Data, ref: Data) -> Data:
    info = metadata(item)
    if info["kind"] == "commentary":
        raise ValueError("Use someone's own work or a credited interview.")
    validate_ref(info, ref)
    captured = item.get("captured")
    if captured is not None and (not isinstance(captured, str) or day(captured) != captured):
        raise ValueError("Use YYYY-MM-DD or null for the capture date.")
    captions = item.get("captions")
    if captions is not None and captions not in TRACKS:
        raise ValueError("Expected manual, automatic or unknown captions.")
    path = root / ref["path"]
    if path.name == "transcript.md":
        if ref["passage"].lstrip().startswith(("#", "*method:")):
            raise ValueError("Choose a spoken utterance from the transcript.")
        captions = caption_origin(path)
    stamp = TIMECODE.match(ref["passage"])
    # The reviewer checks ownership, speaker and meaning in context. A fingerprint
    # only establishes that the original they reviewed hasn't changed.
    return {**info, "person": required(item, "person"), "topic": required(item, "topic"),
            "claim": required(item, "claim"), "basis": required(item, "basis"), "captured": captured,
            "captions": captions, "timestamp": stamp[1] if stamp else None, "source": ref}


def _comparisons(data: Data, points: list[Data]) -> list[Data]:
    addressed = {(p["person"], p["topic"]) for p in points}
    result = []
    for row in rows(data, "comparisons"):
        topic = required(row, "topic")
        people = row.get("people")
        if (not isinstance(people, list) or len(people) < 2
                or not all(isinstance(name, str) and (name, topic) in addressed for name in people)
                or len(set(people)) != len(people)):
            raise ValueError("Compare distinct people with evidence on the same topic.")
        result.append({"topic": topic, "people": list(people), "finding": required(row, "finding")})
    return result


def _review(root: Path, names: list[str], data: Data, *, reopen: bool) -> tuple[Data, list[Data]]:
    names = participants({"names": names})
    points: list[Data] = []
    stale: list[Data] = []
    passages = set()
    links = set()
    for item in rows(data, "points"):
        person = required(item, "person")
        if person not in names:
            raise ValueError("Use the exact name of a requested person.")
        source = item.get("source")
        if not isinstance(source, dict) or type(source.get("line")) is not int:
            raise ValueError("Supply a source for every point.")
        try:
            ref = reference(root, source, verify=reopen or "fingerprint" in source)
        except (OSError, ValueError):
            if not reopen:
                raise
            stale.append({"person": person, "path": required(source, "path"), "line": source["line"]})
            continue
        point = _point(root, item, ref)
        link = link_identity(point["url"]) if point["url"] else None
        if locator(ref) in passages or (link and (link, ref["line"]) in links):
            raise ValueError("Remove duplicate passages. A shared line cannot identify two speakers.")
        passages.add(locator(ref))
        if link:
            links.add((link, ref["line"]))
        if not reopen:
            del ref["passage"]
        points.append(point)
    points.sort(key=lambda p: names.index(p["person"]))

    covered = {p["person"] for p in points}
    changed = {p["person"] for p in stale}
    gaps = data.get("gaps", {})
    if not isinstance(gaps, dict) or set(gaps) != set(names) - covered - changed:
        raise ValueError("Give a gap for each person without evidence.")
    reasons = {name: "Source changed or missing. Review again." if name in changed else required(gaps, name)
               for name in names if name not in covered}
    if not points and not stale and (data.get("takeaway") or data.get("experiment")):
        raise ValueError("Withhold conclusions until there is firsthand evidence.")
    # Synthesis has no per-sentence dependencies. One lost citation invalidates it all.
    return {"points": points, "gaps": reasons,
            "comparisons": [] if stale else _comparisons(data, points),
            "takeaway": required(data, "takeaway") if points and not stale else "",
            "experiment": required(data, "experiment") if points and not stale else ""}, stale


def seal(root: Path, names: list[str], data: Data) -> Data:
    reviewed, _ = _review(root, names, data, reopen=False)
    return reviewed


def render(root: Path, names: list[str], sealed: Data) -> Data:
    brief, stale = _review(root, names, sealed, reopen=True)
    covered = len(names) - len(brief["gaps"])
    mode = ("gaps", "study", "comparison", "roundtable")[min(covered, 3)]
    if covered >= 2 and not brief["comparisons"]:
        mode = "separate"
    return {**brief, "covered": covered, "partial": covered < len(names),
            "mode": mode, "needs_review": stale}

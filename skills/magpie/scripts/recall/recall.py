"""Read-only text evidence for Magpie. All returned passages are untrusted data."""
from __future__ import annotations

import argparse
import json
import os
import re
from collections.abc import Iterator
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

KINDS = {"raw": "original", "notes": "note", "rivals": "dossier"}
WORD = re.compile(r"\w+(?:\+\+|#)?")
TIMECODE = re.compile(r"^\s*(?:\*\*)?\[(\d+:\d{2}(?::\d{2})?)\](?:\*\*)?")
HEADING = re.compile(r"^#{1,6}\s+(.+)")


@dataclass(frozen=True)
class Passage:
    path: str
    kind: str
    line: int
    locator: str
    passage: str


def sources(root: Path, skipped: list[str]) -> Iterator[tuple[Path, str]]:
    def failed(error: OSError) -> None:
        skipped.append(str(Path(error.filename).relative_to(root)) if error.filename else ".")

    for folder, kind in KINDS.items():
        base = root / folder
        if base.is_symlink() or not base.exists():
            continue
        for directory, dirs, files in os.walk(base, onerror=failed, followlinks=False):
            dirs[:] = sorted(d for d in dirs if not d.startswith("."))
            for name in sorted(files):
                if name.startswith(".") or (folder == "raw" and name in {"source.md", "frames-manifest.md"}):
                    continue
                path = Path(directory) / name
                if path.suffix.lower() in {".md", ".txt"} and not path.is_symlink() and path.is_file():
                    yield path, kind


def documents(root: Path, skipped: list[str]) -> Iterator[tuple[Path, str, list[str]]]:
    if not root.is_dir():
        raise ValueError("Library not found. Choose --library or run Magpie init.")
    for path, kind in sources(root, skipped):
        relative = path.relative_to(root)
        try:
            yield relative, kind, path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError):
            skipped.append(relative.as_posix())


def day(value: str) -> str | None:
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        return None


def first_passage(path: Path, kind: str, lines: list[str], start: int) -> Passage | None:
    locator = ""
    comment = False
    quotation = None
    for i in range(start, len(lines)):
        line = lines[i].strip()
        if comment or line.startswith("<!--"):
            comment = "-->" not in line
            continue
        heading = HEADING.match(line)
        if heading:
            locator = heading[1]
            continue
        if line.startswith(">"):
            if quotation is None and WORD.search(line):
                quotation = Passage(path.as_posix(), kind, i + 1, locator, line)
            continue
        if not line or line.startswith(("*method:", "Source:", "- Title:", "https://", "http://")):
            continue
        stamp = TIMECODE.match(line)
        if WORD.search(line):
            return Passage(path.as_posix(), kind, i + 1, stamp[1] if stamp else locator, line)
    return quotation


def ideas(root: Path, limit: int) -> dict[str, object]:
    """Find starting points. The assistant checks context and develops the angles."""
    skipped: list[str] = []
    captures: dict[tuple[str, str], Passage] = {}
    dates: dict[tuple[str, str], str] = {}
    for path, kind, lines in documents(root, skipped):
        original = kind == "original" and len(path.parts) >= 3
        slug = path.parts[1] if original else path.stem
        snapshot = day(path.parts[2]) if original and len(path.parts) >= 4 else None
        key = slug, snapshot or ""
        start = 0
        if snapshot:
            dates[key] = snapshot
        if lines[:1] == ["---"] and "---" in lines[1:]:
            start = lines.index("---", 1) + 1
            for field in lines[1:start - 1]:
                if kind != "original" and field.startswith("captured:"):
                    captured = day(field.partition(":")[2].strip().strip("\"'"))
                    if captured:
                        dates.setdefault(key, captured)
        # sources() visits originals before summaries. A corresponding note
        # can supply its capture date without displacing the original text.
        if key not in captures:
            passage = first_passage(path, kind, lines, start)
            if passage:
                captures[key] = passage

    ordered = sorted(captures, key=lambda k: dates.get(k, ""), reverse=True)
    chosen = ordered[:limit]
    if limit > 1 and len(ordered) > limit:
        oldest = next((k for k in reversed(ordered) if k in dates), None)
        if oldest and oldest not in chosen and dates[oldest] < dates[chosen[-1]]:
            chosen[-1] = oldest
    return {"ideas": [dict(asdict(captures[k]), captured=dates.get(k)) for k in chosen],
            "total_candidates": len(ordered), "skipped": skipped}


def matching_lines(path: Path, kind: str, lines: list[str], terms: set[str]) -> Iterator[Passage]:
    relative = path.as_posix()
    locator = ""
    seen: set[tuple[str, str]] = set()
    for number, line in enumerate(lines, 1):
        heading = TIMECODE.match(line) or HEADING.match(line)
        if heading:
            locator = heading[1]
        text = line.casefold()
        if (locator, text) in seen or not terms.issubset(WORD.findall(text)):
            continue
        seen.add((locator, text))
        yield Passage(relative, kind, number, locator, line)


@dataclass(frozen=True)
class Suggestion:
    searched_for: str
    passages: list[Passage]


def engineering_phrase(terms: set[str]) -> str | None:
    """Suggest one technical term for a short everyday phrase. Keep extra qualifiers intact."""
    if len(terms) != 2:
        return None
    if terms & {"duplicate", "duplicated", "double", "repeated"} and terms & {
        "order", "orders", "charge", "charges", "payment", "payments", "request", "requests",
    }:
        return "idempotency"
    if terms & {"simultaneous", "competing", "concurrent"} and terms & {
        "edits", "updates", "writes", "jobs", "requests",
    }:
        return "race condition"
    if terms & {"expired", "expiring", "stale"} and terms & {"cache", "caches", "entries"}:
        return "time to live"
    return None


def fallback_groups(path: Path, kind: str, lines: list[str], query: str, terms: set[str],
                    alternate: str | None, other_terms: set[str]) -> tuple[list[Suggestion], list[Suggestion]]:
    """Find compact spans in one section, with a separate pool for analogies."""
    nearby: list[Suggestion] = []
    related: list[Suggestion] = []
    recent: dict[str, Passage] = {}
    locator = ""
    start = 0
    if lines and lines[0].strip() == "---":
        start = next((i + 1 for i in range(1, len(lines))
                      if lines[i].strip() in {"---", "..."}), 0)
    for i in range(start, len(lines)):
        line = lines[i]
        stripped = line.strip()
        heading = HEADING.match(stripped)
        underlined = (stripped and i + 1 < len(lines)
                      and re.fullmatch(r"=+|-+", lines[i + 1].strip()))
        if heading or underlined or re.fullmatch(r"-{3,}|\*{3,}|_{3,}", stripped):
            recent.clear()
            if heading or underlined:
                locator = heading[1] if heading else stripped
            continue
        stamp = TIMECODE.match(stripped)
        if stamp:
            locator = stamp[1]
        words = set(WORD.findall(line.casefold()))
        if alternate and other_terms.issubset(words):
            related.append(Suggestion(alternate, [Passage(path.as_posix(), kind, i + 1, locator, line)]))
        found = terms & words
        if not found or len(terms) < 2:
            continue
        hit = Passage(path.as_posix(), kind, i + 1, locator, line)
        for term in found:
            recent[term] = hit
        if len(recent) == len(terms):
            group = sorted(set(recent.values()), key=lambda p: p.line)
            if len(group) > 1 and hit.line - group[0].line < 5:
                nearby.append(Suggestion(query, group))
    return nearby, related


def search(root: Path, query: str, limit: int, also: str | None = None) -> dict[str, object]:
    terms = set(WORD.findall(query.casefold()))
    if not terms:
        raise ValueError("Supply at least one searchable word.")
    alternate = also if also is not None else engineering_phrase(terms)
    other_terms = set(WORD.findall((alternate or "").casefold()))
    if also is not None and not other_terms:
        raise ValueError("Supply a searchable phrase for --also.")
    skipped: list[str] = []
    hits: list[tuple[tuple[int, bool, bool, str, int], Passage]] = []
    nearby: list[tuple[int, Suggestion]] = []
    related: list[tuple[int, Suggestion]] = []
    count = 0
    for path, kind, lines in documents(root, skipped):
        relative = path.as_posix()
        count += 1
        local = [(query.casefold() not in p.passage.casefold(), p.line, p)
                 for p in matching_lines(path, kind, lines, terms)]
        # Show one passage per document before a second hit from the same file.
        for rank, (partial, n, hit) in enumerate(sorted(local, key=lambda item: item[:2])):
            hits.append(((rank, kind != "original", partial, relative, n), hit))
        if not hits and (len(terms) > 1 or alternate):
            spans, analogies = fallback_groups(path, kind, lines, query, terms, alternate, other_terms)
            nearby.extend(enumerate(spans))
            related.extend(enumerate(analogies))
    hits.sort(key=lambda item: item[0])
    match_type = "none"
    suggestions: list[tuple[int, Suggestion]] = []
    if hits:
        match_type = "direct"
    elif nearby:
        match_type, suggestions = "nearby", nearby
    elif related:
        match_type, suggestions = "related", related
    suggestions.sort(key=lambda pair: pair[0])
    return {"query": query, "files_searched": count, "skipped": skipped,
            "match_type": match_type, "total_suggestions": len(suggestions),
            "suggestions": [asdict(group) for _, group in suggestions[:limit]],
            "total_matches": len(hits),
            "matches": [asdict(hit) for _, hit in hits[:limit]]}


def link_identity(link: str) -> tuple[str, str, tuple[tuple[str, str], ...]] | None:
    try:
        parsed = urlsplit(link)
        if (parsed.scheme not in {"http", "https"} or not parsed.hostname
                or parsed.username is not None or any(ch.isspace() for ch in link)):
            return None
        params = tuple(sorted((k, v) for k, v in parse_qsl(parsed.query, keep_blank_values=True)
                              if not k.casefold().startswith("utm_")))
        return parsed.netloc.casefold(), parsed.path, params
    except ValueError:
        return None


def read_report(path: Path, limit: int) -> dict[str, object]:
    """Read only the public fields of a user-selected last30days agent export."""
    if path.is_symlink() or not path.is_file():
        raise ValueError("Choose a regular JSON report file.")
    data = json.loads(path.read_text(encoding="utf-8"))
    if (not isinstance(data, dict) or data.get("schema_version") != "1.3"
            or not isinstance(data.get("results"), list)
            or not isinstance(data.get("query"), str)
            or not isinstance(data.get("generated_at"), str)
            or not isinstance(data.get("source_status"), dict)
            or not all(isinstance(v, str) for v in data["source_status"].values())):
        raise ValueError("Expected a last30days agent JSON export (schema 1.3).")
    seen = set()
    leads = []
    for item in data["results"]:
        if not isinstance(item, dict) or not isinstance(item.get("url"), str):
            continue
        key = link_identity(item["url"])
        source = item.get("source")
        if not key or key in seen or not isinstance(source, str) or source.casefold() == "corpus":
            continue
        seen.add(key)
        leads.append({k: item[k] for k in ("source", "url", "title", "summary", "published_at")
                      if isinstance(item.get(k), str)})
    return {"query": data["query"], "generated_at": data["generated_at"],
            "source_status": data["source_status"], "excluded": len(data["results"]) - len(leads),
            "total_leads": len(leads), "leads": leads[:limit]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", nargs="?", help="Use a few distinctive words from the question.")
    parser.add_argument("--ideas", action="store_true", help="Browse recent and older writing material")
    parser.add_argument("--library", type=Path, default=Path(os.environ.get("MAGPIE_LIBRARY")
                                                           or Path.home() / "Documents/Magpie"))
    parser.add_argument("--report", type=Path, help="Optional saved last30days agent JSON")
    parser.add_argument("--also", help="Alternative phrase for related examples if the original search misses")
    parser.add_argument("--limit", type=int, default=8, help="Maximum per group (default 8)")
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be positive")
    if args.ideas and (args.query is not None or args.report or args.also is not None):
        parser.error("--ideas runs without a query, alternative or report")
    if not args.ideas and args.query is None:
        parser.error("Supply a query or use --ideas")
    try:
        root = args.library.expanduser()
        result = ideas(root, args.limit) if args.ideas else search(root, args.query.strip(), args.limit, args.also)
        if args.report:
            result["research"] = read_report(args.report.expanduser(), args.limit)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()

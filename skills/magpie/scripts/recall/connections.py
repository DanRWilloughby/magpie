"""Compare a followed question with the current library. Only --save writes."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from recall import TIMECODE, WORD, day, documents, matching_lines

SLUG = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")
MARKER = "\n\n## Evidence record\n\n~~~json\n"
END = "\n~~~\n"


def digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


@dataclass(frozen=True)
class Record:
    question: str
    query: str
    saved_at: str
    answer: str
    sources: dict[str, str]
    citations: list[tuple[str, int, str]]


def history(folder: Path) -> list[Path]:
    if folder.is_symlink():
        raise ValueError("Refusing a linked topic.")
    if not folder.exists():
        return []
    entries = sorted(folder.glob("[0-9]*.md"))
    for number, file in enumerate(entries, 1):
        if file.name != f"{number:06}.md" or file.is_symlink() or not file.is_file():
            raise ValueError("Check missing or linked topic history.")
    return entries


def read_record(file: Path) -> Record:
    try:
        text = file.read_text(encoding="utf-8")
        body, marker, metadata = text.rpartition(MARKER)
        if not marker or not metadata.endswith(END):
            raise ValueError
        data = json.loads(metadata.removesuffix(END))
        question, query, saved = data["question"], data["query"], data["saved_at"]
        sources, citations = data["sources"], data["citations"]
        if (not all(isinstance(v, str) and v for v in (question, query, saved))
                or not isinstance(sources, dict) or not isinstance(citations, list)
                or not all(isinstance(v, str) for v in sources.values())
                or not all(p in sources and type(n) is int and isinstance(h, str)
                           for p, n, h in citations)):
            raise ValueError
        header = f"# {question}\n\nSaved {saved} · Learned from the library\n\n"
        if not body.startswith(header) or not body[len(header):].strip():
            raise ValueError
        return Record(question, query, saved, body[len(header):], sources, citations)
    except (ValueError, TypeError, KeyError) as exc:
        raise ValueError(f"Invalid topic history in {file.name}. Preserve it and check the file.") from exc


def list_topics(topics: Path, affected: str | None) -> list[str]:
    """For forget, check every saved answer but reveal only topic names."""
    if not topics.exists():
        return []
    names = []
    for folder in sorted(topics.iterdir()):
        if not SLUG.fullmatch(folder.name) or not folder.is_dir() or folder.is_symlink():
            continue
        versions = history(folder)
        if affected is None:
            if versions:
                names.append(folder.name)
            continue
        for file in versions:
            if any(p.startswith(f"raw/{affected}/") or p in
                   {f"notes/{affected}.md", f"rivals/{affected}.md"}
                   for p in read_record(file).sources):
                names.append(folder.name)
                break
    return names


def publish(folder: Path, number: int, record: Record) -> Path:
    data = asdict(record)
    answer = data.pop("answer")
    body = f"# {record.question}\n\nSaved {record.saved_at} · Learned from the library\n\n{answer}"
    return write_entry(folder, number, body + MARKER + json.dumps(data, indent=2) + END)


def write_entry(folder: Path, number: int, text: str) -> Path:
    if folder.is_symlink() or folder.parent.is_symlink():
        raise ValueError("Refusing linked history.")
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{number:06}.md"
    # Publish complete bytes without overwriting another client's answer.
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        stage = Path(tmp) / "entry"
        stage.write_text(text, encoding="utf-8")
        try:
            os.link(stage, target)
        except FileExistsError as exc:
            raise ValueError("Topic changed. Revisit before saving.") from exc
    return target


def compare(root: Path, topic: str, question: str, query: str, save: str | None,
            answer: str) -> dict[str, object]:
    if not SLUG.fullmatch(topic):
        raise ValueError("Use a short lowercase topic name with letters, digits and hyphens.")
    folder = root / "topics" / topic
    entries = history(folder)
    prior = read_record(entries[-1]) if entries else None
    if prior:
        if question or query:
            raise ValueError("Topic already exists. Revisit it or choose a different name.")
        question, query = prior.question, prior.query
    terms = set(WORD.findall(query.casefold()))
    if not question or not terms:
        raise ValueError("No saved topic. Follow with --question and --query first.")
    previous = {(path, fingerprint) for path, _, fingerprint in prior.citations} if prior else set()
    wording = {fingerprint for _, fingerprint in previous}
    old_sources = prior.sources if prior else {}
    unavailable = set(old_sources)
    skipped: list[str] = []
    sources: dict[str, str] = {}
    citations: list[tuple[str, int, str]] = []
    matches: list[dict[str, object]] = []
    for path, kind, lines in documents(root, skipped):
        name = path.as_posix()
        unavailable.discard(name)
        for passage in matching_lines(path, kind, lines, terms):
            if name not in sources:
                sources[name] = digest("\n".join(lines))
            line = TIMECODE.sub("", passage.passage)
            fingerprint = digest(" ".join(line.split()))
            if (name, fingerprint) in previous:
                status = "unchanged" if old_sources[name] == sources[name] else "context_changed"
            else:
                status = "repeat" if fingerprint in wording else "new"
            snapshot = day(path.parts[2]) if kind == "original" and len(path.parts) > 3 else None
            matches.append(dict(asdict(passage), status=status, snapshot_date=snapshot))
            citations.append((name, passage.line, fingerprint))
            wording.add(fingerprint)

    # Bind the displayed comparison to this question, history and evidence.
    state = [topic, question, query, len(entries), asdict(prior) if prior else None, sources, citations]
    token = digest(json.dumps(state, sort_keys=True))
    if save is not None:
        if save != token:
            raise ValueError("Evidence or history changed. Review the comparison again.")
        if skipped or unavailable:
            raise ValueError("Cannot save incomplete evidence. Check missing or unreadable sources.")
        if not citations:
            raise ValueError("Cannot save without matching evidence.")
        if not answer:
            raise ValueError("Supply a nonempty answer on standard input.")
        saved_at = datetime.now(timezone.utc).isoformat()  # noqa: UP017 - Python 3.9
        record = Record(question, query, saved_at, answer, sources, citations)
        target = publish(folder, len(entries) + 1, record)
        return {"saved": target.relative_to(root).as_posix()}

    current = {(path, fingerprint) for path, _, fingerprint in citations}
    return {"topic": topic, "question": question, "query": query, "version": len(entries),
            "previous_answer": prior.answer if prior and not unavailable else None,
            "previous_date": prior.saved_at if prior else None, "matches": matches,
            "no_longer_matched": len(previous - current), "missing_sources": len(unavailable),
            "skipped": skipped, "token": token}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("topic", nargs="?")
    mode.add_argument("--list", action="store_true")
    mode.add_argument("--affected", metavar="SLUG", help="List histories to quarantine with a source")
    parser.add_argument("--library", type=Path, default=Path(os.environ.get("MAGPIE_LIBRARY")
                                                            or Path.home() / "Documents/Magpie"))
    parser.add_argument("--question", default="")
    parser.add_argument("--query", default="")
    parser.add_argument("--save", metavar="TOKEN", help="Commit the preview with an answer from stdin")
    args = parser.parse_args()
    root = args.library.expanduser()
    topics = root / "topics"
    try:
        if not root.is_dir():
            raise ValueError("Library not found. Choose --library or run Magpie init.")
        if topics.is_symlink():
            raise ValueError("Refusing a linked topics directory.")
        if args.list or args.affected is not None:
            if args.save is not None or args.question or args.query:
                raise ValueError("List topics separately from a comparison.")
            print(json.dumps({"topics": list_topics(topics, args.affected)}))
        else:
            # A human may take time to finish the answer. Recheck the library afterwards.
            answer = sys.stdin.read().strip() if args.save is not None else ""
            print(json.dumps(compare(root, args.topic, args.question.strip(), args.query.strip(),
                                     args.save, answer), ensure_ascii=False))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

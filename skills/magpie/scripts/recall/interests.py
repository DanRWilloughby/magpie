"""Explain suggestions using only the learner's selected sources."""
from __future__ import annotations

import re
from collections import Counter, defaultdict

from connections import digest
from progress import normalize
from records import Data

TAG = re.compile(r"""^\s*tags?\s*:\s*\[?(.+?)\]?\s*$""", re.IGNORECASE)
TERM = re.compile(r"[^\W\d_][\w'-]{3,}", re.UNICODE)
_COMMON_TEXT = """
about above after again also always another before being below between both check choose could doing does
each example first from have here how into just keep learn lecture lesson like make more most must never
only other over read really repeat second should some source than that them then there these they this
time transcript user using want what when where which will with would your their every because need much
same still those work know been such that through order number video article notes tags saved captured
author from https http www title type date learn provenance learned about things think across take says
"""
COMMON = frozenset(_COMMON_TEXT.split())


def words(text: str) -> set[str]:
    return {t for t in TERM.findall(text.casefold()) if t not in COMMON}


def strings(data: Data, key: str) -> list[str]:
    values = data.get(key)
    if not isinstance(values, list) or any(not isinstance(s, str) or not s.strip() for s in values):
        raise ValueError(f"Choose a list of text values for {key}.")
    return list(dict.fromkeys(v.strip() for v in values))


def capture(path: str) -> str:
    pieces = path.split("/")
    return pieces[1] if pieces[0] == "raw" else pieces[-1].rsplit(".", 1)[0]


def subjects(lines: list[str]) -> dict[str, tuple[int, str]]:
    """Prefer explicit tags. For untagged originals require repeated terms or headings."""
    tags: dict[str, tuple[int, str]] = {}
    counts: Counter[str] = Counter()
    first: dict[str, int] = {}
    headings: set[str] = set()
    for index, text in enumerate(lines, 1):
        tag = TAG.match(text)
        if tag:
            for value in tag[1].split(","):
                name = normalize(value.strip(" \t'\"[]#"))
                if name:
                    tags[name] = (index, "tag")
            continue
        if not text.strip() or text.startswith(("http", "<!--", "source:", "author:")):
            continue
        terms = words(text)
        counts.update(terms)
        for term in terms:
            first.setdefault(term, index)
        if text.startswith("#"):
            headings.update(terms)
    if tags:
        return tags
    return {term: (first[term], "heading" if term in headings else "repeated")
            for term, count in counts.items() if term in headings or count >= 2}


def suggestions(prefs: Data, docs: dict[str, list[str]], skipped: list[str]) -> Data:
    by_topic: dict[str, list[Data]] = defaultdict(list)
    leads: list[Data] = []
    seen: set[str] = set()
    muted = set(prefs["muted"])
    for path in prefs["sources"]:
        lines = docs.get(path)
        if lines is None:
            if path not in skipped:
                skipped.append(path)
            continue
        fingerprint = digest("\n".join(lines))
        identity = digest(normalize(" ".join(lines)))
        if identity in seen:
            continue
        seen.add(identity)
        changed = fingerprint != prefs["baseline"].get(path)
        for subject, (number, reason) in subjects(lines).items():
            if subject not in muted and not any(capture(e["path"]) == capture(path) for e in by_topic[subject]):
                by_topic[subject].append({"path": path, "line": number, "why": reason, "changed": changed})
        for term in prefs["watch"]:
            if term in muted:
                continue
            for index, line in enumerate(lines, 1):
                if term in normalize(line):
                    leads.append({"subject": term, "path": path, "line": index, "changed": changed})
                    break
    interests = [{"subject": key, "evidence": items} for key, items in by_topic.items() if len(items) >= 2]
    interests.sort(key=lambda item: (-len(item["evidence"]), item["subject"]))
    leads.sort(key=lambda item: not item["changed"])
    return {"interests": interests, "leads": leads, "skipped": skipped,
            "selected": len(prefs["sources"]), "distinct_texts": len(seen)}

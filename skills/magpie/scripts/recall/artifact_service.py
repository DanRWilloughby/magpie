"""Project a validated brief into the exact record a recipient may read."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import TYPE_CHECKING, Protocol
from urllib.parse import urlsplit

from connections import digest
from public_article import validate_url
from records import Data, required

if TYPE_CHECKING:
    from learning import Learning


class BriefReader(Protocol):
    def show(self, slug: str) -> Data: ...


class Output(Protocol):
    root: Path

    def destination(self, output: Path) -> Path: ...
    def save(self, destination: Path, page: str) -> None: ...


def public_link(url: str | None) -> str | None:
    """Only plain article paths or single video links. No DNS or HTTP."""
    if not url:
        return None
    try:
        validate_url(url)
    except ValueError:
        return None
    parts = urlsplit(url)
    host = parts.hostname or ""
    # The article reader accepts public IPs. A shareable citation needs a name.
    if (not re.search(r"\.[a-z]{2,}$", host) or host.endswith((".lan", ".home", ".corp", ".arpa"))
            or "#" in url):
        return None
    if "?" in url:
        if (host in ("youtube.com", "www.youtube.com", "m.youtube.com")
                and parts.path == "/watch" and re.fullmatch(r"v=[a-zA-Z0-9_-]{11}", parts.query)):
            return url
        return None
    if (not re.fullmatch(r"[/a-zA-Z0-9._~-]*", parts.path)
            or re.search(r"/(?:\.{1,2}|token|auth|session|signature|access_token|share|shared)(?:/|$)",
                         parts.path, re.IGNORECASE)
            or (host in ("www.dropbox.com", "dropbox.com") and parts.path.startswith(("/s/", "/sh/", "/scl/")))
            or re.search(r"[a-zA-Z0-9_]{32,}", parts.path)):
        return None
    return url


def project(view: Data, title: str | None, links: bool, sample: bool,
            questions: list[str] | None = None) -> Data:
    brief = view.get("brief")
    if not brief:
        raise ValueError("Choose a Roundtable with a reviewed brief.")
    if brief["needs_review"]:
        raise ValueError("A source changed or disappeared. Please review the brief again.")
    if not brief["points"]:
        raise ValueError("A briefing needs firsthand evidence.")

    points = []
    for item in brief["points"]:
        point = {key: item[key] for key in ("person", "topic", "claim", "kind", "title", "date",
                                             "captured", "timestamp", "captions")}
        points.append({**point, "line": item["source"]["line"],
                       "url": public_link(item["url"]) if links else None})
    document: Data = {
        "title": required(view, "question") if title is None else required({"title": title}, "title"),
        "takeaway": brief["takeaway"], "experiment": brief["experiment"],
        "covered": brief["covered"], "total": len(view["names"]),
        "sample": sample, "mode": brief["mode"], "points": points,
        "comparisons": [{key: row[key] for key in ("topic", "people", "finding")}
                        for row in brief["comparisons"]],
    }
    if questions is not None:
        if len(questions) != len(points):
            raise ValueError("Supply one question per reviewed point in order.")
        document["questions"] = questions
    return document


class Artifacts:
    def __init__(self, reader: BriefReader, copies: Output):
        self.reader = reader
        self.copies = copies

    def run(self, slug: str, output: Path, *, title: str | None, links: bool,
            sample: bool, approval: str | None, questions: list[str] | None = None) -> Data:
        destination = self.copies.destination(output)
        view = self.reader.show(slug)
        document = project(view, title, links, sample, questions)
        from artifact_render import render

        page = render(document)
        # Bind the reopened revision (including source fingerprints), options,
        # exact presentation and destination. Never serialize the view into HTML.
        origin = None if sample else str(self.copies.root)
        token = digest(json.dumps([origin, slug, view, title, links, sample, document, str(destination),
                                   digest(page)], sort_keys=True))
        if approval is None:
            return {"document": document, "output": str(destination), "token": token}
        if approval != token:
            raise ValueError("Please preview again and approve this exact copy.")
        self.copies.save(destination, page)
        return {"saved": str(destination)}

    def keep(self, slug: str, name: str, learning: Learning, *, title: str | None,
             approval: str | None, questions: list[str]) -> Data:
        if learning.shelf.history("learning", name):
            raise ValueError("That goal already exists. Choose a new name.")
        view = self.reader.show(slug)
        document = project(view, title, False, False, questions)
        steps = [{"title": f"{point['person']} · {point['topic']}", "question": question,
                  "source": point["source"]} for point, question in zip(view["brief"]["points"], questions)]
        # Validate each reviewed fingerprint and strip the original passage, just as on save.
        goal = learning.plan({"title": document["title"], "purpose": document["experiment"], "steps": steps})
        preview = {"library": str(self.copies.root), "name": name, "goal": goal}
        token = digest(json.dumps(["keep", slug, view, preview], sort_keys=True))
        if approval is None:
            return {**preview, "token": token}
        if approval != token:
            raise ValueError("Please preview again and approve this exact goal.")
        return learning.run("goal", name, 0, goal)

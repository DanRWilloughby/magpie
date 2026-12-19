"""The only filesystem adapter for the learning desk. Uses Magpie's existing library."""
from __future__ import annotations

from pathlib import Path

from board import board
from connections import list_topics
from people import timeline
from recall import documents
from records import Data, append, entries, names, reference, required
from study import check_sources


class Shelf:
    def __init__(self, root: Path):
        self.root = root

    def names(self, area: str) -> list[str]:
        return names(self.root / area)

    def history(self, area: str, name: str) -> list[Data]:
        return entries(self.root / area, name)

    def save(self, area: str, name: str, version: int, data: Data) -> Data:
        return append(self.root / area, name, version, data)

    def cite(self, ref: object, *, verify: bool) -> Data:
        return reference(self.root, ref, verify=verify)

    def lesson(self, name: str) -> Data:
        rows = self.history("study", name)
        if not rows:
            raise ValueError("No saved lesson with that name.")
        check_sources(self.root, rows)
        latest = rows[-1]
        if latest["source"] == "conversation":
            raise ValueError("Select a saved passage before building a goal from a conversation.")
        return {"title": required(latest, "concept"), "question": required(latest, "next_question"),
                "source": latest["source"], "study": name, "study_version": len(rows)}

    def panel(self, people: list[str], question: str) -> Data:
        return board(self.root, question, "debate", people)

    def person(self, name: str) -> Data:
        return timeline(self.root, name)

    def topics(self) -> list[str]:
        folder = self.root / "topics"
        if folder.is_symlink():
            raise ValueError("Refusing linked topics.")
        return list_topics(folder, None)

    def texts(self, skipped: list[str]) -> list[tuple[str, str, list[str]]]:
        return [(p.as_posix(), kind, lines) for p, kind, lines in documents(self.root, skipped)]

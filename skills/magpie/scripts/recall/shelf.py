"""The only filesystem adapter for the learning desk. Uses Magpie's existing library."""
from __future__ import annotations

import json
from pathlib import Path

from board import perspectives
from connections import SLUG, list_topics
from people import timeline
from recall import sources
from records import Data, append, entries, names, reference, required
from study import check_sources


class Shelf:
    def __init__(self, root: Path):
        self.root = root

    def excerpt(self, slug: str, title: str, origin: str, text: str, day: str) -> Data:
        if not SLUG.fullmatch(slug):
            raise ValueError("Choose a short source name using lowercase letters, digits and hyphens.")
        raw, log = self.root / "raw", self.root / "log.md"
        if raw.is_symlink():
            raise ValueError("Refusing linked captures.")
        if log.is_symlink() or (log.exists() and not log.is_file()):
            raise ValueError("Check the library log before capturing.")
        for area in ("notes", "rivals"):
            if (self.root / area / f"{slug}.md").exists():
                raise ValueError("That source name already exists.")
        folder = raw / slug
        try:
            folder.mkdir(parents=True)
        except FileExistsError as exc:
            raise ValueError("This source already exists. Choose another name.") from exc
        meta = {"title": title, "origin": origin, "captured": day, "provenance": "learned"}
        with (folder / "source.md").open("x", encoding="utf-8") as out:
            out.write("# Saved excerpt\n\n" + json.dumps(meta, ensure_ascii=False) + "\n")
        with (folder / "excerpt.md").open("x", encoding="utf-8") as out:
            out.write(text)
        receipt: Data = {"source": self.cite({"path": f"raw/{slug}/excerpt.md", "line": 1}, verify=False)}
        try:
            with log.open("a", encoding="utf-8") as out:
                out.write(f"\n- {day} · saved excerpt · raw/{slug}/excerpt.md\n")
        except OSError:
            receipt["warning"] = "Saved the excerpt but could not append to log.md. Keep the original."
        return receipt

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
        return perspectives(self.root, question, "debate" if len(people) >= 3 else "study", people)

    def person(self, name: str) -> Data:
        return timeline(self.root, name)

    def topics(self) -> list[str]:
        folder = self.root / "topics"
        if folder.is_symlink():
            raise ValueError("Refusing linked topics.")
        return list_topics(folder, None)

    def catalog(self, skipped: list[str]) -> list[Data]:
        return [{"path": p.relative_to(self.root).as_posix(), "kind": kind} for p, kind in sources(self.root, skipped)]

    def texts(self, selected: set[str], skipped: list[str]) -> dict[str, list[str]]:
        result = {}
        for path, _ in sources(self.root, skipped):
            name = path.relative_to(self.root).as_posix()
            if name in selected:
                try:
                    result[name] = path.read_text(encoding="utf-8").splitlines()
                except (OSError, UnicodeError):
                    skipped.append(name)
        return result

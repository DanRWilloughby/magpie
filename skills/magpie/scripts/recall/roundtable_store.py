"""Adapt the shared library and public readers to Roundtable."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

from connections import SLUG
from people import timeline
from recall import search
from records import Data, append, entries, names, refers_to, required


class PublicReaders:
    def __init__(self, root: Path):
        self.root = root

    def leads(self, action: str, value: str) -> Data:
        if action == "report":
            from recall import read_report
            return read_report(Path(value), 8)
        from live import discover
        return discover(value, 8)

    def approved_url(self, reader: str, url: str) -> str:
        if reader == "video":
            from public_video import canonical_url
            return canonical_url(url)
        from public_article import validate_url
        try:
            validate_url(url)
        except ValueError as exc:
            raise ValueError("Choose a public HTTPS article URL.") from exc
        return url

    def capture(self, item: Data) -> Data:
        if item["reader"] == "video":
            import public_video
            return public_video.capture(self.root, item["url"], item["slug"])
        import public_article
        return public_article.capture(self.root, item["url"], item["slug"])


def metadata(folder: Path) -> dict[str, str]:
    file = folder / "source.md"
    if folder.parent.is_symlink() or folder.is_symlink() or file.is_symlink() or not file.is_file():
        return {}
    result: dict[str, str] = {}
    for line in file.read_text(encoding="utf-8").splitlines():
        if line.startswith("- ") and ": " in line:
            key, value = line[2:].split(": ", 1)
            result.setdefault(key, value.strip())
    return result


class Sessions:
    def __init__(self, root: Path):
        self.root = root
        self.area = root / "roundtables"

    def history(self, slug: str) -> list[Data]:
        return entries(self.area, slug)

    def slugs(self) -> list[str]:
        return names(self.area)

    def affected(self, source: str) -> list[str]:
        if not SLUG.fullmatch(source):
            raise ValueError("Choose the original capture slug.")
        return [slug for slug in self.slugs() if any(
            any(item["slug"] == source for item in record["items"])
            or any(refers_to(point["source"], source)
                   for point in record.get("sealed", {}).get("points", []))
            for record in self.history(slug))]

    def retire(self, slug: str, version: int) -> str:
        trash = self.root / ".trash"
        if trash.is_symlink() or not version or len(self.history(slug)) != version:
            raise ValueError("Check the session and quarantine folder.")
        trash.mkdir(exist_ok=True)
        dest = Path(tempfile.mkdtemp(dir=trash, prefix="roundtable-")) / "roundtables" / slug
        dest.parent.mkdir()
        (self.area / slug).rename(dest)
        return dest.relative_to(self.root).as_posix()

    def save(self, slug: str, version: int, state: Data) -> None:
        append(self.area, slug, version, state)

    def candidates(self, name: str) -> Data:
        matches = []
        for slug in names(self.root / "people"):
            profile = timeline(self.root, slug)
            if profile["name"] and " ".join(profile["name"].split()).casefold() == name.casefold():
                matches.append(profile)
        return {"person": name, "profiles": matches,
                "passages": search(self.root, name, 4)["matches"]}

    def review(self, names: list[str], data: Data) -> Data:
        from roundtable_evidence import seal
        saved = seal(self.root, names, data)
        for point in saved["points"]:
            path = point["source"]["path"]
            folder = self.root / Path(path).parent
            info = metadata(folder)
            if Path(path).name == "article.md":
                from public_article import verify_article
                verify_article(self.root / path, info)
            for field, key in (("url", "url"), ("captured", "fetched")):
                if info.get(key):
                    if point.get(field) and point[field] != info[key]:
                        raise ValueError("Use the URL and capture date of the cited original.")
                    point[field] = info[key]
        return saved

    def render(self, names: list[str], sealed: Data) -> Data:
        from roundtable_evidence import render
        return render(self.root, names, sealed)

    def existing(self, item: Data) -> Data | None:
        base = self.root / "raw"
        if base.is_symlink():
            raise ValueError("Refusing linked captures.")
        for folder in sorted(base.glob("*")):
            if not SLUG.fullmatch(folder.name):
                continue
            info = metadata(folder)
            if info.get("url") != item["url"]:
                continue
            article = item["reader"] == "article"
            body = folder / ("article.md" if article else "transcript.md")
            if body.is_symlink() or not body.is_file() or not body.read_text().strip():
                continue
            result: Data = {"slug": folder.name, "url": info["url"], "title": info.get("title", folder.name),
                            "path": body.relative_to(self.root).as_posix(),
                            "captured": info.get("fetched"), "reused": True}
            if article:
                from public_article import verify_article
                verify_article(body, info)
            else:
                from roundtable_evidence import caption_origin
                result["captions"] = caption_origin(body)
            return result
        return None

    def record(self, item: Data) -> None:
        """Finish an interrupted capture once, without copying the question to recall."""
        slug = required(item, "slug")
        notes = self.root / "notes"
        note = notes / (slug + ".md")
        index, log = self.root / "index.md", self.root / "log.md"
        if any(p.is_symlink() for p in (notes, note, index, log)):
            raise ValueError("Refusing linked library files.")
        if item.get("reused") and not slug.startswith("source-"):
            return
        title = " ".join(required(item, "title").split())
        day = item.get("captured") or "undated"
        kind = item["reader"]
        notes.mkdir(exist_ok=True)
        if not note.exists():
            with note.open("x", encoding="utf-8") as out:
                out.write(f"---\nsource: {json.dumps(item['url'])}\ncaptured: {day}\ntype: {kind}\n"
                          f"provenance: learned\ntags: [research]\n---\n# {title}\n\n"
                          f"## Lens: Research — {day}\n\nOriginal: {item['path']}\n"
                          "See the private roundtable for reviewed claims and gaps.\n")
        marker = f"[[notes/{slug}]]"
        text = index.read_text()
        if marker not in text:
            section = f"## {kind}s\n"
            if section not in text:
                text += "\n" + section
            index.write_text(text.replace(section, f"{section}\n- {marker} — {title}\n", 1))
        if marker not in log.read_text():
            with log.open("a", encoding="utf-8") as out:
                out.write(f"\n- {day} · research · {marker}\n")

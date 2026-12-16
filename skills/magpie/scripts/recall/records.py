"""Local Markdown records. Resolve references only against visible library text."""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from connections import SLUG, digest, history, write_entry
from recall import sources

Data = dict[str, Any]


def library(path: Path | None) -> Path:
    root = (path or Path(os.environ.get("MAGPIE_LIBRARY") or Path.home() / "Documents/Magpie")).expanduser()
    if not root.is_dir():
        raise ValueError("Library not found. Choose --library or run Magpie init.")
    return root


def required(data: Data, field: str) -> str:
    value = data.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Expected text for {field}.")
    return value.strip()


def reference(root: Path, ref: object, *, verify: bool = False) -> Data:
    if not isinstance(ref, dict) or type(ref.get("line")) is not int or ref["line"] <= 0:
        raise ValueError("Expected a source with a path and positive line number.")
    name = required(ref, "path")
    path = next((p for p, _ in sources(root, []) if p.relative_to(root).as_posix() == name), None)
    if path is None:
        raise ValueError("Missing or ineligible source.")
    lines = path.read_text(encoding="utf-8").splitlines()
    number = ref["line"]
    if number > len(lines) or not lines[number - 1].strip():
        raise ValueError("No text at that source line.")
    # Notes and dossiers grow by appending lenses and snapshots.
    scope = lines if name.startswith("raw/") else lines[:number]
    fingerprint = digest("\n".join(scope))
    if verify and ref.get("fingerprint") != fingerprint:
        raise ValueError("The source changed. Check it before reusing this record.")
    return {"path": name, "line": number, "fingerprint": fingerprint, "passage": lines[number - 1]}


def stored_reference(root: Path, ref: object) -> Data:
    result = reference(root, ref)
    del result["passage"]
    return result


def refers_to(ref: object, slug: str) -> bool:
    if not isinstance(ref, dict):
        return False
    name = required(ref, "path")
    return name.startswith(f"raw/{slug}/") or name in {f"notes/{slug}.md", f"rivals/{slug}.md"}


def names(area: Path) -> list[str]:
    if area.is_symlink():
        raise ValueError("Refusing linked history.")
    if not area.exists():
        return []
    return sorted(p.name for p in area.iterdir() if SLUG.fullmatch(p.name) and p.is_dir()
                  and not p.is_symlink() and history(p))


def entries(area: Path, slug: str) -> list[Data]:
    if not SLUG.fullmatch(slug):
        raise ValueError("Choose a short name with lowercase letters, digits and hyphens.")
    if area.is_symlink():
        raise ValueError("Refusing linked history.")
    result = []
    for file in history(area / slug):
        text = file.read_text(encoding="utf-8")
        _, marker, body = text.partition("\n~~~json\n")
        if not marker or not body.endswith("\n~~~\n"):
            raise ValueError("Invalid saved history. Preserve the original file.")
        value = json.loads(body.removesuffix("\n~~~\n"))
        if not isinstance(value, dict) or not isinstance(value.get("saved_at"), str):
            raise TypeError("Invalid saved record.")
        result.append(value)
    return result


def append(area: Path, slug: str, version: int, data: Data) -> Data:
    if len(entries(area, slug)) != version:
        raise ValueError("Stale version. Read the latest record first.")
    saved = datetime.now(timezone.utc).isoformat()  # noqa: UP017 - Python 3.9
    body = json.dumps(dict(data, saved_at=saved), ensure_ascii=False, indent=2)
    text = f"# {slug} · {area.name} {version + 1}\n\n~~~json\n{body}\n~~~\n"
    path = write_entry(area / slug, version + 1, text)
    return {"saved": path.relative_to(area.parent).as_posix(), "version": version + 1}

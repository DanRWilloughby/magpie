"""Create one new briefing outside the active library."""
from __future__ import annotations

from pathlib import Path


class Copies:
    def __init__(self, root: Path):
        self.root = root.resolve()

    def destination(self, output: Path) -> Path:
        if not output.is_absolute() or output.suffix.lower() != ".html":
            raise ValueError("Choose an absolute .html output path.")
        parent = output.parent.resolve(strict=True)
        if not parent.is_dir():
            raise ValueError("Choose an existing output folder.")
        # Compare directory identities too, for case-insensitive filesystems.
        if self.root.exists() and any(p.samefile(self.root) for p in (parent, *parent.parents)):
            raise ValueError("Save the copy outside your library.")
        target = parent / output.name
        if target.is_symlink() or target.exists():
            raise ValueError("Output already exists. Choose a new filename.")
        return target

    def save(self, destination: Path, page: str) -> None:
        # Only clean up if this call actually created the file.
        stream = destination.open("xb")
        try:
            with stream:
                stream.write(page.encode("utf-8"))
        except (OSError, UnicodeError):
            destination.unlink(missing_ok=True)
            raise

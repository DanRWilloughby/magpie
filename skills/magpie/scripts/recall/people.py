"""Build a person's timeline from explicitly selected local passages."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

from recall import link_identity
from records import (
    Data,
    append,
    entries,
    library,
    names,
    reference,
    refers_to,
    required,
    stored_reference,
)


def items(batch: Data) -> list[Data]:
    rows = batch.get("items")
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows):
        raise ValueError("Supply a nonempty list of items.")
    return rows


def metadata(item: Data) -> Data:
    kind = required(item, "kind")
    if kind not in ("own", "interview", "commentary"):
        raise ValueError("Choose own, interview or commentary.")
    published = item.get("date")
    if published is not None and (not isinstance(published, str)
                                  or date.fromisoformat(published).isoformat() != published):
        raise ValueError("Use YYYY-MM-DD or null for unknown dates.")
    url = item.get("url")
    if url is not None and (not isinstance(url, str) or not link_identity(url)):
        raise ValueError("Expected a web URL.")
    return {"title": required(item, "title"), "kind": kind, "date": published, "url": url}


def validate_ref(info: Data, ref: Data) -> None:
    if info["kind"] != "commentary" and not required(ref, "path").startswith("raw/"):
        raise ValueError("Use an original capture for firsthand evidence.")


def save(root: Path, slug: str, version: int, data: object) -> Data:
    if not isinstance(data, dict):
        raise TypeError("Supply a name and items.")
    name = required(data, "name")
    area = root / "people"
    prior = entries(area, slug)
    if version != len(prior):
        raise ValueError("Stale version. Read the latest timeline first.")
    if any(required(old, "name") != name for old in prior):
        raise ValueError("Use the existing name or choose a separate slug.")
    seen = {(i["source"]["path"], i["source"]["line"], i["source"]["fingerprint"])
            for batch in prior for i in items(batch)}
    batch_items = []
    for row in items(data):
        info = metadata(row)
        ref = stored_reference(root, row.get("source"))
        validate_ref(info, ref)
        key = ref["path"], ref["line"], ref["fingerprint"]
        if key in seen:
            raise ValueError("Remove duplicate passages and retry the batch.")
        seen.add(key)
        batch_items.append({**info, "source": ref})
    return append(area, slug, version, {"name": name, "items": batch_items})


def timeline(root: Path, slug: str) -> Data:
    batches = entries(root / "people", slug)
    firsthand: list[Data] = []
    commentary: list[Data] = []
    unavailable = []
    name = required(batches[0], "name") if batches else None
    for version, batch in enumerate(batches, 1):
        if required(batch, "name") != name:
            raise ValueError("Conflicting names in saved history.")
        for index, item in enumerate(items(batch), 1):
            identifier = f"{slug}:{version}.{index}"
            info = metadata(item)
            try:
                ref = reference(root, item.get("source"), verify=True)
                validate_ref(info, ref)
            except (OSError, ValueError):
                unavailable.append(identifier)
                continue
            group = commentary if info["kind"] == "commentary" else firsthand
            group.append({**info, **ref, "id": identifier, "saved_at": batch["saved_at"]})
    for group in (firsthand, commentary):
        group.sort(key=lambda row: (row["date"] is None, row["date"]))
    return {"slug": slug, "name": name, "version": len(batches), "firsthand": firsthand,
            "commentary": commentary, "unavailable": unavailable}


def execute(args: argparse.Namespace) -> Data:
    root = library(args.library)
    area = root / "people"
    if args.action == "list":
        people = []
        for slug in names(area):
            batches = entries(area, slug)
            people.append({"slug": slug, "name": required(batches[0], "name"), "version": len(batches)})
        return {"people": people}
    if args.action == "affected":
        return {"people": [s for s in names(area)
                           if any(refers_to(i["source"], args.slug) for b in entries(area, s) for i in items(b))]}
    if args.action == "save":
        return save(root, args.slug, args.version, json.load(sys.stdin))
    return timeline(root, args.slug)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["save", "show", "list", "affected"])
    parser.add_argument("slug", nargs="?")
    parser.add_argument("--version", type=int)
    parser.add_argument("--library", type=Path)
    args = parser.parse_args()
    if (args.action == "list") != (args.slug is None):
        parser.error("Supply a slug except for list.")
    if (args.action == "save") != (args.version is not None):
        parser.error("Provide --version only when saving.")
    try:
        print(json.dumps(execute(args), ensure_ascii=False))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

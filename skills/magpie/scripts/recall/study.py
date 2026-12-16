"""Opt-in review sessions. An ordinary lesson writes nothing."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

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


def check_sources(root: Path, attempts: list[Data]) -> None:
    for attempt in attempts:
        ref = attempt.get("source")
        if ref != "conversation":
            reference(root, ref, verify=True)


def save(root: Path, slug: str, version: int, old: list[Data], data: object) -> Data:
    if version != len(old):
        raise ValueError("Stale version. Review the latest question.")
    if not isinstance(data, dict):
        raise TypeError("Expected a JSON object.")
    fields = ("concept", "question", "prediction", "feedback", "next_question", "result")
    attempt: Data = {k: required(data, k) for k in fields}
    if attempt["result"] not in {"practice", "applied"}:
        raise ValueError("Choose practice or applied.")
    if old and (attempt["question"] != old[-1].get("next_question")
                or attempt["concept"] != old[-1].get("concept")):
        raise ValueError("Use the same concept and answer the pending question.")
    if any(attempt["next_question"].casefold() == required(a, "question").casefold()
           for a in [*old, attempt]):
        raise ValueError("Choose a different application question.")
    source = data.get("source")
    attempt["source"] = "conversation" if source == "conversation" else stored_reference(root, source)
    return append(root / "study", slug, version, attempt)


def execute(args: argparse.Namespace) -> Data:
    data = json.load(sys.stdin) if args.action == "save" else None
    root = library(args.library)
    area = root / "study"
    if args.action == "list":
        topics = []
        for name in names(area):
            attempts = entries(area, name)
            try:
                check_sources(root, attempts)
                result = required(attempts[-1], "result")
            except (ValueError, OSError):
                result = "unavailable"
            topics.append({"topic": name, "version": len(attempts), "result": result})
        return {"topics": sorted(topics, key=lambda item: item["result"] != "practice")}
    if args.action == "affected":
        return {"topics": [name for name in names(area)
                           if any(refers_to(a.get("source"), args.topic) for a in entries(area, name))]}
    attempts = entries(area, args.topic)
    check_sources(root, attempts)
    if args.action == "save":
        return save(root, args.topic, args.version, attempts, data)
    if not attempts:
        raise ValueError("No saved lesson with that name.")
    if args.action == "review":
        return {"topic": args.topic, "version": len(attempts),
                "question": required(attempts[-1], "next_question")}
    return {"topic": args.topic, "version": len(attempts), "attempts": attempts}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["save", "review", "history", "list", "affected"])
    parser.add_argument("topic", nargs="?")
    parser.add_argument("--version", type=int)
    parser.add_argument("--library", type=Path)
    args = parser.parse_args()
    if (args.action == "list") != (args.topic is None):
        parser.error("Supply a topic except for list.")
    if (args.action == "save") != (args.version is not None):
        parser.error("Provide --version only when saving.")
    try:
        print(json.dumps(execute(args), ensure_ascii=False))
    except (OSError, ValueError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

"""Run a real-source roundtable. Pass private payloads as JSON on stdin."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from records import library
from roundtable_store import PublicReaders, Sessions
from roundtables import Roundtable

INPUT = ("preview", "draft", "start", "approve", "brief", "recent", "report", "retry", "identify")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=(*INPUT, "show", "search", "capture", "list", "affected", "retire"))
    parser.add_argument("slug", nargs="?", default="")
    parser.add_argument("--version", type=int)
    parser.add_argument("--library", type=Path)
    args = parser.parse_args()
    try:
        root = library(args.library)
        service = Roundtable(Sessions(root), PublicReaders(root))
        data = json.load(sys.stdin) if args.action in INPUT else {}
        if not isinstance(data, dict):
            raise TypeError("Expected an object on stdin.")
        result = service.run(args.action, args.slug, args.version, data)
        print(json.dumps(result, ensure_ascii=False))
    except (ValueError, TypeError, OSError, KeyError, IndexError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

"""Opt in to one relevant saved passage during an active conversation."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

from decision_service import Decisions
from records import library
from shelf import Shelf

READ = ("status", "cues", "recent")
INPUT = ("preview", "enable", "pause", "offer", "reveal", "feedback", "pack", "issue")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("action", choices=READ + INPUT)
    parser.add_argument("--library", type=Path)
    args = parser.parse_args()
    try:
        body = json.load(sys.stdin) if args.action in INPUT else {}
        if not isinstance(body, dict):
            raise TypeError("Supply a JSON object.")
        root = library(args.library)
        pilot = Decisions(Shelf(root), root, date.today())
        print(json.dumps(pilot.run(args.action, body), ensure_ascii=False))
    except (OSError, TypeError, KeyError, IndexError, RuntimeError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

"""Opt in to one relevant saved passage during an active conversation."""
from __future__ import annotations

import argparse
import json
import re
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
    parser.add_argument("--id", help="Opaque offer identifier for offer or reveal only.")
    args = parser.parse_args()
    try:
        if args.id is not None:
            if args.action not in ("offer", "reveal") or not re.fullmatch("[a-f0-9]{20}", args.id):
                raise ValueError("Use --id only with an exact offer or reveal identifier.")
            body = {"id": args.id}
        else:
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

"""Work with selected lessons and goals in a local Magpie library."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

from learning import BODY, CHANGE, PROMPT, READ, Learning
from recall import read_report
from records import library
from shelf import Shelf


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=sorted(READ | CHANGE | PROMPT | {"visit"}))
    parser.add_argument("name", nargs="?", default="", help="Goal name or a source name for affected")
    parser.add_argument("--library", type=Path)
    parser.add_argument("--version", type=int, help="Expected version for a change or reveal")
    parser.add_argument("--context", help="Optional local words for a visit. Avoid sensitive details.")
    parser.add_argument("--report", type=Path, help="Optional saved report for discoveries only")
    args = parser.parse_args()
    if args.report and args.action != "discoveries":
        parser.error("Only discoveries accepts a saved report.")
    if args.context and args.action != "visit":
        parser.error("Only a visit accepts --context.")
    if (args.action in CHANGE | PROMPT) != (args.version is not None):
        parser.error("Specify --version for changes and question reviews only.")
    try:
        body = json.load(sys.stdin) if args.action in BODY else {}
        if not isinstance(body, dict):
            raise TypeError("Supply a JSON object.")
        service = Learning(Shelf(library(args.library)), date.today())
        if args.context:
            body["context"] = args.context
        result = service.run(args.action, args.name, args.version, body)
        if args.report:
            result["report"] = read_report(args.report, 20)
        print(json.dumps(result, ensure_ascii=False))
    except (OSError, ValueError, TypeError, KeyError, IndexError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

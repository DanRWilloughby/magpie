"""Preview a reviewed Roundtable, export an offline copy or keep a guide as a local goal."""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from datetime import date
from pathlib import Path

from artifact_service import Artifacts
from artifact_store import Copies
from learning import Learning
from records import library
from roundtable_store import Sessions
from roundtables import Briefs
from shelf import Shelf


def read_questions(sample: bool) -> list[str]:
    if sample:
        return [
            "A buyer paid but the receipt never arrived. What would you check before retrying the order?",
            "A second charge is impossible. Who should decide whether to try the order again, and why?",
            "More buyers finish checkout after one automatic retry. What else would you measure before launch?",
        ]
    body = json.load(sys.stdin)
    if not isinstance(body, dict) or set(body) != {"questions"} or not isinstance(body["questions"], list):
        raise ValueError("Supply a JSON object with only a questions list.")
    questions: list[str] = []
    for question in body["questions"]:
        if not isinstance(question, str) or not question.strip():
            raise ValueError("Each question must be non-empty text.")
        questions.append(question.strip())
    return questions


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("action", choices=("preview", "export", "keep"))
    parser.add_argument("slug", nargs="?")
    parser.add_argument("--sample", action="store_true")
    parser.add_argument("--library", type=Path)
    parser.add_argument("--guide", action="store_true", help="Read questions as JSON on stdin, except with --sample.")
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--output", type=Path)
    target.add_argument("--goal", metavar="NAME")
    parser.add_argument("--title")
    parser.add_argument("--links", action="store_true")
    parser.add_argument("--approve")
    args = parser.parse_args()
    if args.sample and (args.slug is not None or args.library is not None):
        parser.error("Use --sample without a slug or --library.")
    if not args.sample and not args.slug:
        parser.error("Choose a Roundtable slug or --sample.")
    if args.goal is not None and (not args.guide or args.sample or args.links):
        parser.error("Use --goal with --guide and a saved Roundtable, without --sample or --links.")
    if args.action != "preview" and (args.action == "keep") != (args.goal is not None):
        parser.error("Use keep with --goal or export with --output.")
    if (args.action != "preview") != (args.approve is not None):
        parser.error("Only export and keep require --approve with the preview token.")

    try:
        questions = read_questions(args.sample) if args.guide else None
        if args.sample:
            from sample import seed

            # The sample never requires an existing personal library.
            protected = Path(os.environ.get("MAGPIE_LIBRARY") or Path.home() / "Documents/Magpie")
            with tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                seed(root, date.today())
                service = Artifacts(Briefs(Sessions(root)), Copies(protected.expanduser()))
                result = service.run("lost-order", args.output, title=args.title, links=args.links,
                                     sample=True, approval=args.approve, questions=questions)
        else:
            root = library(args.library).resolve()
            service = Artifacts(Briefs(Sessions(root)), Copies(root))
            if args.goal is not None and questions is not None:
                result = service.keep(args.slug, args.goal, Learning(Shelf(root), date.today()),
                                      title=args.title, approval=args.approve, questions=questions)
            else:
                result = service.run(args.slug, args.output, title=args.title, links=args.links,
                                     sample=False, approval=args.approve, questions=questions)
        print(json.dumps(result, ensure_ascii=False))
    except (ValueError, TypeError, OSError, KeyError, IndexError, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

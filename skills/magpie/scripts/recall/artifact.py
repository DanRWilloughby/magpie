"""Preview or save a self-contained copy of one reviewed Roundtable."""
from __future__ import annotations

import argparse
import json
import os
import tempfile
from datetime import date
from pathlib import Path

from artifact_service import Artifacts
from artifact_store import Copies
from records import library
from roundtable_store import Sessions
from roundtables import Briefs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("action", choices=("preview", "export"))
    parser.add_argument("slug", nargs="?")
    parser.add_argument("--sample", action="store_true")
    parser.add_argument("--library", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--title")
    parser.add_argument("--links", action="store_true")
    parser.add_argument("--approve")
    args = parser.parse_args()
    if args.sample and (args.slug is not None or args.library is not None):
        parser.error("Use --sample without a slug or --library.")
    if not args.sample and not args.slug:
        parser.error("Choose a Roundtable slug or --sample.")
    if (args.action == "export") != (args.approve is not None):
        parser.error("Only export requires --approve with the preview token.")

    try:
        if args.sample:
            from sample import seed

            # The sample never requires an existing personal library.
            protected = Path(os.environ.get("MAGPIE_LIBRARY") or Path.home() / "Documents/Magpie")
            with tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                seed(root, date.today())
                service = Artifacts(Briefs(Sessions(root)), Copies(protected.expanduser()))
                result = service.run("lost-order", args.output, title=args.title, links=args.links,
                                     sample=True, approval=args.approve)
        else:
            root = library(args.library)
            service = Artifacts(Briefs(Sessions(root)), Copies(root))
            result = service.run(args.slug, args.output, title=args.title, links=args.links,
                                 sample=False, approval=args.approve)
        print(json.dumps(result, ensure_ascii=False))
    except (ValueError, TypeError, OSError, KeyError, IndexError, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

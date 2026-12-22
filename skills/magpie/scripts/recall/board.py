"""Prepare a read-only packet of firsthand evidence for one decision."""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from people import timeline
from records import Data, library


def locator(item: Data) -> tuple[str, int]:
    # Identical originals saved in two locations still describe one passage.
    return item["fingerprint"], item["line"]


def board(root: Path, question: str, mode: str, slugs: list[str]) -> Data:
    if not question.strip():
        raise ValueError("Supply a decision to discuss.")
    if len(slugs) < 3 or len(set(slugs)) != len(slugs):
        raise ValueError("Select at least three distinct people.")
    return perspectives(root, question, mode, slugs)


def perspectives(root: Path, question: str, mode: str, slugs: list[str]) -> Data:
    """A personal faculty can start with one mentor. Boardroom still requires three."""
    if not slugs or len(set(slugs)) != len(slugs):
        raise ValueError("Choose distinct people.")
    profiles = [timeline(root, slug) for slug in slugs]
    identities = [" ".join(p["name"].casefold().split()) for p in profiles if p["name"]]
    if len(set(identities)) != len(identities):
        raise ValueError("Choose distinct people. Disambiguate duplicate display names first.")

    owners = Counter(key for p in profiles for key in {locator(row) for row in p["firsthand"]})
    seats = []
    for profile in profiles:
        evidence = []
        ambiguous = []
        for row in profile["firsthand"]:
            if owners[locator(row)] > 1:
                ambiguous.append(row["id"])
            else:
                evidence.append(row)
        seats.append({"name": profile["name"], "slug": profile["slug"],
                      "status": "review" if evidence else "abstain", "firsthand": evidence,
                      "unavailable": profile["unavailable"], "ambiguous": ambiguous,
                      "commentary_excluded": len(profile["commentary"])})
    return {"question": question.strip(), "mode": mode, "seats": seats}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("people", nargs="+", help="Saved person slugs")
    parser.add_argument("--question", required=True)
    parser.add_argument("--mode", choices=["compare", "debate", "advice"], default="advice")
    parser.add_argument("--library", type=Path)
    args = parser.parse_args()
    try:
        result = board(library(args.library), args.question, args.mode, args.people)
        print(json.dumps(result, ensure_ascii=False))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

"""Explicit public discovery through a separately installed last30days engine."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from recall import read_report


def discover(query: str, limit: int) -> dict[str, object]:
    if not query.strip() or not query.isprintable() or limit < 1:
        raise ValueError("Supply one public query and a positive limit.")
    candidates = [Path.home() / client / "skills/last30days/scripts/last30days.py"
                  for client in (".agents", ".claude")]
    engine = next((p for p in candidates if p.is_file()), None)
    if engine is None:
        raise ValueError("Please install last30days separately or choose a saved report.")
    with TemporaryDirectory() as temp:
        work = Path(temp).resolve()
        # No inherited API credentials, user configuration, helpers or browser sessions.
        env = {"HOME": str(work), "PATH": str(work), "XDG_CONFIG_HOME": str(work),
               "LAST30DAYS_CONFIG_DIR": str(work), "LAST30DAYS_SKIP_KEYCHAIN": "1",
               "LAST30DAYS_TRUST_PROJECT_CONFIG": "0"}
        command = [sys.executable, "-B", str(engine), "--quick", "--search=hackernews,github",
                   "--emit=json", "--json-profile=agent", "--no-browser-cookies",
                   "--no-verify-freshness", "--", query]
        report = work / "report.json"
        try:
            with report.open("wb") as output:
                subprocess.run(command, env=env, cwd=work, timeout=120, check=True,
                               stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.DEVNULL)
        except (OSError, subprocess.SubprocessError):
            raise ValueError("Public search unavailable. Check Python 3.12+ for last30days v3 "
                             "or try local recall or a saved report.") from None
        try:
            return read_report(report, limit)
        except (OSError, ValueError):
            raise ValueError("Unreadable discovery report. Try local recall or a saved report.") from None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", help="Only the public words explicitly selected for search")
    parser.add_argument("--limit", type=int, default=8)
    args = parser.parse_args()
    try:
        print(json.dumps(discover(args.query, args.limit), ensure_ascii=False))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

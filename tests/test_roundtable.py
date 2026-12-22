"""A new learner may start with just names. Every finding has a real passage."""
from __future__ import annotations

import json
import os
import sys
from typing import Any
from unittest.mock import patch

from test_board import snapshot
from test_learning import SCRIPTS, LibraryCase

sys.path.insert(0, str(SCRIPTS))


def study() -> dict[str, Any]:
    return {"points": [{"person": "Kit", "topic": "Retry", "claim": "Reuse the key.",
                        "basis": "Kit's authored workshop", "kind": "own", "title": "Workshop",
                        "date": None, "url": None, "captured": None,
                        "source": {"path": "raw/talk/transcript.md", "line": 2}}],
            "gaps": {"River": "No relevant passage."},
            "takeaway": "Save the key before sending.", "experiment": "Replay one request."}


class RoundtableTests(LibraryCase):
    def setUp(self) -> None:
        super().setUp()
        self.plan: dict[str, Any] = {"question": "Private marker: retry?", "names": ["Kit", "River"]}

    def table(self, action: str, version: int | None = None, data: object = None,
              error: str = "") -> dict[str, Any]:
        args = [] if version is None else ["--version", str(version)]
        return self.cli("roundtable", action, "retry", *args, data=data, error=error)

    def test_local_preview_and_draft_leave_no_trace(self) -> None:
        before = snapshot(self.root)
        preview = self.table("preview", data=self.plan)
        self.assertEqual(preview["names"], ["Kit", "River"])
        self.assertEqual(preview["items"], [])
        draft = self.table("draft", data={**self.plan, **study()})
        self.assertEqual(draft["brief"]["mode"], "study")
        self.assertEqual(snapshot(self.root), before)

    def test_approved_host_query_is_the_only_public_payload(self) -> None:
        self.plan["queries"] = [{"person": "Kit", "query": "Kit retry workshop"}]
        self.table("start", 0, self.plan)
        result = self.table("search", 1)
        self.assertEqual(result, {"query": "Kit retry workshop", "person": "Kit", "version": 2})
        self.table("search", 2, error="No pending")
        self.table("approve", 1, {}, error="Stale")
        self.assertFalse((self.root / "people").exists())

    def test_only_firsthand_capture_survives_reopen(self) -> None:
        self.table("start", 0, self.plan)
        result = self.table("brief", 1, study())
        self.assertEqual(result["brief"]["covered"], 1)
        self.source.write_text("Replaced.")
        result = self.table("show")
        self.assertEqual(result["brief"]["covered"], 0)
        self.assertNotIn("Save the key", str(result))
        self.assertNotIn("Reuse the key", str(result))

    def test_adding_a_guest_preserves_earlier_sources_and_marks_the_gap(self) -> None:
        self.table("start", 0, self.plan)
        self.table("brief", 1, study())
        result = self.table("approve", 2, {"add": ["Lee"]})
        self.assertEqual(result["brief"]["covered"], 1)
        self.assertIn("Lee", result["brief"]["gaps"])
        self.table("approve", 3, {"add": ["kit"]}, error="distinct")

    def test_invalid_scopes_write_nothing(self) -> None:
        cases: list[tuple[dict[str, Any], str]] = [
            ({"names": ["Kit", " kit "]}, "distinct"),
            ({"items": [{"person": "Kit", "url": "https://127.0.0.1/"}]}, "public"),
            ({"items": [{"person": "Sage", "url": "https://example.org/"}]}, "participant"),
            ({"queries": [{"person": "Kit", "query": "Private marker: retry?"}]}, "private"),
            ({"items": [{"person": "Kit", "url": f"https://example.org/{i}"} for i in range(3)]},
             "limit"),
        ]
        for change, msg in cases:
            with self.subTest(change=change):
                self.table("start", 0, {**self.plan, **change}, error=msg)
        self.assertFalse((self.root / "roundtables").exists())

    def test_recent_discovery_is_opt_in_and_cannot_erase_a_brief(self) -> None:
        with patch.dict(os.environ, HOME=str(self.root.parent)):
            engine = self.root.parent / ".agents/skills/last30days/scripts/last30days.py"
            engine.parent.mkdir(parents=True)
            sentry = self.root.parent / "called"
            engine.write_text(f"open({str(sentry)!r}, 'w').close(); print('{{}}')")
            self.table("start", 0, self.plan)
            saved = self.table("brief", 1, study())
            self.assertFalse(sentry.exists())
            request = {"query": "Kit workshop"}
            bad = self.table("recent", 2, request)
            self.assertTrue(sentry.exists())
            self.assertEqual(bad["recent"][-1]["status"], "unavailable")
            engine.unlink()
            result = self.table("recent", bad["version"], request)
            self.assertEqual(result["recent"][-1]["status"], "unavailable")
            self.assertEqual(self.table("show")["brief"], saved["brief"])

    def test_recent_report_is_a_lead_until_separately_approved(self) -> None:
        url = "https://example.org/article"
        report = self.root.parent / "leads.json"
        report.write_text(json.dumps({"schema_version": "1.3", "generated_at": "today",
            "query": "Kit workshop", "source_status": {"github": "ok"},
            "results": [{"url": url, "source": "github", "summary": "Invented opinion"},
                        {"url": url + "?utm_source=x", "source": "github"}]}))
        self.table("start", 0, self.plan)
        result = self.table("report", 1, {"path": str(report)})
        self.assertEqual(len(result["recent"][0]["leads"]), 1)
        self.assertNotIn("Invented opinion", str(result))
        self.assertNotIn("brief", result)
        self.assertEqual(result["items"], [])
        item = {"url": url, "person": "Kit", "origin": "recent"}
        approved = self.table("approve", result["version"], {"items": [item]})
        self.assertEqual(approved["items"][0]["status"], "pending")

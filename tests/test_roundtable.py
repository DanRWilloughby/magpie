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

    def test_a_query_cannot_echo_the_whole_question_with_punctuation_removed(self) -> None:
        for action in ["preview", "recent"]:
            query = "Kit   private marker retry"
            if action == "preview":
                self.table(action, data={**self.plan, "queries": [{"person": "Kit", "query": query}]},
                           error="private")
            else:
                self.table("start", 0, self.plan)
                self.table(action, 1, {"query": query}, error="private")

    def test_transcript_heading_cannot_support_a_position(self) -> None:
        data = study()
        data["points"][0]["source"]["line"] = 1
        self.table("draft", data={**self.plan, **data}, error="utterance")

    def test_changed_article_cannot_be_recaptured_or_reviewed_as_fresh(self) -> None:
        url = "https://example.org/post"
        start = self.table("start", 0, {**self.plan, "items": [{"person": "Kit", "url": url}]})
        folder = self.root / "raw" / start["items"][0]["slug"]
        folder.mkdir()
        (folder / "article.md").write_text("Edited")
        (folder / "source.md").write_text(f"- url: {url}\n- title: Post\n- sha256: bad\n")
        result = self.table("capture", 1)
        self.assertEqual(result["items"][0]["status"], "failed")
        data = study()
        data["points"][0]["source"] = {"path": f"raw/{folder.name}/article.md", "line": 1}
        self.table("brief", result["version"], data, error="changed")

    def test_desk_rechecks_passages_and_exposes_only_read_actions(self) -> None:
        from datetime import date

        from desk import Desk
        address = "http://127.0.0.1:12345"
        desk = Desk(self.root, address, sample=False)
        headers = {"Origin": address, "Host": desk.host, "X-Magpie": desk.key,
                   "Content-Type": "application/json"}

        def read(action: str, expected: int = 200) -> dict[str, Any]:
            packet = json.dumps({"action": action, "name": "retry"}).encode()
            status, _, raw = desk.route("POST", "/api", headers, packet, date.today())
            self.assertEqual(status, expected, raw[:120])
            value: dict[str, Any] = json.loads(raw)
            return value

        self.assertEqual(read("roundtables")["roundtables"], [])
        self.table("start", 0, self.plan)
        self.table("brief", 1, study())
        before = snapshot(self.root)
        self.assertEqual(read("roundtables")["roundtables"][0]["slug"], "retry")
        self.assertEqual(read("roundtable")["brief"]["covered"], 1)
        for action in ("recent", "capture", "retire", "roundtable-retire"):
            read(action, 400)
        self.assertEqual(snapshot(self.root), before)
        self.source.unlink()
        self.assertNotIn("Reuse the key", str(read("roundtable")))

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

    def test_affected_includes_earlier_revisions_and_retiring_preserves_original(self) -> None:
        self.table("start", 0, self.plan)
        self.table("brief", 1, study())
        self.table("brief", 2, {"points": [], "gaps": {"Kit": "Missing", "River": "Missing"}})
        self.assertEqual(self.cli("roundtable", "affected", "talk")["roundtables"], ["retry"])
        self.table("retire", 1, error="Stale")
        self.table("retire", 3)
        self.assertTrue(self.source.is_file())
        self.assertTrue(list((self.root / ".trash").rglob("000003.md")))
        self.assertEqual(self.cli("roundtable", "list")["roundtables"], [])

    def test_interrupted_capture_reconciles_without_reopening_network(self) -> None:
        from roundtable_store import Sessions
        library = Sessions(self.root)
        item = {"person": "Kit", "url": "https://example.org/post"}
        first = self.table("start", 0, {**self.plan, "items": [item]})
        slug = first["items"][0]["slug"]
        state = library.history("retry")[-1]
        state["items"][0]["status"] = "started"
        library.save("retry", 1, state)
        (self.root / "index.md").write_text("## articles\n")
        (self.root / "log.md").write_text("")
        raw = self.root / "raw" / slug
        raw.mkdir()
        (raw / "article.md").write_text("A source.")
        (raw / "source.md").write_text("- url: https://example.org/post\n- title: My workshop\n")
        recovered = self.table("capture", 2)
        self.assertEqual(recovered["items"][0]["status"], "captured")
        self.table("capture", recovered["version"])
        self.assertEqual((self.root / "log.md").read_text().count(slug), 1)
        self.assertEqual(len(list(self.root.glob("raw/source-*"))), 1)
        self.assertEqual(self.cli("roundtable", "affected", slug)["roundtables"], ["retry"])

    def test_retry_needs_a_new_attempt_and_identity_resolution_is_explicit(self) -> None:
        from roundtable_store import Sessions
        library = Sessions(self.root)
        item = {"person": "Kit", "url": "https://example.org/post"}
        self.table("start", 0, {**self.plan, "limit": 1, "items": [item]})
        state = library.history("retry")[-1]
        state["items"][0].update(status="started")
        library.save("retry", 1, state)
        interrupted = self.table("capture", 2)
        self.assertEqual(interrupted["items"][0]["status"], "failed")
        self.table("retry", 3, {"url": item["url"]}, error="limit")
        retry = self.table("retry", 3, {"url": item["url"], "limit": 2})
        self.assertEqual(retry["items"][0]["status"], "pending")
        resolved = self.table("identify", 4, {"person": "Kit", "name": "Kit Guest"})
        self.assertEqual(resolved["items"][0]["person"], "Kit Guest")

"""Check-in eligibility, portable questions and selected-source discovery."""
from __future__ import annotations

import json
import shutil
from typing import Any

from test_goals import QUESTION, REF, GoalCase
from test_learning import SCRIPTS


class CheckinTests(GoalCase):
    def enable(self, **extra: Any) -> None:
        self.session().run("settings", "", 0, {"visits": True, **extra})

    def test_opt_in_and_daily_limit_across_both_assistants(self) -> None:
        self.goal()
        request = {"host": "duet"}
        self.assertFalse(self.session().run("preferences")["visits"])
        self.assertIsNone(self.session().run("prepare", data=request)["brief"])
        self.assertFalse((self.root / "preferences").exists())
        self.enable()
        preview = self.session().run("prepare", data=request)
        self.assertEqual(preview["brief"]["question"], QUESTION)
        self.assertEqual(preview["brief"]["for"], "duet")
        self.assertEqual(preview["brief"]["on"], "2026-12-19")
        saved = self.session().run("issue", "", 1, {**request, "preview": preview["brief"]})
        self.assertEqual(saved["brief"], preview["brief"])
        self.assertIsNone(self.session().run("prepare", data={"host": "grok-bot"})["brief"])
        self.assertIsNone(self.session().run("visit")["brief"])
        self.assertEqual(self.session().run("preferences")["version"], 2)
        with self.assertRaisesRegex(ValueError, "version"):
            self.session().run("issue", "", 1, {**request, "preview": preview["brief"]})

    def test_remote_packet_is_one_question_and_answer_needs_local_confirm(self) -> None:
        self.goal(title="Private payroll", purpose="Don't include me")
        self.attempt(1, 0)
        self.enable()
        for host in ("duet", "grok-bot"):
            plan = self.session().run("prepare", data={"host": host, "in_days": 1})
            payload = json.dumps(plan["brief"])
            self.assertIn("parcel", payload)
            for private in ("Don't include", "Private payroll", "check first", "transcript.md", "same key",
                            "orders", "raw/", "independent", "Lost confirmation"):
                self.assertNotIn(private, payload)
        intent = {"host": "grok-bot", "in_days": 1, "preview": plan["brief"]}
        self.session().run("issue", "", 1, intent)
        reply = {"id": plan["brief"]["id"], "prediction": "Try the first receipt."}
        with self.assertRaisesRegex(ValueError, "today"):
            self.session().run("reply", data=reply)
        tomorrow = self.session(1)
        local = tomorrow.run("reply", data={**reply, "role": "admin", "result": "independent"})
        self.assertEqual((local["prediction"], local["goal"]), ("Try the first receipt.", "orders"))
        self.assertNotIn("result", local)
        self.assertNotIn("same key", json.dumps(local))
        self.assertEqual(tomorrow.run("show", "orders")["version"], 2)
        tomorrow.run("attempt", "orders", 2, {**local, "result": "help", "next_question": "Can a refund repeat?"})
        with self.assertRaisesRegex(ValueError, "changed"):
            tomorrow.run("reply", data=reply)
        with self.assertRaisesRegex(ValueError, "today"):
            self.session(2).run("reply", data=reply)

    def test_disabled_stale_or_unapproved_question_cannot_be_issued(self) -> None:
        self.goal()
        self.enable()
        app = self.session()
        one = app.run("prepare", data={"host": "duet"})["brief"]
        with self.assertRaisesRegex(ValueError, "preview"):
            app.run("issue", "", 1, {"host": "duet", "preview": {**one, "question": "Something else?"}})
        with self.assertRaisesRegex(ValueError, "host"):
            app.run("prepare", data={"host": "other"})
        with self.assertRaisesRegex(ValueError, "days"):
            app.run("prepare", data={"host": "duet", "in_days": -1})
        app.run("snooze", "orders", 1, {"days": 2})
        self.assertIsNone(app.run("prepare", data={"host": "duet"})["brief"])
        self.assertIsNotNone(self.session(2).run("prepare", data={"host": "duet"})["brief"])
        app.run("settings", "", 1, {"visits": False})
        self.assertIsNone(self.session(2).run("prepare", data={"host": "duet"})["brief"])

    def test_interrupted_project_uses_a_matching_due_goal_or_stays_quiet(self) -> None:
        self.goal()
        self.enable()
        app = self.session()
        self.assertIsNone(app.run("prepare", data={"host": "local", "context": "tuning a piano"})["brief"])
        self.assertEqual(app.run("preferences")["version"], 1)
        result = app.run("visit", data={"context": "Review checkout for private-client"})
        self.assertEqual(result["brief"]["question"], QUESTION)
        self.assertNotIn("private-client", (self.root / "preferences/checkins/000002.md").read_text())
        self.assertIsNone(app.run("visit")["brief"])

    def test_decision_follow_up_is_separate_from_a_quiz(self) -> None:
        self.goal()
        self.decision()
        self.enable()
        app = self.session(1)
        offered = app.run("visit")
        self.assertEqual(offered["brief"]["kind"], "outcome")
        self.assertNotIn("Look for the receipt", json.dumps(offered["brief"]))
        reply = app.run("reply", data={"id": offered["brief"]["id"], "prediction": "Got one order."})
        self.assertEqual(reply["decision"], 2)
        self.assertEqual(app.run("list")["goals"][0]["outcomes"], 0)
        app.run("outcome", "orders", 2, {"decision": reply["decision"],
                                        "observed": reply["prediction"], "verdict": "helped"})
        self.assertEqual(self.session(2).run("prepare", data={"host": "local"})["brief"]["kind"], "lesson")

    def test_source_removal_or_pausing_invalidates_the_handoff(self) -> None:
        self.goal()
        self.enable()
        app = self.session()
        ticket = app.run("visit")["brief"]["id"]
        self.source.write_text("Changed.")
        with self.assertRaisesRegex(ValueError, "changed"):
            app.run("reply", data={"id": ticket, "prediction": "Wait."})
        app.run("settings", "", 2, {"visits": False})
        with self.assertRaisesRegex(ValueError, "paused"):
            app.run("reply", data={"id": ticket, "prediction": "Wait."})


class DiscoveryTests(GoalCase):
    def setUp(self) -> None:
        super().setUp()
        self.notes = self.root / "notes"
        self.notes.mkdir()
        (self.notes / "talk.md").write_text("---\ntags: [checkout, receipts]\n---\nEvidence")
        (self.notes / "press.md").write_text("---\ntags: [checkout, buttons]\n---\nExample")
        (self.notes / "private.md").write_text("---\ntags: [checkout, private]\n---\nNot selected")
        (self.notes / "copy.md").write_text((self.notes / "press.md").read_text())

    def test_only_selected_sources_contribute_and_echoes_do_not_count(self) -> None:
        app = self.session()
        self.assertEqual(app.run("discoveries")["interests"], [])
        selected = ["notes/talk.md", "notes/press.md", "notes/copy.md", REF["path"]]
        app.run("settings", "", 0, {"sources": selected})
        ideas = app.run("discoveries")
        self.assertEqual(ideas["interests"][0]["subject"], "checkout")
        self.assertEqual(len(ideas["interests"][0]["evidence"]), 2)
        self.assertNotIn("private", json.dumps(ideas))
        self.assertIn("checkout", json.dumps(self.cli("learn", "discoveries")))
        app.run("settings", "", 1, {"muted": ["checkout"]})
        self.assertEqual(app.run("discoveries")["interests"], [])
        self.assertTrue(app.run("affected", "press")["preferences"])
        self.assertFalse(app.run("affected", "private")["preferences"])

    def test_refresh_by_subject_finds_changed_saves_in_selected_scope(self) -> None:
        app = self.session()
        app.run("settings", "", 0, {"sources": ["notes/press.md"], "watch": ["refunds"]})
        self.assertEqual(app.run("discoveries")["leads"], [])
        (self.notes / "press.md").write_text("Latest policy\nRefunds take five days.")
        found = app.run("discoveries")["leads"][0]
        self.assertEqual((found["subject"], found["line"]), ("refunds", 2))
        self.assertTrue(found["changed"])
        app.run("settings", "", 1, {"sources": ["notes/press.md"]})
        self.assertFalse(app.run("discoveries")["leads"][0]["changed"])
        self.assertFalse(app.run("preferences")["visits"])

    def test_forbidden_input_or_link_is_never_included_in_suggestions(self) -> None:
        (self.notes / "copy-link.md").symlink_to(self.notes / "talk.md")
        app = self.session()
        for path in ("notes/copy-link.md", "people/a/000001.md", "../etc", "study/math.md"):
            with self.assertRaisesRegex(ValueError, "source"):
                app.run("settings", "", 0, {"sources": [path]})
        with self.assertRaisesRegex(ValueError, "boolean"):
            app.run("settings", "", 0, {"visits": "false"})
        self.assertFalse((self.root / "preferences").exists())

    def test_saved_report_keeps_coverage_and_does_not_become_evidence(self) -> None:
        path = self.root / "selected.json"
        item = {"source": "web", "url": "https://example.org/test", "title": "Checkout"}
        path.write_text(json.dumps({"schema_version": "1.3", "query": "checkout", "generated_at": "test",
                                    "source_status": {"web": "ok", "posts": "timeout"},
                                    "results": [item, item, {"url": "mailto:hello", "source": "web"}]}))
        result = self.cli("learn", "discoveries", "--report", str(path))
        self.assertEqual(result["report"]["total_leads"], 1)
        self.assertEqual(result["report"]["source_status"]["posts"], "timeout")
        self.assertFalse((self.root / "learning").exists())

    def test_catalog_and_reading_a_single_selected_text(self) -> None:
        app = self.session()
        page = app.run("catalog")
        self.assertEqual(len(page["sources"]), 5)
        self.assertNotIn("Evidence", json.dumps(page["sources"]))
        doc = app.run("passages", data={"path": REF["path"]})
        self.assertEqual(doc["lines"][1]["line"], 2)
        self.assertIn("same key", doc["lines"][1]["passage"])
        with self.assertRaisesRegex(ValueError, "source"):
            app.run("passages", data={"path": ".trash/a.md"})


class FacultyTests(GoalCase):
    def setUp(self) -> None:
        super().setUp()
        self.goal()
        shutil.copytree(SCRIPTS.parents[1] / "assets/people-sample", self.root, dirs_exist_ok=True)

    def test_pin_compare_and_challenge_with_a_dated_firsthand_view(self) -> None:
        app = self.session()
        app.run("faculty", "orders", 1, {"people": ["river", "kit", "sage"]})
        view = app.run("consult", "orders", data={"question": "Should a timeout retry?"})
        self.assertEqual([s["name"] for s in view["seats"]], ["River", "Kit", "Sage"])
        own = view["seats"][0]["firsthand"]
        self.assertEqual([s["date"] for s in own], ["2023-02-01", "2025-06-01"])
        self.assertNotIn("reviewer claims", json.dumps(view))
        self.assertFalse(view["seats"][0]["new"])
        decision = {"step": 1, "before": "No retry", "after": "Test with logs", "test": "Count orders",
                    "objection": "Customers may wait too long.", "evidence_id": own[0]["id"]}
        with self.assertRaisesRegex(ValueError, "firsthand"):
            app.run("decide", "orders", 2, {**decision, "evidence_id": "river:1.3"})
        app.run("decide", "orders", 2, decision)
        self.assertEqual(app.run("show", "orders")["decisions"][0]["evidence"]["line"], 2)
        self.assertEqual(app.run("affected", "river")["goals"], ["orders"])

    def test_new_evidence_and_abstentions_are_visible(self) -> None:
        app = self.session()
        app.run("faculty", "orders", 1, {"people": ["river", "kit", "sage"]})
        self.cli("people", "save", "river", "--version", "1",
                 data={"name": "River", "items": [{"title": "New", "kind": "own", "source": REF}]})
        (self.root / "raw/kit/extracts.md").write_text("Moved")
        view = app.run("consult", "orders", data={"question": "Retry?"})
        self.assertEqual(view["seats"][0]["new"], ["river:2.1"])
        self.assertEqual(view["seats"][1]["status"], "abstain")
        self.assertEqual(view["seats"][1]["firsthand"], [])

    def test_one_mentor_or_an_explicit_group(self) -> None:
        app = self.session()
        with self.assertRaisesRegex(ValueError, "distinct"):
            app.run("faculty", "orders", 1, {"people": ["river", "river"]})
        app.run("faculty", "orders", 1, {"people": ["river"]})
        self.assertEqual(len(app.run("consult", "orders", data={"question": "What could fail?"})["seats"]), 1)

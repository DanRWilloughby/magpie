"""A decision-time reminder is optional, scoped, and independently reviewed."""
from __future__ import annotations

import json
import sys
from datetime import date, timedelta

from test_learning import SCRIPTS, LibraryCase

sys.path.insert(0, str(SCRIPTS))

from decision_service import Decisions
from learning import Learning
from records import Data
from shelf import Shelf

DAY = date(2026, 12, 21)
CARD = {
    "when": "Choosing whether to repeat a failed purchase",
    "avoid": "Logging in or resetting a password",
    "question": "Would a saved example about retries help here?",
    "quote": "Use the same key to retry.", "title": "Workshop at 1:27",
    "source": {"path": "raw/talk/transcript.md", "line": 2},
}
PLAN = {"cards": [CARD]}


class DecisionTests(LibraryCase):
    def run_at(self, action: str, body: Data | None = None, offset: int = 0) -> Data:
        return Decisions(Shelf(self.root), self.root, DAY + timedelta(days=offset)).run(action, body or {})

    def enable(self) -> str:
        token = self.run_at("preview", PLAN)["token"]
        self.run_at("enable", {**PLAN, "token": token})
        return str(self.run_at("cues")["cues"][0]["id"])

    def test_cli_off_and_readonly_preview(self) -> None:
        self.assertFalse(self.cli("decision", "status")["enabled"])
        self.assertFalse(self.cli("decision", "cues")["cues"])
        plan = self.cli("decision", "preview", data=PLAN)
        self.assertEqual(plan["cards"][0]["quote"], CARD["quote"])
        self.assertFalse((self.root / "preferences").exists())
        self.cli("decision", "enable", data={**PLAN, "token": plan["token"]})
        self.assertTrue(self.cli("decision", "status")["enabled"])
        self.assertFalse(self.cli("learn", "preferences")["visits"])
        self.assertTrue(self.cli("learn", "affected", "talk")["preferences"])

    def test_approval_cannot_be_reused_or_transferred(self) -> None:
        token = self.run_at("preview", PLAN)["token"]
        for changes in ({"avoid": "A different situation"}, {"title": "Another title"}):
            with self.assertRaises(ValueError):
                self.run_at("enable", {"cards": [{**CARD, **changes}], "token": token})
        self.run_at("enable", {**PLAN, "token": token})
        with self.assertRaises(ValueError):
            self.run_at("enable", {**PLAN, "token": token})

    def test_client_can_offer_and_reveal_by_opaque_id_without_shell_input(self) -> None:
        token = self.cli("decision", "preview", data=PLAN)["token"]
        self.cli("decision", "enable", data={**PLAN, "token": token})
        key = self.cli("decision", "cues")["cues"][0]["id"]
        self.cli("decision", "offer", "--id", "invalid", error="id")
        self.cli("decision", "feedback", "--id", key, error="id")
        offer = self.cli("decision", "offer", "--id", key)
        self.assertEqual(offer["question"], CARD["question"])
        self.assertEqual(self.cli("decision", "reveal", "--id", key)["quote"], CARD["quote"])

    def test_unreviewed_or_invalid_material_blocked(self) -> None:
        for patch in ({"quote": "Not in that lecture"}, {"when": ""}, {"extra": "hide me"},
                      {"title": "Workshop (notes/private.md)"}, {"title": "Course [plan](/Users/me/personal.md)"},
                      {"question": "Open `rivals/customer.md`?"}, {"avoid": "Read ../preferences/home.md"},
                      {"question": "open /Users/example/private"}, {"title": "https://example.org/x"},
                      {"quote": "x"*361}, {"title": "paste\nthis"}, {"avoid": 42}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                self.run_at("preview", {"cards": [{**CARD, **patch}]})
        self.assertFalse((self.root / "preferences").exists())

    def test_permission_before_reveal_and_feedback_never_stores_plan(self) -> None:
        key = self.enable()
        req = {"id": key}
        cue = self.run_at("cues")["cues"][0]
        self.assertEqual(set(cue), {"id", "when", "avoid", "kind"})
        with self.assertRaises(ValueError):
            self.run_at("reveal", req)
        offered = self.run_at("offer", req)
        self.assertEqual(set(offered), {"id", "question", "kind"})
        self.assertEqual(self.run_at("reveal", req)["quote"], CARD["quote"])
        self.assertFalse(self.run_at("cues")["cues"])
        with self.assertRaises(ValueError):
            self.run_at("feedback", {**req, "result": "useful", "plan": "private"})
        self.run_at("feedback", {**req, "result": "irrelevant"})
        self.assertFalse(self.run_at("cues", offset=31)["cues"])
        with self.assertRaises(ValueError):
            self.run_at("feedback", {**req, "result": "changed"})

    def test_later_outcome_is_distinct_from_reaction(self) -> None:
        key = self.enable()
        self.run_at("offer", {"id": key})
        self.run_at("feedback", {"id": key, "result": "changed"})
        self.assertFalse(self.run_at("cues", offset=6)["cues"])
        cue = self.run_at("cues", offset=7)["cues"][0]
        self.assertEqual(cue["kind"], "followup")
        req = {"id": cue["id"]}
        with self.assertRaises(ValueError):
            self.run_at("pack", {**req, "host": "dots"}, 7)
        self.run_at("offer", req, 7)
        self.run_at("feedback", {**req, "result": "acted"}, 7)
        self.assertEqual(self.run_at("status", offset=7)["counts"], {"changed": 1, "acted": 1})
        self.assertEqual(self.run_at("cues", offset=14)["cues"][0]["kind"], "passage")

    def test_late_feedback_still_mutes_the_situation(self) -> None:
        first = self.enable()
        self.run_at("offer", {"id": first})
        second = self.run_at("cues", offset=7)["cues"][0]["id"]
        self.run_at("offer", {"id": second}, 7)
        self.run_at("feedback", {"id": first, "result": "irrelevant"}, 8)
        self.assertEqual(self.run_at("cues", offset=14)["cues"], [])

    def test_current_source_required_for_offers_and_reveals(self) -> None:
        key = self.enable()
        req = {"id": key}
        msg = self.run_at("pack", {**req, "host": "muse"})
        original = self.source.read_text()
        self.source.write_text(original + "\nrevision")
        self.assertFalse(self.run_at("cues")["cues"])
        for action, body in (("issue", {**req, "host": "muse", "token": msg["token"]}), ("offer", req)):
            with self.assertRaises(ValueError):
                self.run_at(action, body)
        self.source.write_text(original)
        self.run_at("offer", req)
        self.source.unlink()
        with self.assertRaises(ValueError):
            self.run_at("reveal", req)

    def test_private_copy_requires_separate_host_approval_and_daily_slot(self) -> None:
        key = self.enable()
        req = {"id": key, "host": "duet"}
        packed = self.run_at("pack", req)
        self.assertIn(CARD["quote"], packed["message"])
        self.assertNotIn("raw/", packed["message"])
        self.assertNotIn("fingerprint", packed["message"])
        self.assertNotIn(key, packed["message"])
        full = {**req, "token": packed["token"]}
        with self.assertRaises(ValueError):
            self.run_at("issue", {**full, "host": "dots"})
        with self.assertRaises(ValueError):
            self.run_at("issue", full, 1)
        self.assertEqual(self.run_at("issue", full)["message"], packed["message"])
        self.assertEqual(self.run_at("recent")["offers"][0]["id"], key)
        self.assertFalse(self.run_at("cues")["cues"])
        with self.assertRaises(ValueError):
            self.run_at("offer", {"id": key})
        app = Learning(Shelf(self.root), DAY)
        app.run("goal", "retry", 0, {"title": "Try", "purpose": "test",
            "steps": [{"title": "retry", "source": CARD["source"], "question": "Again?"}]})
        app.run("settings", version=app.run("preferences")["version"], data={"visits": True})
        self.assertIsNone(app.run("visit")["brief"])

    def test_pause_revokes_pending_and_cues(self) -> None:
        key = self.enable()
        self.run_at("offer", {"id": key})
        self.run_at("pause", {"version": 2})
        self.assertFalse(self.run_at("status")["enabled"])
        self.assertFalse(self.run_at("cues", offset=8)["cues"])
        self.assertNotIn("raw/", json.dumps(self.run_at("recent")))
        for action in ("reveal", "feedback"):
            with self.assertRaises(ValueError):
                self.run_at(action, {"id": key} if action == "reveal" else {"id": key, "result": "useful"})

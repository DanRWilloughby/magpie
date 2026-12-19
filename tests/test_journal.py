"""A learner can start from a passage, keep a gap and retrieve a dated invitation."""
from __future__ import annotations

import json
from typing import Any

from test_goals import REF, GoalCase


class JournalTests(GoalCase):
    def capture(self, slug: str = "boxes") -> dict[str, Any]:
        return self.session().run("excerpt", slug, 0, {"title": "Packing class", "origin": "Chapter two",
                                                       "text": "Sizes\nUse a larger box for two items."})

    def test_capture_is_explicit_auditable_and_immutable(self) -> None:
        receipt = self.capture()
        path = self.root / receipt["source"]["path"]
        self.assertEqual(path.read_text(), "Sizes\nUse a larger box for two items.")
        self.assertEqual(receipt["source"]["line"], 1)
        self.assertIn("Chapter two", (path.parent / "source.md").read_text())
        self.assertIn("boxes", (self.root / "log.md").read_text())
        self.assertEqual(self.cli("recall", "larger box")["total_matches"], 1)
        with self.assertRaisesRegex(ValueError, "exists"):
            self.capture()
        with self.assertRaisesRegex(ValueError, "name"):
            self.capture("../boxes")
        with self.assertRaisesRegex(ValueError, "exists"):
            self.capture("talk")
        self.assertNotIn("items", self.source.read_text())

    def test_excerpts_reject_linked_destinations(self) -> None:
        (self.root / "log.md").symlink_to(self.source)
        with self.assertRaisesRegex(ValueError, "log"):
            self.capture()
        self.assertFalse((self.root / "raw/boxes").exists())
        self.assertIn("same key", self.source.read_text())

    def test_draft_is_a_preview_and_can_become_an_ordered_goal_after_review(self) -> None:
        self.capture()
        app = self.session()
        request = {"title": "Fulfilment", "purpose": "Plan the warehouse",
                   "topics": ["larger box", "two items", "customs"], "sources": ["raw/boxes/excerpt.md"]}
        draft = app.run("draft", data=request)
        self.assertFalse((self.root / "learning").exists())
        self.assertEqual([s["title"] for s in draft["steps"]], request["topics"])
        self.assertEqual(draft["steps"][0]["source"]["line"], 2)
        self.assertNotIn("source", draft["steps"][2])
        self.assertNotIn("same key", json.dumps(draft))
        app.run("goal", "packing", 0, draft)
        self.assertEqual(app.run("list")["goals"][0]["gaps"], 1)
        self.assertIn("larger box", app.run("next")["question"])

    def test_new_capture_must_be_selected_and_drafts_can_go_stale(self) -> None:
        self.capture()
        app = self.session()
        draft = app.run("draft", data={"title": "Order", "purpose": "Prevent duplicates",
                                       "topics": ["larger box", "key"], "sources": [REF["path"]]})
        self.assertNotIn("source", draft["steps"][0])
        self.source.write_text("New\nDifferent policy")
        with self.assertRaisesRegex(ValueError, "changed"):
            app.run("goal", "pending", 0, draft)

    def test_visit_does_not_nag_when_ignored_or_reissue_on_reopening(self) -> None:
        self.goal()
        app = self.session()
        app.run("settings", "", 0, {"visits": True})
        first = app.run("visit")
        self.assertIsNone(app.run("visit")["brief"])
        self.assertIsNone(self.session(1).run("visit")["brief"])
        self.assertIsNotNone(self.session(7).run("visit")["brief"])
        self.assertEqual(first["brief"]["for"], "local")

    def test_changed_lesson_is_eligible_at_its_own_due_date(self) -> None:
        self.goal()
        app = self.session()
        app.run("settings", "", 0, {"visits": True})
        app.run("visit")
        self.attempt(1, 0)
        self.assertIn("parcel", self.session(1).run("visit")["brief"]["question"])

    def test_local_agent_preview_contains_only_the_dated_question_and_instructions(self) -> None:
        self.goal()
        app = self.session()
        app.run("settings", "", 0, {"visits": True})
        for host in ("duet", "grok-bot"):
            ready = app.run("prepare", data={"host": host})
            self.assertIn(ready["brief"]["id"], ready["message"])
            self.assertIn("prediction", ready["message"])
            self.assertNotIn("Review a rollout", ready["message"])
            self.assertNotIn("same key", ready["message"])
            self.assertNotIn(REF["path"], ready["message"])

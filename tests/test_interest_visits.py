"""The second doorway. Interests remain opt-in and never become a goal by themselves."""
from __future__ import annotations

import json

from test_goals import REF, GoalCase


class InterestVisitTests(GoalCase):
    def setUp(self) -> None:
        super().setUp()
        notes = self.root / "notes"
        notes.mkdir()
        (notes / "field.md").write_text("tags: [motion, cameras]\nA faster shutter freezes motion.")
        (notes / "race.md").write_text("tags: [motion]\nMotion looks different on a curve.")
        self.selected = ["notes/race.md", "notes/field.md"]

    def test_suggests_a_subject_once_locally_without_an_existing_goal(self) -> None:
        service = self.session()
        service.run("settings", "", 0, {"visits": True, "sources": self.selected})
        self.assertIsNone(service.run("prepare", data={"host": "duet"})["brief"])
        self.assertIsNone(service.run("visit", data={"context": "photo lighting"})["brief"])
        self.assertEqual(service.run("preferences")["version"], 1)
        offered = service.run("visit")
        self.assertIsNone(offered["brief"])
        self.assertEqual(offered["suggestion"]["subject"], "motion")
        self.assertEqual(len(offered["suggestion"]["evidence"]), 2)
        self.assertNotIn("shutter freezes", json.dumps(offered))
        self.assertNotIn("suggestion", service.run("visit"))
        self.assertNotIn("suggestion", self.session(1).run("visit"))
        self.assertEqual(service.run("list")["goals"], [])
        self.assertFalse((self.root / "learning").exists())

    def test_mute_and_opt_out_are_respected(self) -> None:
        s = self.session()
        s.run("settings", "", 0, {"sources": self.selected})
        self.assertNotIn("suggestion", s.run("visit"))
        s.run("settings", "", 1, {"visits": True, "muted": ["MOTION"]})
        self.assertNotIn("suggestion", s.run("visit"))
        self.assertEqual(s.run("preferences")["version"], 2)

    def test_visit_does_not_circumvent_a_goal_pause_or_a_prior_reservation(self) -> None:
        self.goal(title="Motion on a bicycle")
        s = self.session()
        s.run("pause", "orders", 1, {})
        s.run("settings", "", 0, {"sources": self.selected, "visits": True})
        self.assertNotIn("suggestion", s.run("visit"))
        s.run("resume", "orders", 2, {})
        self.assertIsNotNone(s.run("visit")["brief"])
        self.assertNotIn("suggestion", s.run("visit"))

    def test_an_edited_line_cannot_be_substituted_after_picking_it(self) -> None:
        source = {**REF, "passage": "Words that are no longer there."}
        with self.assertRaisesRegex(ValueError, "changed"):
            self.goal(steps=[{"title": "An idea", "question": "A decision?", "source": source}])

    def test_catalog_can_group_sources_by_goal_without_exposing_answers(self) -> None:
        self.goal()
        self.attempt(1, 0)
        result = self.session().run("catalog")
        row = next(r for r in result["sources"] if r["path"] == REF["path"])
        self.assertEqual(row["goals"], ["orders"])
        self.assertNotIn("check first", json.dumps(result))

    def test_interest_can_propose_a_real_line_instead_of_a_tag(self) -> None:
        app = self.session()
        app.run("settings", "", 0, {"sources": self.selected})
        result = app.run("interested", data={"subject": "motion"})
        self.assertEqual(result["choices"][0]["line"], 2)
        self.assertIn("motion", result["choices"][0]["passage"].lower())
        self.assertNotIn("tags:", json.dumps(result["choices"]))
        self.assertEqual(self.session().run("list")["goals"], [])

    def test_interest_from_an_unselected_source_never_generates_a_preview(self) -> None:
        with self.assertRaisesRegex(ValueError, "subject"):
            self.session().run("interested", data={"subject": "motion"})

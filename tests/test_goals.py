"""The learner's own history stays separate from what a source says."""
from __future__ import annotations

import json
import sys
from datetime import date, timedelta
from typing import Any

from test_learning import SCRIPTS, LibraryCase

sys.path.insert(0, str(SCRIPTS))

from learning import Learning
from shelf import Shelf

DAY = date(2026, 12, 19)
REF = {"path": "raw/talk/transcript.md", "line": 2}
QUESTION = "A booking timed out. Would you place a second order?"


class GoalCase(LibraryCase):
    def session(self, days: int = 0) -> Learning:
        return Learning(Shelf(self.root), DAY + timedelta(days=days))

    def goal(self, **extra: Any) -> dict[str, Any]:
        return self.session().run("goal", "orders", 0, {
            "title": "Understand checkout", "purpose": "Review a rollout",
            "steps": [{"title": "Lost confirmation", "question": QUESTION, "source": REF}],
            **extra,
        })

    def attempt(self, version: int, day: int, result: str = "independent",
                question: str = "") -> dict[str, Any]:
        return self.session(day).run("attempt", "orders", version, {
            "step": 1, "prediction": "I would check first.", "result": result,
            "next_question": question or f"A parcel is missing at stop {version}. Retry?",
        })

    def decision(self) -> dict[str, Any]:
        return self.session().run("decide", "orders", 1, {
            "step": 1, "before": "Send it twice", "after": "Look for the receipt",
            "test": "Check the final count", "objection": "It might be slow",
        })


class GoalTests(GoalCase):
    def test_cli_round_trip_preserves_source_and_hides_the_answer(self) -> None:
        self.goal()
        version = self.cli("learn", "next", "orders")
        self.assertEqual(version["question"], QUESTION)
        self.assertEqual(version["version"], 1)
        self.assertNotIn("same key", json.dumps(version))
        self.assertNotIn("source", version)
        before = list(self.root.rglob("*.md"))
        evidence = self.cli("learn", "reveal", "orders", "--version", "1",
                            data={"step": 1, "prediction": "Don't know"})
        self.assertIn("same key", evidence["source"]["passage"])
        self.assertEqual(evidence["source"]["line"], 2)
        self.assertEqual(before, list(self.root.rglob("*.md")))
        self.cli("learn", "reveal", "orders", "--version", "1", data={"step": 1},
                 error="prediction")
        self.assertEqual(self.cli("learn", "affected", "talk")["goals"], ["orders"])
        self.assertEqual(self.cli("learn", "affected", "other")["goals"], [])

    def test_empty_read_creates_nothing_and_no_hidden_writes(self) -> None:
        self.assertEqual(self.session().run("list")["goals"], [])
        self.assertFalse((self.root / "learning").exists())
        self.cli("learn", "goal", "orders", data={}, error="version")
        self.cli("learn", "goal", "orders", "--version", "0", data=[], error="object")
        self.assertFalse((self.root / "learning").exists())

    def test_new_idea_then_weaker_return_first_and_intervals(self) -> None:
        self.goal(steps=[{"title": "First", "question": QUESTION, "source": REF},
                         {"title": "Second", "question": "Is a duplicate safe?", "source": REF}])
        self.attempt(1, 0, "again")
        self.assertEqual(self.session().run("next")["step"], 2)
        self.assertEqual(self.session(1).run("next")["step"], 1)
        self.attempt(2, 1)
        detail = self.session(1).run("show", "orders")
        self.assertEqual(detail["steps"][0]["due"], "2026-12-21")
        self.attempt(3, 2)
        self.assertEqual(self.session(2).run("show", "orders")["steps"][0]["due"], "2026-12-24")
        self.attempt(4, 5, "help")
        self.assertEqual(self.session(5).run("show", "orders")["steps"][0]["due"], "2026-12-25")

    def test_same_day_rehearsal_cannot_inflate_recall(self) -> None:
        self.goal()
        self.attempt(1, 0)
        self.assertIsNone(self.session().run("next")["question"])
        self.attempt(2, 0)
        step = self.session().run("show", "orders")["steps"][0]
        self.assertEqual((step["due"], step["streak"]), ("2026-12-20", 1))
        self.assertEqual(self.session(1).run("next")["version"], 3)
        self.attempt(3, 1)
        self.attempt(4, 2)  # Early rehearsal also leaves the deadline intact.
        self.assertEqual(self.session(2).run("show", "orders")["steps"][0]["due"], "2026-12-23")
        with self.assertRaisesRegex(ValueError, "date"):
            self.attempt(5, 0)

    def test_new_question_required_versioned_and_no_progress_for_duplicates(self) -> None:
        self.goal()
        with self.assertRaisesRegex(ValueError, "different"):
            self.attempt(1, 0, question=QUESTION.upper())
        self.attempt(1, 0)
        with self.assertRaisesRegex(ValueError, "version"):
            self.attempt(1, 0)
        with self.assertRaisesRegex(ValueError, "different"):
            self.attempt(2, 1, question="  " + QUESTION)
        with self.assertRaisesRegex(ValueError, "result"):
            self.attempt(2, 1, "expert")
        self.assertEqual(self.session().run("show", "orders")["version"], 2)

    def test_stale_source_suppresses_quiz_and_requires_deliberate_reselection(self) -> None:
        self.goal()
        self.attempt(1, 0)
        self.source.write_text("Unknown\nDifferent policy")
        self.assertIsNone(self.session(1).run("next")["question"])
        detail = self.session().run("show", "orders")
        self.assertEqual(detail["steps"][0]["state"], "unavailable")
        self.assertNotIn("parcel", json.dumps(detail))
        with self.assertRaisesRegex(ValueError, "changed"):
            self.attempt(2, 1)
        self.session(1).run("link", "orders", 2, {"step": 1, "source": REF,
                                                "question": "What is different now?"})
        fresh = self.session(1).run("show", "orders")["steps"][0]
        self.assertEqual((fresh["state"], fresh["streak"]), ("new", 0))
        self.assertEqual(self.session(1).run("next")["question"], "What is different now?")

    def test_gap_is_not_teachable_without_a_source(self) -> None:
        self.goal(steps=[{"title": "Delivery fees", "question": "How is a refund handled?"}])
        self.assertIsNone(self.session().run("next")["question"])
        self.assertEqual(self.session().run("list")["goals"][0]["gaps"], 1)
        with self.assertRaisesRegex(ValueError, "source"):
            self.attempt(1, 0)
        self.session().run("link", "orders", 1, {"step": 1, "source": REF, "question": QUESTION})
        self.session().run("lesson", "orders", 2, {"title": "Risk", "question": "What if it repeats?"})
        self.assertEqual(self.session().run("next")["question"], QUESTION)
        self.assertEqual(self.session().run("list")["goals"][0]["total"], 2)

    def test_lesson_from_existing_study_reuses_pending_question_only(self) -> None:
        self.cli("study", "save", "keys", "--version", "0",
                 data={"concept": "Keys", "source": REF, "question": "Try again?",
                       "next_question": QUESTION, "prediction": "private", "feedback": "Wrong",
                       "result": "practice"})
        self.goal(steps=[{"study": "keys"}])
        view = self.session().run("show", "orders")
        self.assertEqual(view["steps"][0]["question"], QUESTION)
        self.assertNotIn("private", json.dumps(view))
        self.assertEqual(self.session().run("affected", "talk")["goals"], ["orders"])

    def test_outcome_and_private_method_are_grounded_in_a_decision(self) -> None:
        self.goal()
        app = self.session()
        with self.assertRaisesRegex(ValueError, "decision"):
            app.run("outcome", "orders", 1, {"decision": 42, "observed": "Nothing", "verdict": "unclear"})
        self.assertEqual(self.decision()["version"], 2)
        method = {"title": "Check before retry", "when": "Lost response", "steps": "Read receipt",
                  "exception": "No way to verify", "decision": 2}
        with self.assertRaisesRegex(ValueError, "outcome"):
            app.run("method", "orders", 2, method)
        app.run("outcome", "orders", 2, {"decision": 2, "observed": "One order", "verdict": "helped"})
        with self.assertRaisesRegex(ValueError, "already"):
            app.run("outcome", "orders", 3, {"decision": 2, "observed": "Two", "verdict": "unclear"})
        app.run("method", "orders", 3, method)
        detail = app.run("show", "orders")
        self.assertEqual(detail["decisions"][0]["outcome"]["observed"], "One order")
        self.assertEqual(detail["decisions"][0]["method"]["exception"], "No way to verify")
        self.assertEqual(detail["steps"][0]["streak"], 0)
        self.assertEqual(app.run("list")["goals"][0]["outcomes"], 1)
        self.assertEqual(self.cli("recall", "One order")["total_matches"], 0)

    def test_bad_input_never_creates_an_unusable_goal(self) -> None:
        for steps in (None, [], [1], [{"title": "No question"}], [{"study": "missing"}],
                      [{"title": "Gap", "question": QUESTION, "source": {"path": "../notes", "line": 1}}]):
            with self.subTest(steps=steps), self.assertRaises((ValueError, TypeError)):
                self.goal(steps=steps)
        self.assertFalse((self.root / "learning").exists())
        with self.assertRaisesRegex(ValueError, "name"):
            self.session().run("goal", "../test", 0, {})
        self.assertFalse((self.root.parent / "test").exists())

    def test_retiring_is_reversible_and_preserves_evidence(self) -> None:
        self.goal()
        self.session().run("pause", "orders", 1, {})
        self.assertIsNone(self.session().run("next")["question"])
        self.assertEqual(self.session().run("affected", "talk")["goals"], ["orders"])
        self.session().run("resume", "orders", 2, {})
        self.assertEqual(self.session().run("next")["question"], QUESTION)

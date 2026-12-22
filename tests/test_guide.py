"""A shareable guide and a local goal need separate approvals."""
from __future__ import annotations

import json
import shutil
from datetime import date
from typing import Any

from test_board import snapshot
from test_learning import LibraryCase
from test_roundtable import study

QUESTION = "A ticket purchase times out. What would you send on the next try?"
GUIDE = {"questions": [QUESTION]}


class GuideTests(LibraryCase):
    def setUp(self) -> None:
        super().setUp()
        self.file = self.root.parent.resolve() / "Lesson.html"
        self.output = ["--output", str(self.file)]
        self.goal = ["--goal", "orders"]
        self.cli("roundtable", "start", "launch", "--version", "0",
                 data={"names": ["Kit", "River"], "question": "Can we retry?"})
        self.point = self.cli("roundtable", "brief", "launch", "--version", "1",
                              data=study())["brief"]["points"][0]

    def guide(self, action: str, *args: str, data: object = GUIDE, error: str = "") -> dict[str, Any]:
        return self.cli("artifact", action, "launch", "--guide", *args, data=data, error=error)

    def test_guide_adds_only_the_reviewed_questions_to_the_export(self) -> None:
        before = snapshot(self.root)
        brief = self.cli("artifact", "preview", "launch", *self.output)
        preview = self.guide("preview", *self.output)
        self.assertEqual(preview["document"], {**brief["document"], **GUIDE})
        self.guide("export", *self.output, "--approve", brief["token"], error="preview")
        self.guide("export", *self.output, "--approve", preview["token"],
                   data={"questions": ["Switch keys?"]}, error="preview")
        self.assertFalse(self.file.exists())
        self.guide("export", *self.output, "--approve", preview["token"])
        page = self.file.read_text()
        self.assertIn(QUESTION, page)
        for private in ("raw/talk/", "fingerprint", "Use the same key", "authored workshop"):
            self.assertNotIn(private, page)
        self.assertEqual(snapshot(self.root), before)

    def test_one_nonempty_string_per_point_and_no_private_fields(self) -> None:
        body: object
        for body in (None, [], {}, {**GUIDE, "prediction": "mine"}, {"questions": QUESTION},
                     {"questions": []}, {"questions": ["One?", "Two?"]}, {"questions": ["  "]},
                     {"questions": [None]}, {"questions": [True]}, {"questions": [{"question": QUESTION}]}):
            with self.subTest(body=body):
                self.guide("preview", *self.output, data=body, error="question")

    def test_fictional_guide_needs_no_input_or_personal_library(self) -> None:
        before = snapshot(self.root)
        args = ["--sample", "--guide", *self.output]
        preview = self.cli("artifact", "preview", *args)
        questions = preview["document"]["questions"]
        self.assertEqual(len(set(questions)), 3)
        self.assertTrue(all(q.endswith("?") for q in questions))
        self.cli("artifact", "export", *args, "--approve", preview["token"])
        self.assertIn("Fictional practice", self.file.read_text())
        self.assertEqual(snapshot(self.root), before)

    def test_local_goal_matches_preview_and_needs_opt_in_for_one_dated_question(self) -> None:
        from learning import Learning
        from shelf import Shelf

        before = snapshot(self.root)
        args = [*self.goal, "--title", "Safe retries"]
        preview = self.guide("preview", *args)
        self.assertEqual(snapshot(self.root), before)
        self.assertEqual((preview["library"], preview["name"]), (str(self.root.resolve()), "orders"))
        ref = {k: self.point["source"][k] for k in ("path", "line", "fingerprint")}
        self.assertEqual(preview["goal"], {
            "title": "Safe retries", "purpose": study()["experiment"],
            "steps": [{"title": "Kit · Retry", "question": QUESTION, "source": ref}],
        })
        saved = self.guide("keep", *args, "--approve", preview["token"])
        shelf = Shelf(self.root)
        self.assertEqual(saved, {"saved": "learning/orders/000001.md", "version": 1})
        record, = shelf.history("learning", "orders")
        self.assertEqual({k: record[k] for k in preview["goal"]}, preview["goal"])
        today = date.today()
        app = Learning(shelf, today)
        self.assertEqual(app.run("next", "orders")["question"], QUESTION)
        request = {"host": "duet"}
        self.assertIsNone(app.run("prepare", data=request)["brief"])
        self.assertFalse((self.root / "preferences").exists())
        app.run("settings", "", 0, {"visits": True})
        offered = app.run("prepare", data=request)["brief"]
        self.assertEqual((offered["on"], offered["question"]), (today.isoformat(), QUESTION))
        self.assertNotIn("raw/talk", json.dumps(offered))
        issued = app.run("issue", "", 1, {**request, "preview": offered})
        reply = app.run("reply", data={"id": issued["brief"]["id"], "prediction": "Reuse the key."})
        self.assertEqual((reply["goal"], reply["step"], reply["prediction"]), ("orders", 1, "Reuse the key."))
        self.assertEqual(app.run("show", "orders")["version"], 1)
        self.guide("preview", *args, error="exists")
        self.guide("keep", *args, "--approve", preview["token"], error="exists")

    def test_approval_is_specific_to_action_library_name_questions_and_review(self) -> None:
        token = self.guide("preview", *self.goal)["token"]
        copy = self.guide("preview", *self.output)["token"]
        self.guide("export", *self.output, "--approve", token, error="preview")
        self.guide("keep", *self.goal, "--approve", copy, error="preview")
        self.guide("keep", "--goal", "other", "--approve", token, error="preview")
        self.guide("keep", *self.goal, "--approve", token, data={"questions": ["Change?"]}, error="preview")
        shutil.copytree(self.root / "roundtables/launch", self.root / "roundtables/second")
        self.cli("artifact", "keep", "second", "--guide", *self.goal, "--approve", token,
                 data=GUIDE, error="preview")
        other = shutil.copytree(self.root, self.root.parent / "another")
        self.guide("keep", *self.goal, "--approve", token, "--library", str(other), error="preview")
        self.cli("roundtable", "brief", "launch", "--version", "2", data=study())
        self.guide("keep", *self.goal, "--approve", token, error="preview")
        token = self.guide("preview", *self.goal)["token"]
        self.source.write_text("Replaced.")
        self.guide("keep", *self.goal, "--approve", token, error="review")
        self.assertFalse(self.file.exists())
        for root in (self.root, other):
            self.assertFalse((root / "learning").exists())

    def test_two_questions_follow_reviewed_point_order_even_for_one_person(self) -> None:
        data = study()
        self.source.write_text(self.source.read_text() + "\n**[1:42]** Stop after one minute.")
        data["points"].append({**data["points"][0], "topic": "Expiry", "claim": "Stop after one minute.",
                               "source": {"path": "raw/talk/transcript.md", "line": 3}})
        self.cli("roundtable", "brief", "launch", "--version", "2", data=data)
        self.guide("preview", *self.goal, error="one question")
        later = "What would you do if the order was still missing two minutes later?"
        preview = self.guide("preview", *self.goal, data={"questions": [QUESTION, later]})
        steps = preview["goal"]["steps"]
        self.assertEqual([(s["title"], s["question"], s["source"]["line"]) for s in steps],
                         [("Kit · Retry", QUESTION, 2), ("Kit · Expiry", later, 3)])

    def test_invalid_goal_arguments_are_rejected_before_writing(self) -> None:
        self.cli("artifact", "preview", "--sample", "--guide", *self.goal, error="--sample")
        self.cli("artifact", "preview", "launch", *self.goal, error="--guide")
        self.guide("preview", *self.goal, "--links", error="--links")
        self.guide("preview", *self.goal, *self.output, error="--output")
        self.guide("preview", "--goal", "../other", error="name")
        self.guide("keep", *self.goal, error="--approve")
        self.guide("keep", *self.output, "--approve", "unused", error="--goal")
        self.guide("export", *self.goal, "--approve", "unused", error="--goal")
        self.assertFalse((self.root / "learning").exists())

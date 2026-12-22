"""Check eligibility, coverage and revalidation without a People profile."""
from __future__ import annotations

import json
import sys

from test_learning import SCRIPTS, LibraryCase

sys.path.insert(0, str(SCRIPTS))

from records import Data
from roundtable_evidence import render, seal


class RoundtableEvidenceTests(LibraryCase):
    def setUp(self) -> None:
        super().setUp()
        self.names = ["Kit", "Lee"]
        self.article = self.root / "raw/post/article.md"
        self.article.parent.mkdir()
        self.article.write_text("By Kit\nLook for a receipt first.")
        self.kit: Data = {
            "person": "Kit", "topic": "Retries", "claim": "Check the receipt.",
            "basis": "Kit's blog byline on line 1", "kind": "own", "title": "Orders",
            "date": "2024-05-01", "captured": "2026-12-21", "url": "https://example.org/orders",
            "source": {"path": "raw/post/article.md", "line": 2},
        }
        self.lee: Data = {
            "person": "Lee", "topic": "Retries", "claim": "Re-use the original key.",
            "basis": "Host introduced Lee before this reply", "kind": "interview",
            "title": "Workshop", "source": {"path": "raw/talk/transcript.md", "line": 2},
        }
        self.comparison: Data = {"topic": "Retries", "people": self.names, "finding": "Different safeguards."}
        self.review: Data = {
            "points": [self.lee, self.kit], "gaps": {}, "comparisons": [self.comparison],
            "takeaway": "Check before retrying.", "experiment": "Simulate a lost response.",
        }

    def test_freezes_only_references_and_reopens_in_requested_order(self) -> None:
        saved = seal(self.root, self.names, self.review)
        self.assertNotIn("passage", saved["points"][0]["source"])
        self.review["comparisons"][0]["people"].clear()
        self.kit["source"]["line"] = 1
        brief = render(self.root, ["Kit", "Lee"], saved)
        self.assertEqual((brief["mode"], brief["covered"], brief["partial"]), ("comparison", 2, False))
        kit, lee = brief["points"]
        self.assertEqual([kit["person"], lee["person"]], ["Kit", "Lee"])
        self.assertEqual(kit["source"]["passage"], "Look for a receipt first.")
        self.assertTrue(kit["source"]["fingerprint"])
        self.assertEqual(brief["comparisons"][0]["people"], ["Kit", "Lee"])
        self.assertIsNone(lee["date"])
        self.assertEqual(lee["timestamp"], "1:27")
        self.assertFalse((self.root / "people").exists())

    def test_caption_track_comes_from_capture_even_if_reviewer_claims_manual(self) -> None:
        self.lee["captions"] = "manual"
        receipt = self.source.with_name("receipt.json")
        for track, expected in [({}, "unknown"), ({"origin": "automatic"}, "automatic"),
                                ({"origin": "manual"}, "manual")]:
            receipt.write_text(json.dumps({"transcript": track}))
            saved = seal(self.root, self.names, self.review)
            self.assertEqual(render(self.root, self.names, saved)["points"][1]["captions"], expected)

    def test_roundtable_allows_distinct_turns_but_only_compares_addressed_topics(self) -> None:
        self.source.write_text(self.source.read_text() + "\nAli: Check the transaction log.")
        ali = dict(self.lee, person="Ali", topic="Audits", claim="Review the log.",
                   basis="Ali's labelled turn", source=dict(self.lee["source"], line=3))
        self.review["points"].append(ali)
        names = self.names + ["Ali"]
        saved = seal(self.root, names, self.review)
        brief = render(self.root, names, saved)
        self.assertEqual((brief["mode"], brief["covered"]), ("roundtable", 3))
        for people in [["Kit", "Ali"], ["Lee", "Lee"], ["Kit"], ["Kit", "Sam"]]:
            self.comparison["people"] = people
            with self.assertRaises(ValueError):
                seal(self.root, names, self.review)

    def test_disjoint_evidence_and_an_unresolved_person(self) -> None:
        names = self.names + ["Sam"]
        self.lee["topic"] = "Keys"
        self.review.update(comparisons=[], gaps={"Sam": "Unresolved identity. Which Sam?"})
        brief = render(self.root, names, seal(self.root, names, self.review))
        self.assertEqual((brief["mode"], brief["covered"], brief["partial"]), ("separate", 2, True))
        self.assertEqual(brief["gaps"], self.review["gaps"])
        self.assertEqual(brief["comparisons"], [])

    def test_no_evidence_requires_gaps_and_withholds_conclusions(self) -> None:
        review: Data = {"points": [], "gaps": {"Kit": "Unsearched", "Lee": "Unclear speaker"}}
        brief = render(self.root, self.names, seal(self.root, self.names, review))
        self.assertEqual((brief["mode"], brief["covered"], brief["partial"]), ("gaps", 0, True))
        errors: list[Data] = [{"gaps": {}}, {"gaps": {"Kit": "", "Lee": "Unsearched"}}, {"takeaway": "Guess"},
                              {"experiment": "Try it"}, {"comparisons": [self.comparison]}]
        for extra in errors:
            with self.assertRaises(ValueError):
                seal(self.root, self.names, {**review, **extra})

    def test_changed_context_hides_claim_and_synthesis_and_lost_source_removes_rest(self) -> None:
        saved = seal(self.root, self.names, self.review)
        self.article.write_text("By Jo\nLook for a receipt first.")
        brief = render(self.root, self.names, saved)
        self.assertEqual((brief["mode"], brief["covered"], brief["partial"]), ("study", 1, True))
        self.assertEqual(brief["needs_review"], [{"person": "Kit", **self.kit["source"]}])
        self.assertEqual(list(brief["gaps"]), ["Kit"])
        for text in [self.kit["claim"], self.review["takeaway"], self.review["experiment"],
                     self.comparison["finding"]]:
            self.assertNotIn(text, json.dumps(brief))
        self.source.unlink()
        empty = render(self.root, self.names, saved)
        self.assertEqual((empty["mode"], empty["covered"], empty["points"]), ("gaps", 0, []))
        self.assertEqual(list(empty["gaps"]), self.names)

    def test_duplicate_and_ambiguous_passages_are_rejected_even_from_a_copy(self) -> None:
        self.lee["url"] = "https://EXAMPLE.org/orders?utm_source=copy#two"
        with self.assertRaisesRegex(ValueError, "passage"):
            seal(self.root, self.names, self.review)
        del self.lee["url"]
        self.source.write_text(self.article.read_text())
        for points in [[self.kit, self.kit], [self.kit, self.lee], [self.kit, dict(self.lee, person="Kit")]]:
            with self.assertRaisesRegex(ValueError, "passage"):
                seal(self.root, self.names, dict(self.review, points=points))

    def test_only_distinct_people_and_reviewed_firsthand_text_qualify(self) -> None:
        note = self.root / "notes/post.md"
        note.parent.mkdir()
        note.write_text("A summary")
        errors: list[Data] = [
            {"person": "Sam"}, {"kind": "commentary"}, {"topic": " "}, {"claim": 1},
            {"basis": " "}, {"date": "2024-02-30"}, {"captured": "20240131"},
            {"url": "file:///post"}, {"captions": "likely"}, {"source": None},
            {"source": {"path": "notes/post.md", "line": 1}},
            {"source": dict(self.lee["source"], fingerprint="old")},
        ]
        for change in errors:
            with self.subTest(change=change), self.assertRaises(ValueError):
                seal(self.root, self.names, dict(self.review, points=[self.kit, {**self.lee, **change}]))
        with self.assertRaises(ValueError):
            seal(self.root, self.names + [" KIT "], dict(self.review, gaps={" KIT ": "Unsearched"}))
        with self.assertRaises(ValueError):
            seal(self.root, self.names, dict(self.review, gaps={"Kit": "Unsearched"}))

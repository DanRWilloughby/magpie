"""Check that a decision uses selected, distinct and supported perspectives."""
import json
from pathlib import Path
from typing import Any

from test_learning import LibraryCase
from test_people import SAMPLE

DECISION = "Should checkout automatically retry a timed-out order?"


def snapshot(root: Path) -> dict[Path, bytes]:
    return {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}


class BoardTests(LibraryCase):
    def collect(self, slug: str, name: str, kind: str = "own") -> None:
        item = {"title": "Workshop", "source": {"path": "raw/talk/transcript.md", "line": 2},
                "date": None, "kind": kind}
        self.cli("people", "save", slug, "--version", "0", data={"name": name, "items": [item]})

    def board(self, *names: str, question: str = DECISION, error: str = "") -> dict[str, Any]:
        return self.cli("board", *names, "--question", question, error=error)

    def test_real_sample_citations_are_per_person_and_read_only(self) -> None:
        before = snapshot(SAMPLE)
        for mode in ("compare", "debate", "advice"):
            result = self.board("river", "kit", "sage", "--mode", mode, "--library", str(SAMPLE))
            self.assertEqual((result["mode"], result["question"]), (mode, DECISION))
            self.assertEqual([s["slug"] for s in result["seats"]], ["river", "kit", "sage"])
            for seat in result["seats"]:
                self.assertEqual(seat["status"], "review")
                self.assertTrue(seat["firsthand"])
                for item in seat["firsthand"]:
                    self.assertTrue(item["id"].startswith(seat["slug"] + ":"))
                    self.assertNotEqual(item["kind"], "commentary")
                    self.assertEqual(item["passage"], (SAMPLE / item["path"]).read_text().splitlines()[item["line"]-1])
        self.assertEqual(snapshot(SAMPLE), before)
        self.assertFalse((self.root / "people").exists())

    def test_unknown_commentary_and_stale_all_abstain(self) -> None:
        self.collect("alex", "Alex", "commentary")
        self.collect("lee", "Lee")
        self.source.write_text("Different text")
        result = self.board("alex", "lee", "no-record")
        self.assertEqual([s["status"] for s in result["seats"]], ["abstain"] * 3)
        self.assertEqual(result["seats"][1]["unavailable"], ["lee:1.1"])

    def test_secondhand_claim_cannot_become_a_position(self) -> None:
        self.collect("alex", "Alex", "commentary")
        result = self.board("alex", "lee", "sam")
        self.assertEqual(result["seats"][0]["status"], "abstain")
        self.assertNotIn("same key", json.dumps(result))

    def test_shared_line_requires_speaker_confirmation(self) -> None:
        self.collect("alex", "Alex")
        self.collect("lee", "Lee")
        result = self.board("alex", "lee", "sam")
        self.assertEqual([s["status"] for s in result["seats"]], ["abstain"] * 3)
        self.assertEqual(result["seats"][0]["ambiguous"], ["alex:1.1"])
        self.assertNotIn("same key", json.dumps(result))

    def test_requires_a_decision_and_three_different_people(self) -> None:
        self.board("alex", "lee", error="three")
        self.board("alex", "lee", "alex", error="distinct")
        self.board("alex", "lee", "sam", question=" ", error="decision")
        self.collect("alex", "Alex")
        self.collect("alex-two", "ALEX")
        self.board("alex", "lee", "alex-two", error="distinct")
        self.board("../alex", "lee", "sam", error="name")

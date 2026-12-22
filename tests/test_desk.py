"""Exercise the same router the loopback desk uses, without binding a network port."""
from __future__ import annotations

import json
import sys
import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from test_learning import SCRIPTS

sys.path.insert(0, str(SCRIPTS))

from desk import Desk
from sample import seed

TODAY = date(2026, 12, 19)
ADDRESS = "http://127.0.0.1:12345"


class DeskTests(unittest.TestCase):
    def setUp(self) -> None:
        local = TemporaryDirectory()
        self.addCleanup(local.cleanup)
        self.root = Path(local.name)
        self.desk = Desk(self.root, ADDRESS, sample=True)
        self.headers = {"Host": ADDRESS.split("//")[1], "Origin": ADDRESS, "Content-Type": "application/json",
                        "X-Magpie": self.desk.key}
        seed(self.root, TODAY)

    def api(self, data: dict[str, Any], status: int = 200) -> dict[str, Any]:
        code, mime, raw = self.desk.route("POST", "/api", self.headers, json.dumps(data).encode(), TODAY)
        self.assertEqual((code, mime), (status, "application/json"), raw[:500])
        result: dict[str, Any] = json.loads(raw)
        return result

    def test_sample_has_an_interactive_review_an_outcome_and_a_real_source(self) -> None:
        data = self.api({"action": "home"})
        self.assertTrue(data["sample"])
        self.assertEqual(data["day"], TODAY.isoformat())
        self.assertGreaterEqual(len(data["goals"]), 2)
        focus = data["next"]
        self.assertTrue(focus["question"])
        self.assertNotIn("prediction", focus)
        self.assertEqual(focus["goal"], "photography")
        source = self.api({"action": "reveal", "name": focus["goal"], "version": focus["version"],
                           "data": {"step": focus["step"], "prediction": "Track it"}})
        self.assertIn("shutter", source["source"]["passage"].lower())
        order = self.api({"action": "show", "name": "checkout"})
        self.assertEqual(len(order["decisions"]), 1)
        self.assertTrue(order["faculty"])
        self.assertTrue(self.api({"action": "discoveries"})["interests"])
        self.assertFalse(data["preferences"]["visits"])

    def test_practice_table_opens_local_evidence_then_withholds_stale_comparisons(self) -> None:
        [table] = self.api({"action": "roundtables"})["roundtables"]
        body = {"action": "roundtable", "name": table["slug"]}
        brief = self.api(body)["brief"]
        self.assertEqual(brief["covered"], 3)
        self.assertTrue(brief["comparisons"])
        (self.root / "raw/river/extracts.md").write_text("Changed")
        changed = self.api(body)["brief"]
        self.assertEqual(changed["covered"], 2)
        self.assertEqual(changed["comparisons"], [])
        self.assertTrue(changed["needs_review"])

    def test_every_new_desk_receives_a_distinct_key_and_static_assets_are_allowlisted(self) -> None:
        self.assertNotEqual(self.desk.key, Desk(self.root, ADDRESS, sample=True).key)
        for url in ("/", "/desk.css", "/desk.js", "/mark.svg"):
            code, _, raw = self.desk.route("GET", url, self.headers, b"", TODAY)
            self.assertEqual(code, 200, url)
            if url == "/":
                self.assertIn(self.desk.key.encode(), raw)
                self.assertNotIn(str(self.root).encode(), raw)
            self.assertNotIn(b"<!--KEY-->", raw)
        for url in ("/api", "/../raw/source", "/desk.js/../learn.py"):
            self.assertNotEqual(self.desk.route("GET", url, self.headers, b"", TODAY)[0], 200)

    def test_private_api_requires_correct_origin_host_header_key_and_json(self) -> None:
        for key in self.headers:
            headers = {**self.headers, key: "https://elsewhere.invalid"}
            res = self.desk.route("POST", "/api", headers, b'{"action":"home"}', TODAY)
            self.assertNotEqual(res[0], 200, key)
            self.assertNotIn(b"photography", res[2])
        before = len(list(self.root.rglob("*.md")))
        for raw in (b"[]", b"{", b'{"action": 4}', b'{"action":"home","data":2}', b'\xff'):
            self.assertEqual(self.desk.route("POST", "/api", self.headers, raw, TODAY)[0], 400)
        self.assertEqual(before, len(list(self.root.rglob("*.md"))))

    def test_visit_and_handoff_remain_explicit_and_unsupported_actions_fail(self) -> None:
        self.api({"action": "delete"}, 400)
        self.api({"action": "show", "name": "../other"}, 400)
        self.api({"action": "passages", "data": {"path": "/etc/passwd"}}, 400)
        self.api({"action": "attempt", "name": "checkout", "version": 0, "data": {}}, 400)
        self.assertFalse(self.api({"action": "home"})["preferences"]["visits"])
        self.assertEqual(self.api({"action": "visit"})["brief"], None)

    def test_empty_library_reads_are_empty_and_write_nothing(self) -> None:
        with TemporaryDirectory() as d:
            empty = Desk(Path(d), ADDRESS, sample=False)
            headers = {**self.headers, "X-Magpie": empty.key}
            code, _, raw = empty.route("POST", "/api", headers, b'{"action":"home"}', TODAY)
            self.assertEqual(code, 200)
            self.assertEqual(json.loads(raw)["goals"], [])
            self.assertEqual(list(Path(d).iterdir()), [])

    def test_seed_only_accepts_an_empty_location(self) -> None:
        with self.assertRaisesRegex(ValueError, "empty"):
            seed(self.root, TODAY)

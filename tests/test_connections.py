"""Public CLI checks with isolated libraries."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

SCRIPT = Path(__file__).resolve().parents[1] / "skills/magpie/scripts/recall/connections.py"
FIRST = ["retry", "--question", "How long is a retry safe?", "--query", "retry"]


class ConnectionsTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "Shared library"
        self.path = self.root / "raw/workshop/transcript.md"
        self.path.parent.mkdir(parents=True)
        self.line = "**[1:27]** Retry protection lasts ten minutes."
        self.path.write_text(self.line)
        self.topic = self.root / "topics/retry"

    def run_cli(self, *args: str, answer: str = "", error: str = "") -> dict[str, Any]:
        result = subprocess.run([sys.executable, str(SCRIPT), *args], text=True,
                                input=answer, capture_output=True, check=False,
                                env={**os.environ, "MAGPIE_LIBRARY": str(self.root)})
        if error:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(error, result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            return {}
        self.assertEqual(result.returncode, 0, result.stderr)
        data: dict[str, Any] = json.loads(result.stdout)
        return data

    def follow(self) -> Path:
        first = self.run_cli(*FIRST)
        self.assertFalse(self.topic.exists())
        saved = self.run_cli(*FIRST, "--save", first["token"], answer="Ten minutes, per the workshop.")
        return self.root / str(saved["saved"])

    def test_unchanged_revisit_is_read_only_and_topic_is_not_a_source(self) -> None:
        path = self.follow()
        before = path.read_bytes()
        view = self.run_cli("retry")
        self.assertEqual(view["previous_answer"], "Ten minutes, per the workshop.")
        self.assertEqual([m["status"] for m in view["matches"]], ["unchanged"])
        self.assertEqual(view["matches"][0]["locator"], "1:27")
        self.assertEqual(list(self.topic.iterdir()), [path])
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(self.run_cli("--list")["topics"], ["retry"])

    def test_new_and_repeated_passages_and_previous_versions(self) -> None:
        original = self.follow()
        before = original.read_bytes()
        (self.root / "raw/reprint.md").write_text("Retry protection lasts ten minutes.")
        (self.root / "raw/update.md").write_text("Retry protection lasts twenty minutes.")
        view = self.run_cli("retry")
        self.assertEqual({m["status"] for m in view["matches"]}, {"unchanged", "new", "repeat"})
        self.run_cli("retry", "--save", view["token"], answer="The two sources disagree.")
        self.assertEqual(original.read_bytes(), before)
        self.assertEqual(len(list(self.topic.glob("*.md"))), 2)
        self.assertEqual(self.run_cli("retry")["previous_answer"], "The two sources disagree.")
        self.run_cli("retry", "--save", view["token"], answer="stale", error="changed")
        self.run_cli(*FIRST, error="already")

    def test_changed_context_invalidates_preview_and_is_visible(self) -> None:
        self.follow()
        old = self.run_cli("retry")
        self.path.write_text(self.line + "\nOnly for premium plans.")
        self.run_cli("retry", "--save", old["token"], answer="old answer", error="changed")
        self.assertEqual(self.run_cli("retry")["matches"][0]["status"], "context_changed")

    def test_lost_coverage_hides_old_answer_and_prevents_empty_save(self) -> None:
        self.follow()
        self.path.rename(self.root / ".forgotten.md")
        view = self.run_cli("retry")
        self.assertNotIn("Ten minutes", json.dumps(view))
        self.assertIsNone(view["previous_answer"])
        self.assertEqual(view["missing_sources"], 1)
        self.run_cli("retry", "--save", view["token"], answer="nothing", error="evidence")

    def test_no_truncation_and_no_false_loss_when_keywords_change(self) -> None:
        self.path.write_text("\n".join(f"retry number {n}" for n in range(12)))
        self.follow()
        self.path.write_text("retry number 1")
        view = self.run_cli("retry")
        self.assertEqual(view["missing_sources"], 0)
        self.assertEqual(view["no_longer_matched"], 11)

    def test_unreadable_file_blocks_snapshot(self) -> None:
        (self.root / "raw/bad.txt").write_bytes(b"\xff")
        view = self.run_cli(*FIRST)
        self.assertEqual(view["skipped"], ["raw/bad.txt"])
        self.run_cli(*FIRST, "--save", view["token"], answer="partial", error="incomplete")

    def test_missing_or_unsafe_paths_never_write(self) -> None:
        self.run_cli("retry", error="No saved")
        self.run_cli("../outside", *FIRST[1:], error="topic")
        self.run_cli(*FIRST, "--save", "wrong", answer="bad", error="changed")
        self.assertFalse(self.topic.exists())
        (self.root / "topics").symlink_to(self.root / "raw", target_is_directory=True)
        self.run_cli(*FIRST, error="linked")

    def test_forget_finds_mentions_in_older_answers_without_printing_content(self) -> None:
        self.follow()
        self.path.write_text("The terms have been removed.")
        (self.root / "raw/later.md").write_text("Retry protection lasts thirty minutes.")
        view = self.run_cli("retry")
        self.run_cli("retry", "--save", view["token"], answer="Thirty minutes.")
        self.assertEqual(self.run_cli("--affected", "workshop"), {"topics": ["retry"]})
        self.assertEqual(self.run_cli("--affected", "other"), {"topics": []})

    def test_no_source_does_not_create_a_followed_answer(self) -> None:
        args = ["unseen", "--question", "How much?", "--query", "cost"]
        view = self.run_cli(*args)
        self.assertEqual(view["matches"], [])
        self.run_cli(*args, "--save", view["token"], answer="Unknown", error="evidence")
        self.assertFalse(self.topic.parent.exists())

    def test_same_wording_on_a_different_day_is_a_repeat(self) -> None:
        self.follow()
        dated = self.root / "raw/workshop/2026-12-10"
        dated.mkdir()
        (dated / "page.md").write_text("[3:14] Retry protection lasts ten minutes.")
        view = self.run_cli("retry")
        item = next(m for m in view["matches"] if m["locator"] == "3:14")
        self.assertEqual(item["status"], "repeat")
        self.assertEqual(item["snapshot_date"], "2026-12-10")
        self.assertEqual(view["version"], 1)

    def test_identical_words_under_different_plans_keep_both_locations(self) -> None:
        self.path.write_text("## Basic\nRetry first.\n## Pro\nRetry first.")
        view = self.run_cli(*FIRST)
        self.assertEqual([m["locator"] for m in view["matches"]], ["Basic", "Pro"])

    def test_changed_date_in_the_claim_is_new_wording(self) -> None:
        self.path.write_text("Retry terms start on 2026-01-01.")
        self.follow()
        self.path.write_text("Retry terms start on 2026-05-01.")
        view = self.run_cli("retry")
        self.assertEqual(view["matches"][0]["status"], "new")
        self.assertEqual(view["no_longer_matched"], 1)

    def test_sample_separates_reprints_policy_change_and_conflicting_help_page(self) -> None:
        sample = SCRIPT.parents[2] / "assets/changes"
        view = self.run_cli("--library", str(sample), "retries")
        self.assertEqual(view["missing_sources"], 0)
        self.assertIn("ten minutes", view["previous_answer"])
        new = [m for m in view["matches"] if m["status"] == "new"]
        self.assertEqual({m["snapshot_date"] for m in new}, {"2026-12-01", "2026-12-03"})
        report, = [m for m in view["matches"] if m["snapshot_date"] == "2026-12-02"]
        self.assertEqual(report["status"], "repeat")
        self.assertFalse((self.root / "topics").exists())

    def test_invalid_history_fails_closed(self) -> None:
        path = self.follow()
        path.write_text("hand-edited content")
        self.run_cli("retry", error="history")
        self.assertEqual(path.read_text(), "hand-edited content")

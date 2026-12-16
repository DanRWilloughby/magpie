"""Disposable CLI checks for saved learning."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/magpie/scripts/recall"


class LibraryCase(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "Test Library"
        self.source = self.root / "raw/talk/transcript.md"
        self.source.parent.mkdir(parents=True)
        self.source.write_text("# Workshop\n**[1:27]** Use the same key to retry.")

    def cli(self, script: str, *args: str, data: object = None, error: str = "") -> dict[str, Any]:
        result = subprocess.run([sys.executable, str(SCRIPTS / (script + ".py")), *args],
                                env={**os.environ, "MAGPIE_LIBRARY": str(self.root)},
                                text=True, input=json.dumps(data), capture_output=True, check=False)
        if error:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(error, result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            return {}
        self.assertEqual(result.returncode, 0, result.stderr)
        response: dict[str, Any] = json.loads(result.stdout)
        return response


class LearningTests(LibraryCase):
    def setUp(self) -> None:
        super().setUp()
        self.attempt = {"concept": "Safe retries", "question": "Retry an order with a new key?",
                            "prediction": "Yes", "feedback": "Reuse the original key.", "result": "practice",
                            "next_question": "A booking times out. What do you send again?",
                            "source": {"path": "raw/talk/transcript.md", "line": 2}}

    def save(self) -> Path:
        result = self.cli("study", "save", "retries", "--version", "0", data=self.attempt)
        return self.root / str(result["saved"])

    def test_new_scenario_before_feedback_then_append_progress(self) -> None:
        first = self.save()
        before = first.read_bytes()
        prompt = self.cli("study", "review", "retries")
        self.assertEqual(prompt, {"topic": "retries", "version": 1, "question": self.attempt["next_question"]})
        self.assertEqual(self.cli("study", "list")["topics"][0]["result"], "practice")
        improved = dict(self.attempt, question=prompt["question"], prediction="Same key",
                        feedback="Correct", result="applied", next_question="What about a return?")
        self.cli("study", "save", "retries", "--version", "1", data=improved)
        attempts = self.cli("study", "history", "retries")["attempts"]
        self.assertEqual([a["result"] for a in attempts], ["practice", "applied"])
        self.assertEqual(first.read_bytes(), before)
        self.assertFalse(self.cli("recall", "booking")["matches"])

    def test_stale_writes_and_repeated_prompts_are_rejected(self) -> None:
        self.save()
        self.cli("study", "save", "retries", "--version", "0", data=self.attempt, error="version")
        self.cli("study", "save", "retries", "--version", "1", data=self.attempt, error="question")
        self.cli("study", "save", "other", "--version", "0", data=dict(self.attempt,
                 next_question=self.attempt["question"]), error="different")

    def test_adding_a_lens_preserves_review_but_changing_context_blocks_it(self) -> None:
        note = self.root / "notes/talk.md"
        note.parent.mkdir()
        note.write_text("# Workshop\nRetry the original request.\n")
        self.cli("study", "save", "notes", "--version", "0",
                 data=dict(self.attempt, source={"path": "notes/talk.md", "line": 2}))
        note.write_text(note.read_text() + "## Another lens\nFurther reading")
        self.assertEqual(self.cli("study", "review", "notes")["version"], 1)
        note.write_text(note.read_text().replace("Workshop", "Unrelated"))
        self.cli("study", "review", "notes", error="source")

    def test_lost_source_hides_private_answers(self) -> None:
        self.save()
        self.source.write_text("replaced")
        self.assertEqual(self.cli("study", "affected", "talk")["topics"], ["retries"])
        self.cli("study", "history", "retries", error="source")
        self.assertEqual(self.cli("study", "list")["topics"][0]["result"], "unavailable")

    def test_invalid_payloads_and_links_do_not_write(self) -> None:
        for ref in ["profile.md", "../private", "raw/.stage/notes.md"]:
            self.cli("study", "save", "bad", "--version", "0",
                     data=dict(self.attempt, source={"path": ref, "line": 1}), error="source")
        (self.root / "study").symlink_to(self.root / "raw", target_is_directory=True)
        self.cli("study", "save", "bad", "--version", "0", data=self.attempt, error="linked")
        self.assertFalse((self.root / "raw/bad").exists())

    def test_pasted_lesson_can_be_saved_without_a_library_source(self) -> None:
        self.cli("study", "save", "chat", "--version", "0", data=dict(self.attempt, source="conversation"))
        self.assertEqual(self.cli("study", "history", "chat")["attempts"][0]["source"], "conversation")

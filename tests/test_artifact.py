"""Roundtable exports must match what the learner reviewed, offline."""
from __future__ import annotations

import json
import shutil
from typing import Any

from test_board import snapshot
from test_learning import LibraryCase
from test_roundtable import study


class ArtifactTests(LibraryCase):
    def setUp(self) -> None:
        super().setUp()
        self.file = self.root.parent.resolve() / "Review copy.html"
        self.cli("roundtable", "start", "internal-name", "--version", "0", data={
            "names": ["Kit", "River"], "question": "Our unreleased launch?",
            "queries": [{"person": "Kit", "query": "Find Kit retries"}],
        })

    def brief(self, version: int = 1, **fields: Any) -> None:
        data = study()
        data["points"][0].update(fields)
        self.cli("roundtable", "brief", "internal-name", "--version", str(version), data=data)

    def artifact(self, *args: str, token: str | None = None, error: str = "") -> dict[str, Any]:
        command = ["preview"] if token is None else ["export"]
        target = [] if "--sample" in args else ["internal-name"]
        approval = [] if token is None else ["--approve", token]
        return self.cli("artifact", *command, *target, "--output", str(self.file),
                        *args, *approval, error=error)

    def test_preview_is_the_complete_outgoing_record(self) -> None:
        self.brief(url="https://example.org/article")
        before = snapshot(self.root)
        args = ["--title", "Retry safety"]
        preview = self.artifact(*args)
        self.assertFalse(self.file.exists())
        self.assertEqual(set(preview), {"token", "output", "document"})
        self.assertEqual(preview["output"], str(self.file))
        self.assertEqual(preview["document"], {
            "title": "Retry safety", "takeaway": study()["takeaway"],
            "experiment": study()["experiment"], "covered": 1, "total": 2, "mode": "study",
            "sample": False, "comparisons": [],
            "points": [{"person": "Kit", "topic": "Retry", "claim": "Reuse the key.",
                        "kind": "own", "title": "Workshop", "date": None, "captured": None,
                        "timestamp": "1:27", "captions": "unknown", "url": None, "line": 2}],
        })
        result = self.artifact(*args, token=preview["token"])
        self.assertEqual(result, {"saved": str(self.file)})
        page = self.file.read_text(encoding="utf-8")
        self.assertIn("Retry safety", page)
        for private in ("unreleased launch", "Find Kit retries", "internal-name", "River",
                        "No relevant passage", "Use the same key", "authored workshop",
                        "raw/talk", "example.org", preview["token"], str(self.root)):
            self.assertNotIn(private, page)
        self.assertEqual(snapshot(self.root), before)

    def test_approval_binds_options_output_and_revision_even_with_identical_prose(self) -> None:
        self.brief()
        preview = self.artifact()
        self.assertEqual(preview["document"]["title"], "Our unreleased launch?")
        token = preview["token"]
        self.artifact("--links", token=token, error="preview")
        self.artifact("--title", "Another", token=token, error="preview")
        original = self.file
        self.file = self.file.with_name("other.html")
        self.artifact(token=token, error="preview")
        self.assertFalse(self.file.exists())
        self.file = original
        self.brief(2)
        self.artifact(token=token, error="preview")
        self.assertFalse(self.file.exists())

    def test_absent_empty_stale_and_missing_evidence_do_not_export(self) -> None:
        self.artifact(error="reviewed")
        self.cli("roundtable", "brief", "internal-name", "--version", "1",
                 data={"gaps": {"Kit": "None", "River": "None"}})
        self.artifact(error="evidence")
        self.brief(2)
        token = self.artifact()["token"]
        self.source.write_text("Changed")
        self.artifact(token=token, error="review")
        self.source.unlink()
        self.artifact(error="review")
        self.assertFalse(self.file.exists())

    def test_same_version_in_another_library_requires_new_approval(self) -> None:
        self.brief()
        token = self.artifact()["token"]
        other = shutil.copytree(self.root, self.root.parent / "second")
        self.artifact("--library", str(other), token=token, error="preview")
        self.assertFalse(self.file.exists())

    def test_one_changed_source_blocks_the_whole_brief(self) -> None:
        other = self.root / "raw/river/excerpt.md"
        other.parent.mkdir()
        other.write_text("Use explicit confirmation.")
        data = study()
        point = data["points"][0]
        data["points"].append({**point, "person": "River", "claim": "Ask the buyer.",
                               "source": {"path": "raw/river/excerpt.md", "line": 1}})
        del data["gaps"]
        self.cli("roundtable", "brief", "internal-name", "--version", "1", data=data)
        token = self.artifact()["token"]
        other.unlink()
        self.artifact(token=token, error="review")
        self.assertFalse(self.file.exists())

    def test_sample_and_export_arguments_are_unambiguous(self) -> None:
        self.cli("artifact", "export", "internal-name", "--output", str(self.file), error="--approve")
        self.cli("artifact", "preview", "internal-name", "--output", str(self.file),
                 "--sample", error="without")
        self.artifact("--sample", "--library", str(self.root), error="without")
        self.artifact("--sample", "--approve", "unused", error="--approve")
        self.assertFalse(self.file.exists())

    def test_existing_files_and_library_paths_are_protected(self) -> None:
        self.brief()
        copy = self.file
        token = self.artifact()["token"]
        copy.write_text("keep")
        self.artifact(token=token, error="exists")
        self.assertEqual(copy.read_text(), "keep")
        link = self.root.parent / "alias"
        link.symlink_to(self.root, target_is_directory=True)
        self.file = link / "report.html"
        self.artifact(error="outside")
        self.assertFalse(self.file.exists())
        self.file = copy.with_suffix(".txt")
        self.artifact(error=".html")

    def test_untrusted_text_is_inert_and_public_links_require_explicit_opt_in(self) -> None:
        url = "https://example.org/interviews/kit"
        claim = '</script><img src=x onerror="alert(1)">'
        self.brief(url=url, claim=claim)
        preview = self.artifact("--links")
        point = preview["document"]["points"][0]
        self.assertEqual((point["url"], point["claim"]), (url, claim))
        self.artifact("--links", token=preview["token"])
        page = self.file.read_text()
        self.assertNotIn("<img src=x", page)
        self.assertIn(f'href="{url}"', page)

    def test_failed_save_does_not_leave_a_broken_copy_or_replace_an_existing_one(self) -> None:
        from artifact_store import Copies

        store = Copies(self.root)
        with self.assertRaises(UnicodeEncodeError):
            store.save(self.file, "\ud800")
        self.assertFalse(self.file.exists())
        store.save(self.file, "original")
        with self.assertRaises(FileExistsError):
            store.save(self.file, "replacement")
        self.assertEqual(self.file.read_text(), "original")

    def test_unsafe_links_omitted_even_when_requested(self) -> None:
        from artifact_service import public_link
        for url in ("https://127.0.0.1/x", "https://8.8.8.8/", "https://[::1]/",
                    "https://127.1/", "https://localhost/", "https://staff.internal/a",
                    "https://example.org/token/private", "https://example.org/a?token=private",
                    "https://www.dropbox.com/s/abcdefghijklmno/report.pdf",
                    "https://example.org/share/00000000-0000-0000-0000-000000000000",
                    "https://example.org/#private", "https://user@example.org/a",
                    "https://example.org\\@localhost/", "http://example.org/", "file:///tmp/x",
                    "javascript:alert(1)", "https://example.org/watch?v=abcdefghijk"):
            with self.subTest(url=url):
                self.assertIsNone(public_link(url))
        video = "https://www.youtube.com/watch?v=abcdefghijk"
        self.assertEqual(public_link(video), video)
        self.assertIsNone(public_link(video + "&other=value"))

    def test_sample_is_stable_and_separate_from_the_library(self) -> None:
        before = snapshot(self.root)
        preview = self.artifact("--sample")
        document = preview["document"]
        self.assertTrue(document["sample"])
        self.assertEqual(document["covered"], 3)
        self.assertEqual(document["comparisons"][0]["people"], ["River", "Kit", "Sage"])
        self.assertNotIn("fingerprint", json.dumps(document))
        self.artifact("--sample", token=preview["token"])
        self.assertIn(document["takeaway"], self.file.read_text())
        self.assertEqual(snapshot(self.root), before)

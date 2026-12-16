"""Run all setup checks against isolated homes, without using real client configuration."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SetupTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / "Demo Home"
        self.home.mkdir()
        self.library = self.home / "My research"
        self.claude = self.home / ".claude/skills/magpie"
        self.codex = self.home / ".agents/skills/magpie"
        self.env = {"PATH": os.environ["PATH"], "HOME": str(self.home),
                    "MAGPIE_LIBRARY": str(self.library), "PYTHONDONTWRITEBYTECODE": "1"}

    def run_setup(self, *args: str, success: bool = True) -> None:
        r = subprocess.run(["bash", *args], cwd=self.home, env=self.env,
                           capture_output=True, text=True, check=False)
        self.assertEqual(r.returncode == 0, success, r.stdout + r.stderr)

    def install(self, *args: str, success: bool = True) -> None:
        self.run_setup(str(ROOT / "install.sh"), *args, success=success)

    def test_both_clients_keep_notes_and_read_the_same_files(self) -> None:
        self.install("--client", "both")
        for client in [self.claude, self.codex]:
            self.assertTrue((client / "SKILL.md").is_file())
            for guide in ("cheat-sheet.html", "cheat-sheet.pdf"):
                self.assertEqual((client / "assets" / guide).read_bytes(),
                                 (ROOT / "skills/magpie/assets" / guide).read_bytes())
            self.assertTrue((client / "assets/board.md").is_file())
            self.assertTrue((client / "scripts/recall/board.py").is_file())
            self.assertTrue((client / "assets/people.md").is_file())
            self.assertTrue((client / "scripts/recall/people.py").is_file())
            self.assertTrue((client / "scripts/recall/live.py").is_file())
            self.assertTrue((client / "assets/people-sample/raw/river/extracts.md").is_file())
            self.assertTrue((client / "assets/people-sample/raw/kit/extracts.md").is_file())
            self.assertTrue((client / "assets/people-sample/raw/sage/extracts.md").is_file())
            self.assertTrue((client / "assets/people-sample/people/river/000001.md").is_file())
            self.assertTrue((client / "assets/people-sample/people/kit/000001.md").is_file())
            self.assertTrue((client / "assets/people-sample/people/sage/000001.md").is_file())
            self.assertTrue((client / "assets/study.md").is_file())
            self.assertTrue((client / "scripts/recall/records.py").is_file())
            self.assertTrue((client / "scripts/recall/study.py").is_file())
            self.assertTrue((client / "scripts/capture/capture.py").is_file())
            self.assertTrue((client / "scripts/recall/recall.py").is_file())
            self.assertTrue((client / "assets/recall.md").is_file())
            self.assertTrue((client / "assets/writing.md").is_file())
            self.assertTrue((client / "assets/connections.md").is_file())
            self.assertTrue((client / "scripts/recall/connections.py").is_file())
            self.assertTrue((client / "assets/sample/raw/lecture/transcript.md").is_file())
        for name in ["index.md", "queue.md", "log.md", "CLAUDE.md", "AGENTS.md", "voice.md",
                     "notes/test.md", "raw/test.txt", "profile.md", "rivals/test.md", "digests/test.md"]:
            (self.library / name).write_text("keep " + name)
        before = {p: p.read_bytes() for p in self.library.rglob("*") if p.is_file()}
        self.install("--client", "both")
        self.assertEqual(before, {p: p.read_bytes() for p in before})

    def test_bundled_library_reference_matches_the_repository(self) -> None:
        self.assertEqual((ROOT / "LIBRARY.md").read_bytes(),
                         (ROOT / "skills/magpie/assets/library-starter/LIBRARY.md").read_bytes())

    def test_upgrade_carries_existing_rules_to_the_second_client(self) -> None:
        self.library.mkdir()
        (self.library / "CLAUDE.md").write_text("Keep sensitive notes offline")
        self.install("--client", "both")
        self.assertEqual((self.library / "AGENTS.md").read_text(), "Keep sensitive notes offline")

    def test_default_writes_only_claude(self) -> None:
        self.install()
        self.assertTrue(self.claude.is_dir())
        self.assertFalse(self.codex.exists())

    def test_codex_only(self) -> None:
        self.install("--client", "codex")
        self.assertFalse(self.claude.exists())
        self.assertTrue(self.codex.is_dir())

    def test_standalone_skill_can_initialize_without_the_repo(self) -> None:
        skill = self.home / "copied skill"
        shutil.copytree(ROOT / "skills/magpie", skill)
        self.run_setup(str(skill / "scripts/init.sh"))
        for name in ["CLAUDE.md", "AGENTS.md", "queue.md", "log.md", "index.md", "LIBRARY.md"]:
            self.assertTrue((self.library / name).is_file())
        self.assertFalse(self.claude.exists())

    def test_missing_guide_leaves_the_existing_installation_in_place(self) -> None:
        self.install()
        marker = self.claude / "SKILL.md"
        marker.write_text("Previous installation")
        for guide in ("cheat-sheet.html", "cheat-sheet.pdf"):
            with self.subTest(guide=guide):
                package = self.home / guide
                shutil.copytree(ROOT / "skills", package / "skills", ignore=shutil.ignore_patterns(guide))
                script = shutil.copy(ROOT / "install.sh", package)
                self.run_setup(str(script), success=False)
                self.assertEqual(marker.read_text(), "Previous installation")

    def test_invalid_client_has_no_side_effects(self) -> None:
        self.install("--client", "typo", success=False)
        self.assertFalse(self.library.exists())
        self.assertFalse(self.claude.exists())

    def test_does_not_replace_a_linked_installation(self) -> None:
        self.claude.parent.mkdir(parents=True)
        other = self.home / "shared"
        other.mkdir()
        self.claude.symlink_to(other)
        self.install(success=False)
        self.assertTrue(self.claude.is_symlink())

    def test_never_replaces_a_skill_containing_the_library(self) -> None:
        self.env["MAGPIE_LIBRARY"] = str(self.claude / "inside")
        self.install(success=False)
        self.assertFalse(self.claude.exists())

    def test_plugin_versions_agree(self) -> None:
        plugin = ROOT / ".claude-plugin"
        marketplace = json.loads((plugin / "marketplace.json").read_text())
        version = json.loads((plugin / "plugin.json").read_text())["version"]
        self.assertEqual(version, marketplace["metadata"]["version"])
        self.assertEqual(version, marketplace["plugins"][0]["version"])

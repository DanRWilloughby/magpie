"""Run all setup checks against isolated homes, without using real client configuration."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DECISION_FILES = (
    "assets/decision.md", "scripts/recall/decision.py", "scripts/recall/decision_service.py",
    "scripts/recall/decision_message.py",
)
ARTIFACT_FILES = (
    "assets/artifact.md", "assets/artifact/brief.css", "assets/artifact/brief.js",
    "assets/artifact/flight.svg", "scripts/recall/artifact.py", "scripts/recall/artifact_service.py",
    "scripts/recall/artifact_store.py", "scripts/recall/artifact_render.py",
    "assets/guide.md", "assets/artifact/guide.css", "assets/artifact/guide.js",
    "scripts/recall/guide_render.py",
)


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
            for asset in (*ARTIFACT_FILES, "assets/roundtable.md", "scripts/recall/roundtable.py",
                          "scripts/recall/roundtable_evidence.py", "scripts/recall/roundtable_store.py",
                          "scripts/recall/roundtables.py", "scripts/recall/public_article.py",
                          "scripts/recall/public_video.py"):
                self.assertTrue((client / asset).is_file(), asset)
            self.assertFalse((client / "scripts/last30days.py").exists())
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

    def test_desk_and_agent_support_survive_a_local_upgrade(self) -> None:
        self.install("--client", "both")
        capture = self.library / "raw" / "camera"
        capture.mkdir()
        (capture / "clip.md").write_text("Use a fast shutter")
        goal = {"title": "Photograph motion", "purpose": "Make a field guide", "steps": [{
            "title": "Shutter", "source": {"path": "raw/camera/clip.md", "line": 1}, "question": "Freeze a bird?",
        }]}
        for client in (self.claude, self.codex):
            for file in ("assets/desk/desk.html", "assets/desk/desk.js", "assets/desk/actions.js",
                         "assets/desk/mark.svg", "assets/desk/desk.css", "assets/desk/art.js",
                         "assets/learning.md", "scripts/recall/desk.py", "scripts/recall/checkins.py"):
                self.assertTrue((client / file).is_file(), file)
        subprocess.run(["python3", str(self.claude / "scripts/recall/learn.py"), "goal", "motion",
                        "--version", "0"], cwd=self.home, env=self.env, input=json.dumps(goal),
                       text=True, capture_output=True, check=True)
        old = {p: p.read_bytes() for p in self.library.rglob("*") if p.is_file()}
        self.install("--client", "both")
        self.assertEqual(old, {p: p.read_bytes() for p in self.library.rglob("*") if p.is_file()})
        asked = subprocess.run(["python3", str(self.codex / "scripts/recall/learn.py"), "next"],
                               cwd=self.home, env=self.env, text=True, capture_output=True, check=True)
        self.assertEqual(json.loads(asked.stdout)["question"], "Freeze a bird?")
        self.assertNotIn("fast shutter", asked.stdout)

    def test_incomplete_desk_package_does_not_touch_either_client(self) -> None:
        self.install("--client", "both")
        marker = self.claude / "SKILL.md"
        marker.write_text("Prior install")
        target = self.home / "partial"
        shutil.copytree(ROOT / "skills", target / "skills", ignore=shutil.ignore_patterns("actions.js"))
        installer = shutil.copy(ROOT / "install.sh", target)
        self.run_setup(str(installer), "--client", "both", success=False)
        self.assertEqual(marker.read_text(), "Prior install")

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

    def test_decision_companion_starts_off_in_both_installed_clients(self) -> None:
        self.install("--client", "both")
        before = set(self.library.rglob("*"))
        for client in (self.claude, self.codex):
            with self.subTest(client=client):
                for name in DECISION_FILES:
                    self.assertTrue((client / name).is_file(), name)
                status = subprocess.run(
                    ["python3", str(client / "scripts/recall/decision.py"), "status"],
                    cwd=self.home, env=self.env, text=True, capture_output=True, check=False,
                )
                self.assertEqual(status.returncode, 0, status.stderr)
                self.assertIs(json.loads(status.stdout)["enabled"], False)
                self.assertEqual(set(self.library.rglob("*")), before)

    def test_missing_package_file_leaves_the_existing_installation_in_place(self) -> None:
        self.install()
        marker = self.claude / "SKILL.md"
        marker.write_text("Previous installation")
        for name in ("assets/cheat-sheet.html", "assets/cheat-sheet.pdf", *ARTIFACT_FILES, *DECISION_FILES):
            with self.subTest(name=name):
                package = self.home / Path(name).name
                shutil.copytree(ROOT / "skills", package / "skills")
                (package / "skills/magpie" / name).unlink()
                script = shutil.copy(ROOT / "install.sh", package)
                self.run_setup(str(script), success=False)
                self.assertEqual(marker.read_text(), "Previous installation")

    def test_installed_clients_can_preview_a_fictional_brief_without_a_library(self) -> None:
        self.install("--client", "both")
        self.env["MAGPIE_LIBRARY"] = str(self.home / "absent")
        output = self.home / "Team brief.html"
        for client in (self.claude, self.codex):
            with self.subTest(client=client):
                preview = subprocess.run(
                    ["python3", str(client / "scripts/recall/artifact.py"), "preview", "--sample",
                     "--output", str(output), "--title", "Team brief"],
                    cwd=self.home, env=self.env, text=True, capture_output=True, check=True,
                )
                data = json.loads(preview.stdout)
                self.assertEqual(data["document"]["title"], "Team brief")
                self.assertEqual(data["output"], str(output.resolve()))
                self.assertFalse(output.exists())
                self.assertFalse(Path(self.env["MAGPIE_LIBRARY"]).exists())

    def test_installed_clients_can_preview_and_export_a_guide_without_a_library(self) -> None:
        self.install("--client", "both")
        absent = self.home / "absent"
        self.env["MAGPIE_LIBRARY"] = str(absent)
        for name, client in (("Claude", self.claude), ("Codex", self.codex)):
            with self.subTest(client=client):
                output = self.home / f"{name} guide.html"
                command = ["python3", str(client / "scripts/recall/artifact.py")]
                args = ["--sample", "--guide", "--output", str(output)]
                preview = subprocess.run(
                    [*command, "preview", *args], cwd=self.home, env=self.env, input="",
                    text=True, capture_output=True, check=False,
                )
                self.assertEqual(preview.returncode, 0, preview.stderr)
                data = json.loads(preview.stdout)
                self.assertEqual(data["output"], str(output.resolve()))
                questions = data["document"]["questions"]
                self.assertEqual(len(questions), 3)
                self.assertFalse(output.exists())
                export = subprocess.run(
                    [*command, "export", *args, "--approve", data["token"]],
                    cwd=self.home, env=self.env, input="", text=True, capture_output=True, check=False,
                )
                self.assertEqual(export.returncode, 0, export.stderr)
                page = unescape(output.read_text())
                self.assertIn("Fictional practice", page)
                for question in questions:
                    self.assertIn(question, page)
                self.assertFalse(absent.exists())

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

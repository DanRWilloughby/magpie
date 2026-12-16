"""Exercise public discovery and saved evidence in an isolated library."""
import json
import os
from typing import Any
from unittest.mock import patch

from test_learning import SCRIPTS, LibraryCase

SAMPLE = SCRIPTS.parents[1] / "assets/people-sample"


class PeopleTests(LibraryCase):
    def setUp(self) -> None:
        super().setUp()
        self.item: dict[str, Any] = {"source": {"path": "raw/talk/transcript.md", "line": 2},
                                     "kind": "interview", "date": "2025-12-10", "title": "At the workshop"}

    def save(self, *items: object, version: int = 0, name: str = "Alex", error: str = "") -> dict[str, Any]:
        return self.cli("people", "save", "alex", "--version", str(version),
                        data={"name": name, "items": items}, error=error)

    def test_batch_order_unknown_dates_and_distinct_commentary(self) -> None:
        self.source.write_text(self.source.read_text() + "\nAlways retry.\nAlex loves retries.")
        ref = {"path": "raw/talk/transcript.md", "line": 3}
        self.save(self.item, dict(self.item, source=ref, date="2024-02-29", kind="own"))
        self.save(dict(self.item, source=dict(ref, line=4), date=None, kind="commentary"), version=1)
        profile = self.cli("people", "show", "alex")
        self.assertEqual([r["id"] for r in profile["firsthand"]], ["alex:1.2", "alex:1.1"])
        self.assertEqual(profile["firsthand"][0]["passage"], "Always retry.")
        self.assertIsNone(profile["commentary"][0]["date"])
        self.assertEqual(self.cli("people", "list")["people"], [{"slug": "alex", "name": "Alex", "version": 2}])
        self.assertEqual(self.cli("people", "affected", "talk")["people"], ["alex"])

    def test_bad_batch_writes_nothing(self) -> None:
        for change in ({"date": "2025-02-29"}, {"kind": "opinion"}, {"url": "file:///private"},
                       {"source": {"path": "notes/talk.md", "line": 1}}):
            self.save(self.item, dict(self.item, **change), error="error")
        self.save(self.item, self.item, error="duplicate")
        self.assertFalse((self.root / "people").exists())

    def test_mismatch_stale_or_missing_sources(self) -> None:
        self.save(self.item)
        self.save(self.item, version=1, name="Sam", error="name")
        self.save(self.item, error="version")
        self.save(self.item, version=1, error="duplicate")
        self.source.write_text("replaced\nNEW WORDS")
        result = self.cli("people", "show", "alex")
        self.assertEqual(result["unavailable"], ["alex:1.1"])
        self.assertFalse(result["firsthand"])
        self.assertNotIn("NEW WORDS", json.dumps(result))
        self.assertEqual(self.cli("people", "affected", "talk")["people"], ["alex"])

    def test_sample_is_self_contained(self) -> None:
        result = self.cli("people", "show", "river", "--library", str(SAMPLE))
        self.assertEqual([r["date"] for r in result["firsthand"]], ["2023-02-01", "2025-06-01"])
        self.assertEqual(len(result["commentary"]), 1)
        self.assertFalse(result["unavailable"])


class DiscoveryTests(LibraryCase):
    def setUp(self) -> None:
        super().setUp()
        self.engine = self.root.parent / ".agents/skills/last30days/scripts/last30days.py"
        self.engine.parent.mkdir(parents=True)
        env = patch.dict(os.environ, HOME=str(self.root.parent), EXAMPLE_PRIVATE_VALUE="discard")
        env.start()
        self.addCleanup(env.stop)

    def test_engine_is_optional_and_errors_do_not_echo_logs(self) -> None:
        self.cli("live", "python", error="install")
        self.engine.write_text("raise RuntimeError('do not surface')")
        self.cli("live", "python", error="Python 3.12+")
        self.engine.write_text("print('{}')")
        self.cli("live", "python", error="report")

    def test_narrow_explicit_query_returns_only_leads(self) -> None:
        self.engine.write_text("""import os,sys,json
assert 'MAGPIE_LIBRARY' not in os.environ and 'EXAMPLE_PRIVATE_VALUE' not in os.environ
assert os.environ['LAST30DAYS_SKIP_KEYCHAIN']=='1'
assert os.getcwd()==os.environ['HOME']
assert '--search=hackernews,github' in sys.argv and '--no-browser-cookies' in sys.argv
assert sys.argv[-2:]==['--','python tooling']
print(json.dumps({'schema_version':'1.3','query':'python tooling','generated_at':'today',
'source_status':{'github':'ok','hackernews':'error'},
'results':[{'url':'https://github.com/example/tool','source':'github','private':'skip'},
{'url':'file:///secret','source':'github'}]}))
""")
        result = self.cli("live", "python tooling")
        self.assertEqual(result["total_leads"], 1)
        self.assertEqual(result["source_status"]["hackernews"], "error")
        self.assertNotIn("private", json.dumps(result))
        self.assertFalse((self.root / "people").exists())

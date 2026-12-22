"""An artifact should remain legible with no scripts and no network."""
from __future__ import annotations

import sys
import unittest
from html.parser import HTMLParser

from test_learning import SCRIPTS

sys.path.insert(0, str(SCRIPTS))

from artifact_render import render
from records import Data


class Tags(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.elements: list[tuple[str, dict[str, str | None]]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.elements.append((tag, dict(attrs)))


def example() -> Data:
    point = {"person": "A Lee", "title": "Early memo", "date": None, "topic": "Shipping",
             "url": None, "kind": "own", "captions": None, "timestamp": None, "line": 17,
             "captured": "2026-12-12", "claim": "Interview two readers."}
    return {"title": "Where to begin?", "takeaway": "Start small.", "covered": 2, "total": 3,
            "sample": False, "mode": "comparison", "experiment": "Ask once.",
            "points": [point, {**point, "person": "Kit", "kind": "interview", "captions": "unknown",
                               "title": "A conversation", "timestamp": "1:15", "claim": "Ask one reader.",
                               "url": "https://example.org/interview"}],
            "comparisons": [{"topic": "Shipping", "people": ["A Lee", "Kit"], "finding": "Both ask."}]}


class ArtifactRenderTests(unittest.TestCase):
    def test_citations_are_local_and_printable(self) -> None:
        body = render(example())
        self.assertEqual(body, render(example()))
        for phrase in ("Interview two readers.", "Ask one reader.", "Both ask.", "Start small.",
                       "Ask once.", "1:15", "2 of 3", "line 17", "unknown", "@media print"):
            self.assertIn(phrase, body)
        tags = Tags()
        tags.feed(body)
        ids = [a["id"] for _, a in tags.elements if "id" in a]
        self.assertEqual(len(ids), len(set(ids)))
        links = [a["href"] or "" for t, a in tags.elements if t == "a"]
        for href in links:
            if href.startswith("#"):
                self.assertIn(href[1:], ids)
        self.assertEqual([x for x in links if not x.startswith("#")], ["https://example.org/interview"])
        self.assertEqual(links.count("#source-1"), 2)
        self.assertEqual(links.count("#source-2"), 2)

    def test_two_passages_can_support_the_same_topic_without_a_comparison(self) -> None:
        doc = example()
        doc.update(comparisons=[], mode="separate")
        doc["points"][1].update(title="Early memo", line=19, url=None)
        page = render(doc)
        self.assertIn("Citations (2)", page)
        self.assertNotIn("different points", page)
        self.assertIn("No comparison", page)

    def test_untrusted_strings_never_become_markup_or_instructions(self) -> None:
        hostile = '</script><img src="https://attacker.invalid" onerror="boom()">'
        doc = example()
        doc.update(title=hostile, experiment=hostile, takeaway=hostile)
        doc["points"][0].update(person=hostile, claim=hostile, title=hostile)
        doc["comparisons"][0].update(people=[hostile, "Kit"], finding=hostile)
        body = render(doc)
        tags = Tags()
        tags.feed(body)
        self.assertNotIn(hostile, body)
        self.assertIn("&lt;img", body)
        self.assertFalse(any("src" in a or "onerror" in a for _, a in tags.elements))
        self.assertEqual(body.count("</script>"), 1)
        self.assertIn("default-src 'none'", body)
        self.assertIn("script-src 'sha256-", body)

    def test_single_study_has_no_comparison_or_exposed_internal_fields(self) -> None:
        doc = example()
        doc.update(points=doc["points"][:1], comparisons=[], covered=1, total=1, mode="study",
                   private="never show this")
        body = render(doc)
        self.assertNotIn("never show this", body)
        self.assertNotIn('id="comparisons"', body)
        self.assertNotIn('href="#comparisons"', body)
        self.assertNotIn('href="http', body)
        self.assertNotIn("Partial", body)

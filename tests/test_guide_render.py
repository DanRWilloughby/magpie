"""The guide remains readable without JavaScript and writes no predictions."""
from __future__ import annotations

import sys
import unittest

from test_artifact_render import Tags, example
from test_learning import SCRIPTS

sys.path.insert(0, str(SCRIPTS))

from artifact_render import render


class GuideRendering(unittest.TestCase):
    def test_every_challenge_has_an_attribution_and_a_way_back(self) -> None:
        doc = example()
        doc["questions"] = ["Which person would you invite?", "Which result would change your mind?"]
        doc["points"][1]["person"] = "A Lee"
        doc.update(comparisons=[], covered=1)
        page = render(doc)
        self.assertIn("Learning guide", page)
        self.assertIn("Partial", page)
        tags = Tags()
        tags.feed(page)
        ids = [a["id"] for _, a in tags.elements if "id" in a]
        self.assertEqual(len(ids), len(set(ids)))
        for tag, attrs in tags.elements:
            href = attrs.get("href") or ""
            if href.startswith("#"):
                self.assertIn(href[1:], ids)
            self.assertNotEqual(tag, "form")
            if tag == "textarea":
                self.assertEqual(attrs.get("autocomplete"), "off")
        self.assertEqual(page.count("<textarea"), 2)
        for i, question in enumerate(doc["questions"]):
            self.assertLess(page.index(question), page.index(doc["points"][i]["claim"]))
            self.assertIn(f'href="#voice-{i}"', page)
        self.assertLess(page.index("Ask one reader."), page.index("Start small."))
        self.assertIn("Ask once.", page)

    def test_untrusted_challenge_is_escaped_and_sample_label_survives(self) -> None:
        doc = example()
        trap = '</textarea><script>bad()</script>'
        page = render({**doc, "sample": True, "questions": [trap, "What would you try?"]})
        self.assertIn("Fictional practice", page)
        self.assertIn("&lt;/textarea&gt;", page)
        self.assertNotIn(trap, page)
        self.assertIn("Both ask.", page)
        self.assertIn("default-src 'none'", page)
        self.assertNotIn("localStorage", page)
        self.assertNotIn("sessionStorage", page)
        self.assertNotIn("innerHTML", page)
        self.assertEqual(page.count("<script>"), 1)

"""Render only the public projection of a saved Roundtable. No client-side data store."""
from __future__ import annotations

import base64
import hashlib
from html import escape
from pathlib import Path

from guide_render import practice
from records import Data

ASSETS = Path(__file__).resolve().parents[2] / "assets"
ARROW = '<svg aria-hidden="true" viewBox="0 0 16 16"><path d="M3 3l10 10M3 13h10V3"/></svg>'
OUT = '<svg aria-hidden="true" viewBox="0 0 16 16"><path d="M3 13L13 3M3 3h10v10"/></svg>'
PRINT = ('<svg aria-hidden="true" viewBox="0 0 20 20"><path d="M5 7V2h10v5M5 14H2V7h16v7h-3'
         'M5 11h10v7H5z"/></svg>')


def policy_hash(text: str) -> str:
    return base64.b64encode(hashlib.sha256(text.encode("utf-8")).digest()).decode("ascii")


def citation(number: int, label: str) -> str:
    return f'<a class="cite" href="#source-{number}">{escape(label)} {ARROW}</a>'


def perspective(person: str, index: int, points: list[Data]) -> str:
    notes = []
    for n, point in enumerate(points, 1):
        if point["person"] == person:
            link = citation(n, f"Source {n:02}")
            notes.append(f'<p>{escape(point["claim"])}</p>{link}')
    initials = "".join(word[0] for word in person.split()[:2]).upper()
    return f"""<article id="voice-{index}" data-voice="{index}">
        <h3><span class="seal" aria-hidden="true">{escape(initials)}</span>{escape(person)}</h3>
        {''.join(notes)}</article>"""


def compare(row: Data, points: list[Data], people: list[str]) -> str:
    voices = " ".join(str(people.index(name)) for name in row["people"])
    links = []
    for n, point in enumerate(points, 1):
        if point["topic"] == row["topic"] and point["person"] in row["people"]:
            links.append(citation(n, f'{point["person"]} · {n:02}'))
    return f"""<article data-voices="{voices}"><h3>{escape(row["topic"])}</h3>
        <p>{escape(row["finding"])}</p><div class="references">{''.join(links)}</div></article>"""


def source(point: Data, number: int, index: int) -> str:
    title = escape(point["title"])
    if point["url"]:
        url = escape(point["url"])
        title = (f'<a target="_blank" rel="noopener noreferrer" href="{url}">'
                 f'{title} {OUT}<span class="sr"> Open original online</span></a>')
    details = ["Own work" if point["kind"] == "own" else "Interview",
               escape(point["date"] or "Undated"), f'line {int(point["line"])}']
    if point["timestamp"]:
        details.append(escape(point["timestamp"]))
    if point["captured"]:
        details.append("Saved " + escape(point["captured"]))
    if point["captions"]:
        details.append("Captions " + escape(point["captions"]))
    return f"""<li id="source-{number}" tabindex="-1">
        <span class="idx">{number:02}</span>
        <div><h3>{title}</h3><p>{escape(point["person"])} · {' · '.join(details)}</p></div>
        <a class="back" href="#voice-{index}" aria-label="Back to {escape(point["person"])}">{ARROW}</a></li>"""


def roundtable(document: Data, people: list[str], coverage: str, bird: str) -> str:
    filters = ""
    if len(people) > 1:
        choices = "".join(f'<button type="button" aria-pressed="false" data-pick="{i}">{escape(name)}</button>'
                          for i, name in enumerate(people))
        filters = f"""<div id="controls" role="group" aria-label="Focus on a person" hidden>
            <button type="button" aria-pressed="true" data-pick="all">Everyone</button>{choices}</div>"""
    voices = "".join(perspective(name, i, document["points"]) for i, name in enumerate(people))
    return f"""<section class="cover"><div class="intro"><h1>{escape(document["title"])}</h1>
<p>{escape(document["takeaway"])}</p></div>
<div class="plate" aria-hidden="true">{bird}</div></section>
<section id="voices"><div class="line"><h2>At the table</h2>
<span class="coverage">{coverage}</span>{filters}</div>
<div class="voices">{voices}</div>
<p id="status" class="sr" role="status"></p></section>"""


def render(document: Data) -> str:
    """Keep every finding in semantic markup for offline, script-free and printed reading."""
    guide = "questions" in document
    assets = ASSETS / "artifact"
    css = (assets / "brief.css").read_text(encoding="utf-8")
    if guide:
        css += (assets / "guide.css").read_text(encoding="utf-8")
    js = (assets / ("guide.js" if guide else "brief.js")).read_text(encoding="utf-8")
    bird = (assets / "flight.svg").read_text(encoding="utf-8")
    mark = (ASSETS / "desk/mark.svg").read_text(encoding="utf-8")
    title = escape(document["title"])
    points: list[Data] = document["points"]
    people = list(dict.fromkeys(p["person"] for p in points))
    total, count = int(document["total"]), int(document["covered"])
    coverage = f"{count} of {total} perspectives" if total > 1 else "One perspective"
    if count < total:
        coverage = f"Partial · {coverage} supported"
    edition = "Guide" if guide else "Roundtable"
    if document["sample"]:
        edition = "Fictional practice"
    first = "Practice" if guide else "Perspectives"
    opening = practice(document, coverage, bird) if guide else roundtable(document, people, coverage, bird)
    takeaway = (f'<section class="takeaway"><h2 tabindex="-1">Magpie’s takeaway</h2>'
                f'<p>{escape(document["takeaway"])}</p></section>') if guide else ""
    comparisons = ""
    if document["comparisons"]:
        findings = "".join(compare(row, points, people) for row in document["comparisons"])
        comparisons = f"""<section id="comparisons">
              <h2>How the ideas connect</h2><div class="findings">{findings}</div></section>"""
    elif len(people) > 1:
        comparisons = '<p class="separate">No comparison was included. Read each perspective on its own.</p>'
    sources = "".join(source(p, n, n - 1 if guide else people.index(p["person"]))
                      for n, p in enumerate(points, 1))
    links_note = " Linked originals open online." if any(p["url"] for p in points) else ""
    caution = " Check uncertain captions against the recording." if any(
        p["captions"] in ("automatic", "unknown") for p in points) else ""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; base-uri 'none'; form-action 'none';
style-src 'sha256-{policy_hash(css)}'; script-src 'sha256-{policy_hash(js)}'">
<meta name="referrer" content="no-referrer"><meta name="robots" content="noindex,nofollow">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · Magpie</title><style>{css}</style></head>
<body id="top"><a class="skip" href="#voices">Skip to {first.lower()}</a>
<header><a href="#top" class="brand"><span aria-hidden="true">{mark}</span>Magpie</a>
<span class="edition">{edition}</span>
<nav aria-label="Brief"><a href="#voices">{first}</a><a href="#try">Experiment</a>
<a href="#sources">Citations ({len(points)})</a><button id="print" type="button" hidden>{PRINT}Print</button></nav>
</header>
<main>
{opening}
<div id="synthesis">{takeaway}
{comparisons}
<section id="try"><h2>One thing to try</h2><p>{escape(document["experiment"])}</p></section>
</div>
<section id="sources"><h2>Sources</h2>
<p>Line numbers refer to saved copies.{links_note}{caution}</p>
<ol>{sources}</ol></section></main>
<footer><p>Magpie · {edition}</p><p>Interpretations and experiments are Magpie’s suggestions.
This copy won’t update when sources change.</p><a href="#top">Back to top</a></footer>
<script>{js}</script></body></html>"""

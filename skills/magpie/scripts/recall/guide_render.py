"""Markup for the prediction and evidence steps inside an offline guide."""
from __future__ import annotations

from html import escape

from records import Data


def challenge(number: int, total: int, prompt: str, point: Data) -> str:
    index = number - 1
    name = escape(point["person"])
    following = "Next question" if number < total else "See the takeaway"
    return f"""<article class="challenge" id="voice-{index}">
<div class="prompt">
<p class="eyebrow">Question {number} of {total}</p>
<h2 tabindex="-1" id="question-{number}">{escape(prompt)}</h2>
<div class="prediction" hidden>
<label for="answer-{number}">Your prediction <span>Optional</span></label>
<textarea autocomplete="off" spellcheck="false" id="answer-{number}" rows="2"
 placeholder="What would you do, and why?"></textarea>
<div class="actions">
<button class="reveal" aria-expanded="false" aria-controls="evidence-{number}">Reveal perspective</button>
<span>Your words stay on this page.</span></div></div></div>
<div class="evidence" id="evidence-{number}">
<p class="eyebrow">From the Roundtable</p>
<h3 tabindex="-1">{name}</h3>
<p class="claim">{escape(point["claim"])}</p>
<a class="cite" href="#source-{number}">Citation {number:02} &#8600;</a>
<p class="reflect">What would you change about your answer?</p>
<button class="advance" hidden>{following} &#8594;</button></div>
</article>"""


def practice(document: Data, coverage: str, bird: str) -> str:
    points = document["points"]
    questions = document["questions"]
    total = len(points)
    if len(questions) != total or not total:
        raise ValueError("Review one question for every point.")
    steps = "".join(challenge(i, total, questions[i-1], p) for i, p in enumerate(points, 1))
    buttons = "".join(f'<button aria-label="Question {n}" aria-controls="voice-{n-1}">{n:02}</button>'
                      for n in range(1, total + 1))
    return f"""<section class="lesson-cover"><div>
<p class="eyebrow">Learning guide <span>·</span> {coverage}</p>
<h1>{escape(document["title"])}</h1>
<p>Make a prediction, then compare it with the evidence.</p></div>
<div class="plate" aria-hidden="true">{bird}</div></section>
<section id="voices" aria-label="Practice questions">
<div class="steps" hidden>
<div class="picks" role="group" aria-label="Choose a question">{buttons}</div>
<span id="progress" role="status"></span>
<button id="reset">Start over</button></div>
{steps}</section>"""

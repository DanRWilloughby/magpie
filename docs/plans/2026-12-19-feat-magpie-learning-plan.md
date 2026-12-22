---
title: "Magpie 1.0 personal learning - Plan"
type: feat
date: 2026-12-19
artifact_readiness: implementation-ready
---

# Magpie 1.0 personal learning - Plan

Planned at: f413a03, 2026-12-19
Approved size: no size approved
Defends against: A source, a second client, or an over-eager assistant could disclose a private answer, replace a learner's record or present practice as proof of a real decision.

## Problem frame

People already save good explanations. Can they use one when the next decision looks different? One release should support both a subject the learner picked and a subject that keeps coming up in their selected saves. The first proof is a different question asked later, followed by a real decision and what actually happened. Evidence of return has to come from people.

## Summary

Build one local learning experience in sections. Retain the Magpie command, skill, MIT license, local Markdown and current installation paths. Use a temporary working title on a separate, fictional, interactive site preview. Keep the learning data, questions for other assistants and any site files separate.

## Requirements

1. Preserve capture, recall, people, Boardroom, study, topics and previous installs. Connect an existing lesson or an exact saved passage to a goal. Keep ordered lessons, a stated purpose and an open gap when evidence is missing.
2. Ask for a prediction before showing a passage. A retry after difficulty comes sooner than a successful independent revisit. Practice on one day cannot count as several days of recall. A real application records the earlier choice, new decision and test, then a separate observation. Allow a private reusable method grounded in the example.
3. Let the learner choose specific captures for interest suggestions, see why each came up and mute it. Include explicit refresh of current saves. Handle a supplied report as leads with gaps in coverage. Never start external research implicitly.
4. Let a returning learner choose a faculty for a goal, see dated firsthand evidence and absences, test an objection, and compare the result. Preserve the original perspective and distinguish later changes.
5. Offer a proactive mode only by opt-in. A local agent can check on a normal visit. An approved one-question brief works with a remote assistant without sharing the library. Make pause, delay, duplicate suppression, expiration and explicit local review of replies part of the feature. Activate no jobs or connections.
6. Provide a visual, local library to browse, practise, choose what to revisit, make a decision, and see progress. Make a separate teaser tell a complete short story with original motion and meaningful choices. Keep both usable on small screens, keyboard and reduced motion.
7. Prove compatibility with disposable libraries, installer upgrades, missing evidence, date changes and offline user journeys. Include a falsifiable human test. No benefit, customer use, or hosted integration can be inferred from these checks.

## Key decisions

- Extend the existing Python standard-library scripts with a learning service and a narrow storage adapter. Reuse the reference and append primitives in `skills/magpie/scripts/recall/records.py`, the source visibility rules in `skills/magpie/scripts/recall/recall.py` and the evidence checks in `skills/magpie/scripts/recall/board.py`. Keep learner records out of search for outside material.
- A command and a temporary loopback-only desk share the same service. The desk runs on demand, takes no paths over HTTP, accepts only same-origin application requests with a per-launch key, serves bundled assets and keeps no external dependencies. Sample mode isolates fictional fixtures. Never open a real library in sample mode.
- A local, versioned record is authoritative. A portable question is a dated copy the learner can inspect. Treat replies as proposed personal text until confirmed. No remote assistant may write files, see private answers or infer standing permission. A copied question cannot be recalled.
- Existing skill clients supply teaching judgment. Use explicit rubrics and self-reports in the desk. Show a source change as unavailable and let a person select a new passage. Missing text cannot count as progress.
- The teaser is a standalone site handoff with no customer data, telemetry, registration, paid service, publication, or changes to any production checkout. Naming remains reversible.

## Implementation units

### U1. Learn, apply and revisit

Dependencies: none. Create a domain model and storage adapter under `skills/magpie/scripts/recall/`, a service and a CLI, and tests under `tests/`. Start with failing tests. Preserve append-only history, dates, older study links, honest gaps, decision outcomes and private methods. Check no write on ordinary reads, missing or changed sources, concurrency and quarantine lookup.

### U2. Notice interests, consult a faculty and hand off a question

Dependencies: U1. Extend the service and add portable assistant instructions under `skills/magpie/assets/`. Exercise multiple sources, duplicates, firsthand evidence, abstention, switched-off mode, snooze, daily limits, stale replies and a round trip for each assistant. Ordinary visits only propose a short question.

### U3. Open the learning desk

Dependencies: U1 and U2. Create a temporary local launcher, synthetic workbench and offline browser assets in the skill. Check from a clean library through to a return, a changed decision and an outcome. Confirm sample isolation and check the HTTP boundary. Screen review covers real rendered states including a long title and empty history.

### U4. Show the moment an idea comes back

Dependencies: verified story from U1. Create a separate portable teaser package. Animate the mechanism of one fictional choice, show consequences, shift to a different case and let the visitor try again. Keep the product name swappable for private review. Prove keyboard, mobile, slow motion, minimal motion and replay without network requests or lost state.

### U5. Package as one release candidate

Dependencies: all preceding sections. Update README.md, LIBRARY.md, install.sh, manifests, skill routing and companion guides. Exercise upgrades in an isolated home, check packaged files, run the complete suite and review the actual diff. Bundle local launch, site handoff, evidence and field test. No merge, publish, external contact, real installation or timer.

## Verification and human test

Run Ruff, strict mypy, all pytest tests, independent capture discovery, shell syntax, JavaScript syntax, disposable installations, application journeys and browser accessibility and motion checks. Observe rendered desktop and phone frames. Keep raw logs separate. When human testing is authorized, have five learners choose a real decision, then change the scenario. At least three should independently use the idea in the new situation a week later and at least two should show a real change to a decision. Count volunteer returns separately from agent prompts. If only reminders bring people back, investigate the lesson's value before adding more reminders.

## STOP conditions

- Stop before touching personal libraries, publishing, provisioning infrastructure, activating a connector, scheduling work, paying for a service or contacting anyone.
- Stop if an upgrade can only proceed by discarding user work or changing an existing public command or library location.
- Stop for a new decision at twice the approved size, a fix that caused the next finding, or a second review round still blocking the same work. Log the tradeoff before proceeding.

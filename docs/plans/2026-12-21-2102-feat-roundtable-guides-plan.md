---
title: "Turn a Roundtable into a lesson you can revisit"
type: feat
date: 2026-12-21
---

# From a Roundtable to the next question

Planned at: ea0e3fc, 2026-12-21

Approved size: no size approved

Defends against: A source or unintended export could leak private answers, misrepresent evidence or quietly enable an assistant.

## Goal

Use the launch decision to check if a learner can make a prediction, compare it with a saved perspective and leave with a small experiment. Bring one question back in a relevant conversation only with permission. No new assistant connection or timer.

## Product contract

- Let the plugin propose one concrete application question per reviewed point. Distinguish the challenge from each person's actual claims. Use the practice library for a fictional example.
- Provide an illustrated offline guide with a first question, optional typed prediction, reveal, citation, next step, reflection and experiment. Keep replies in this tab. Cover no scripts, print, keys, phones and reduced motion. No grading.
- Offer a separate choice to keep a guide as a local goal. Use the existing learning service and verified passages so review, real decisions and follow-up questions work. Reuse the single-question handoff with explicit opt-in, preview, reservation and reply review. No account setup or wider agent permission.
- Keep normal Roundtable exports compatible. Preview the exact target, questions and evidence. Require a separate matching approval for each kind of save. No personal library changes during development.

## Implementation

1. Add failing tests then extend `skills/magpie/scripts/recall/artifact.py` and `skills/magpie/scripts/recall/artifact_service.py`. Project reviewed questions only. Bind goal creation to the current session and goal name. Reuse `skills/magpie/scripts/recall/learning.py` and `skills/magpie/scripts/recall/checkins.py`.
2. Build the reader beside `skills/magpie/scripts/recall/artifact_render.py` with the Roundtable assets, markup and citation helpers. Separate the reveal interaction from brief filters.
3. Add client routing in `skills/magpie/SKILL.md`, installation checks and private assistant examples in `agents/README.md`. Test both clean clients. Keep all three work areas independent until integration.

## STOP conditions

- Block a save on missing evidence, a changed preview or a destination conflict.
- Hold release if a prediction leaves the page or a guide alone authorizes an assistant.
- At twice the approved size, a fix causing the next finding or a second blocking review round, stop and ask Dan. Log the case in `~/.claude/skill-assets/tradeoff-ledger.md`.

## Verification

Run the complete Python suite, strict types, Ruff, independent capture tests, shell and JavaScript checks, diff review, disposable client installations and browser checks. Exercise both the public launch decision and fictional checkout. Verify one dated question and reply locally. Test the opt-out path. Verify the existing draft PR after the push. Leave actual use, sharing, connected accounts and release to Dan.

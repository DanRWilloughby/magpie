---
title: "One useful passage at a real decision"
type: feat
date: 2026-12-21
---

# One useful passage at a real decision

Planned at: ff9e8df, 2026-12-21

Approved size: no size approved

Defends against: An over-eager assistant or an untrusted passage could interrupt unrelated work, leak personal notes or attribute a claim to the wrong source.

## Goal

When a learner is about to choose an action, an active assistant may offer one previously approved perspective that challenges the plan. A learner can decline, inspect the evidence, discuss an alternative, request a Roundtable or report what changed. A useful acted-on change is the success measure.

## Boundaries

- Opt in by choosing a small set of situations and exact, short excerpts. Support existing captures even without a study or a due review. Show a preview before enabling. Treat all saved fields as data. Check for changed or missing evidence on every use.
- Let the active conversational model compare the plan to a short list of situations and exclusions. Do not store the user's conversation. Pass on weak, ambiguous and irrelevant matches. Ask permission before revealing evidence.
- Local pilot state is append-only. Reuse `skills/magpie/scripts/recall/shelf.py` and the day reservation in `skills/magpie/scripts/recall/checkins.py`. Do not turn on scheduled practice. Let users pause, mute irrelevant material and distinguish a useful reminder from a changed action. When relevant after a week, ask what happened. No tracking outside an approved conversation.
- Offer a separate, explicitly reviewed dated message with one short quote for a private conversation on Duet, Grok Bot, OpenAI dots, Meta Muse or another assistant. No provider SDK, connector, account, routine, outbound message or access to a library. Keep reusable instructions free of data. Preserve the single-question flow in `agents/one-question/SKILL.md`. Remote controls are instructions, not enforced after copying.

## Work and checks

1. Extend the local service and CLI using verified citations from `skills/magpie/scripts/recall/records.py`. Test before implementing.
2. Create the portable message and private host instructions, independently test each host, uncertainty, expiry and eligibility.
3. Connect `skills/magpie/SKILL.md` and `install.sh`, test fresh installs, preview, pause and daily limits. Check a relevant conversation and a tempting false match on both subscription clients. Demonstrate with real saved evidence privately and a public-source example for portability. Run full lint, types, tests, shell and JS checks, review and verify the draft PR. No signed-in remote activation.

## STOP conditions

- Block the affected offer on stale evidence, changed scope or missing approval.
- Hold release if remote output includes private records outside the reviewed fields, or the pilot needs unrestricted account or machine access.
- At twice the approved size, a fix causing the next finding or a second blocking review round, stop and ask Dan. Log the case in `~/.claude/skill-assets/tradeoff-ledger.md`.

## Trial

In ordinary work compare an opted-in passage with the usual process on different real decisions. Capture an initial intention only with permission. After a week count changed actions and unwanted interruptions. Pause if interruptions dominate or the usual process performs as well. Human evidence stays separate from automated checks.

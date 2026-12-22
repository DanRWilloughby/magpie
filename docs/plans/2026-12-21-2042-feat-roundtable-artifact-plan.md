---
title: "A portable Roundtable briefing - Plan"
type: feat
date: 2026-12-21
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# A portable Roundtable briefing

Planned at: 81ab557, 2026-12-21

Approved size: no size approved

Defends against: A source or mistaken export could expose the learner’s private context, misstate someone’s views or run code on a recipient’s device.

## Goal Capsule

**Objective** — A learner can ask the plugin to turn a saved Roundtable into a file a colleague can read, explore and print without an account or network.

**Means** — A checked copy of the reviewed findings, presented in one self-contained HTML document. Start with one actual brief. Keep Desk optional. The learner controls distribution.

### STOP conditions

- A stale or missing source, an unreviewed change or an empty brief blocks that export. Preserve the session and any previous file.
- Stop release if an artifact requires a server, executes captured instructions, fetches data on opening or exposes fields outside the approved preview.
- At twice the approved size, a fix causing the next finding or a second blocking review round, stop and ask Dan. Record the case in `~/.claude/skill-assets/tradeoff-ledger.md`.

## Product Contract

### Requirements

- R1. Recognize an artifact request before other Roundtable commands in `skills/magpie/SKILL.md`. Ask only for an ambiguous selection or missing share approval. Offer a local example using the existing practice library in `skills/magpie/scripts/recall/sample.py`.
- R2. Show every outgoing field, destination and coverage before export. Allow a public title. Exclude raw excerpts, source paths, search terms, profiles, unresolved names, gap reasons, internal IDs, failed calls and unpublished notes. Include only safe public citation links upon opt-in. Do not guess whether the learner's reviewed prose is suitable for distribution.
- R3. Open with a useful takeaway. Let the reader select a person, trace each comparison to the supporting source entries, see when a source was published and find one concrete experiment. Keep attribution distinct from Magpie's interpretation. Preserve partial coverage and unknown dates.
- R4. Use the Magpie bird, ink, sky blue and paper palette and editorial type from `skills/magpie/assets/desk/desk.css`. Make it useful as plain printed pages, on a phone, with reduced motion and when scripts are disabled. No tracking, publishing or silent changes to the library.

## Planning Contract

Reuse `Briefs.show` from `skills/magpie/scripts/recall/roundtables.py` with `Sessions` from `skills/magpie/scripts/recall/roundtable_store.py`. Serialize only reviewed output fields, never the session. The approval token binds the preview to the specific session revision, options, destination and rendered file. Rebuild on export. A change requires another preview. Write exclusively outside the library. Exported copies are independent snapshots and cannot be recalled by forgetting a source. Keep this explicit in the guide.

Use a small renderer boundary, local assets and a CLI. No background agent gets a new permission. Existing assistants can suggest a briefing or use the local instructions after the learner asks. Defer additional formats until the first is useful.

## Implementation Units

- U1. Test the export contract first. Implement the local reader, validation, preview, approval and exclusive file write. Cover private fields, unsupported evidence, changes, untrusted content and non-overwrite. R1, R2.
- U2. Build the document and original illustration beside the existing brand assets. Present a real three-person brief, a partial brief and the fictional example through the same renderer. R3, R4. Can run alongside U1 after agreeing the projection.
- U3. Connect the plugin, documentation, optional assistant instructions and installation checks. Walk the generated files in a browser and run the full gate. R1–R4.

## Verification Contract

Check fixture and public-source files on disk with browser network blocked. Inspect the copy, citation targets, HTML injection resistance, keyboard and narrow screen behavior, printing and no-script reading. Recheck permissions with changed and retired sources. Run the repo-wide Python lint, type checks and tests, capture discovery, shell and JavaScript checks, installer and browser checks and whitespace verification. Review the change before updating the existing 1.0 pull request.

## Definition of Done

Open a working public-source example for Dan. Supply the actual file, show its limits and leave his personal library and sharing decisions untouched. Keep usefulness and release approval with Dan.

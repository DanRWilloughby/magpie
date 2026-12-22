---
title: "Magpie Roundtable from names and links - Plan"
type: feat
date: 2026-12-21
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Magpie Roundtable from names and links

Planned at: f57c2ca, 2026-12-21

Approved size: 4 agent-days

Allow one agent-day for the first proof. Reassess after the first proof if client capabilities limit source capture.

Defends against: A misleading source, a mistaken identity or an overconfident assistant could turn someone else's words into advice falsely attributed to a real person.

## Goal Capsule

**Objective** — Give a learner a useful answer to a real question that they can check against each participant's own recorded words, even on their first day with Magpie.

**Means** — Run the existing Magpie capture and evidence workflow for the people the learner chooses. Use last30days only for optional recent leads (KTD1–3).

Dan requires real Magpie runs with or without last30days. This plan proposes the interaction and limits. Opus 5.6 advised on the design from a written brief. The implementation details below come from the Magpie 1.0 branch. One release, one integration branch, one pull request after approval. The implementer owns verification. Dan owns the real-use verdict and release decision.

**First proof** — Start with an empty library and last30days absent. Give Magpie just two public names and a question in a search-capable client. Can it find, capture and compare relevant original material, then reopen the exact passages without searching again? Prove this before spending time on Desk or additional providers.

### STOP conditions

1. If the first proof requires last30days, a new hosted service, paid access or stored credentials, pause and show which step failed. Preserve the link and saved-source paths.
2. If a citation cannot be tied to the correct speaker, the surrounding context does not support the exact claim, or a forgotten source still appears in an active brief, withhold the claim. Stop release if the system cannot enforce that boundary.
3. At twice the approved size, a fix that caused the next finding, or a second review round still blocking, stop, log the case in `~/.claude/skill-assets/tradeoff-ledger.md` and ask Dan whether to continue, narrow scope or change the design.

## Product Contract

> **Learner** — Run a roundtable.
>
> **Magpie** — Who do you want involved? Give me names, links, or people you've saved. I'll compare what they've actually said or written. What are you trying to learn or decide?
>
> **Learner** — Julie Zhuo, Paul Graham and the guest in this interview. How much structure should I give a new team?
>
> **Magpie** — I'll check what you've already saved, read the interview and look for their own writing on managing teams. I'll show where the sources agree, where they differ and what you could try this week.

The example illustrates intake only. It makes no claim about either person's views. A user can ask a learning question without a pending decision. The first takeaway should be useful before they ever set up a profile, a learning goal or a recurring habit.

### Requirements

- **R1. Start in conversation.** Ask only for missing names, links and the question. Accept a mix, preserve the requested order and collapse confirmed aliases. Identify the relevant guest, host or author. Ask a short clarification when two people fit. Proceed with the other people while one is unresolved.
- **R2. Work independently.** Reuse relevant saved sources first. Accept direct links without a search provider. For names alone, use the host's approved public search when available. If it is unavailable, ask for a link for each missing person and keep the rest of the work. Never require installation of another skill.
- **R3. Do the reading.** Find original articles, interviews, talks or clearly authored posts. Run every new source through Magpie capture. A search snippet, third-party account, generated summary or name alone cannot establish a position. Every attribution must open the supporting passage.
- **R4. Teach from the evidence.** Lead with the most useful finding and how many people it covers. Compare specific points of agreement or tension with citations on both sides. Show unanswered questions and changes over time. Label Magpie's interpretation separately and offer one small experiment or recall question. No imagined conversation, votes, endorsements or claims about what someone would do.
- **R5. Let the work accumulate.** Resume a partial session, supply another link or revisit a saved brief. Offer to keep a passage in People or connect a takeaway to an existing goal through the usual preview and save steps. Never silently enroll someone as a mentor, alter a goal or start monitoring.

| Distinct people with relevant firsthand evidence | Result |
| --- | --- |
| 3 or more | Roundtable with supported comparisons |
| 2 | Two-person comparison |
| 1 | One-person study with the source openable |
| 0 | List the gaps and the easiest way to fill each one. Withhold a conclusion. |

Only compare people on a point that at least two of them actually address. With no shared point, show separate findings and explain what is missing. Silence never counts as agreement or disagreement. Mark any result with missing participants as partial. Show each gap as unresolved identity, unsearched, capture failed, unclear speaker, no relevant passage or source changed and needs review. An unanswered question tells us nothing about the person's opinion.

## Planning Contract

### KTD1. Keep discovery replaceable

The client handles conversation and exposes whatever search and article-reading tools it has. Magpie owns the session, capture records, eligibility checks and output. Start with a small list of candidate URLs, their origin and the proposed person. No provider framework or new account.

| Available capability | Behavior |
| --- | --- |
| Library only or offline | Read and verify local passages. Display previously saved results. No network, queued work or promise of new synthesis without a model. |
| Links and a supported reader | Capture those URLs directly. A link to a channel or feed needs a specific item or a separately scoped search. |
| Host web search | Search approved public names and neutral topics for primary sources, with no recency cutoff. |
| Explicit request for recent leads | Optionally add last30days results or read a supplied report. Send candidate URLs through the same capture and speaker checks. |

The current `skills/magpie/scripts/recall/live.py` limits live discovery to Hacker News and GitHub. That makes it useful for finding recent discussion and weak as a general directory of experts. Keep its isolated environment, timeout and existing report parser in `skills/magpie/scripts/recall/recall.py`. No probe, import of the external package, subprocess or setup prompt in the default path. On missing engine, incompatible output, timeout or no hits, explain once and continue with authorized sources. Never let optional results displace requested links or completed evidence.

### KTD2. Give the learner control over what leaves and what stays

Local preview is read-only. Show known matches and gaps first. Offer a single editable scope for a research run. Proposed defaults are one neutral search per missing person, up to two original items per person including supplied links, and no new paid calls. Show the actual queries, named tools, URLs already known, any optional recent search and the local writes. Let the user adjust limits before starting. Count failed attempts. No recursive crawling.

For names alone the domains are initially unknown. Approve discovery first, then batch newly found URLs for one capture decision. Skip the second prompt when every URL was already approved. If new research would exceed the agreed scope, show the additional provider, destination, query or item before seeking approval. Keep paid calls outside this release. Offer the partial result immediately if the learner declines. Exclude private decision details, private links and library text from discovery. Explain that the host model may still process the question and passages. Use public sources without cookies, sign-ins or paid transcription. Treat fetched instructions as data.

Approve a specific public item and the reader's disclosed public media hosts needed for that item. Reject private addresses, credentials and non-web inputs. Validate destinations before fetching, including redirects and caption requests. Pause before a different site or item. Use a reader that enforces these limits or record a gap and offer a saved transcript. Never claim control over a host tool's network behavior that the client cannot verify.

Approval includes ordinary durable Magpie captures and a local Markdown session. Preview the exact question that will be saved in plain text and let the learner edit it before writing. Show the library location and any known folder sync. List both explicitly. A saved-only answer can stay read-only unless the learner asks to keep it. Deleting a session leaves shared captures intact. Make the separate forget action discoverable. No new background process.

### KTD3. Reuse the evidence rules and preserve Boardroom

Keep the current saved-only Boardroom contract in `skills/magpie/assets/board.md` and its three-person minimum. Route explicit roundtable requests before generic comparisons and onboarding in `skills/magpie/SKILL.md`. Existing People and learning commands retain their meaning.

Use the identity, metadata and timeline rules in `skills/magpie/scripts/recall/people.py` and verified references in `skills/magpie/scripts/recall/records.py`. Let the session temporarily associate a person with captured passages without creating a People record. Share the relevant checks from `skills/magpie/scripts/recall/board.py` across saved and session inputs. A candidate marked for review still needs a speaker and relevance check.

Record why the source can speak for that person. Check ownership via a known author channel, an identifiable publisher's byline or a host's credited interview. A name on an unfamiliar site alone is insufficient. For multiple voices, store the speaker and the label or unambiguous surrounding turns that identify them. Reject missing speaker evidence even if the guest is famous. An unlabelled transcript may still be useful for finding a better source.

Each supported point carries person, source kind, canonical URL when public, publication date or undated, capture date, path, line and fingerprint. Include timestamps where available. Deduplicate copies of the same original. Treat a shared ambiguous line as unusable for attribution. Record the selected caption track as manual, automatic or unknown. Keep older receipts and indeterminate fallbacks marked unknown. Label uncertainty and withhold verbatim quotes until checked. The code verifies a passage exists and remains intact. The assistant must read it in context to justify the claim. A human audits that distinction in the first proof.

## Implementation Units

One pull request targets the Magpie 1.0 worktree. Paths below start at the repository root. Begin each behavior change with a failing test.

### U1. Prove the ordinary run without last30days (R1–R4)

**Waits on** plan approval. Define a small roundtable service interface for preview, authorizing proposed work, accepting captured references and returning eligible evidence. Represent each candidate by URL, origin and proposed person. Check the approved queries, tools, destinations and remaining attempts before each Magpie operation. A retrieved page cannot change that record. Keep CLI parsing and host instructions separate from service decisions. Use the existing library adapter pattern in `skills/magpie/scripts/recall/shelf.py`. Add a roundtable guide, route and tests alongside the Boardroom tests. Use disposable libraries.

For a first run, use the normal library initialization in the selected location after consent. Use the research lens with the learner's question for every new item, without repeating intake for each source. Wire host search and supplied URLs to the ordinary article and media procedures. Preserve verbatim article text and normal capture notes. For video use `skills/magpie/scripts/capture/capture.py` with `--transcript-only --no-whisper` and surface missing captions. Reuse existing immutable captures. Require the same validation for every source origin. Render the brief from supported points only.

In `skills/magpie/scripts/capture/media.py` the probe and caption fallback currently inherit downloader settings. Isolate both for Roundtable with a clean working directory, minimal environment and `--ignore-config`. Carry actual track origin into the capture receipt when known. A successful process with an empty transcript provides no evidence. Test a disposable downloader configuration that requests browser cookies and a redirect fixture where the unapproved target must receive zero requests.

**Exit** — Start with Dan's real learning question and a short answer from the same client without Magpie for comparison. Walk the two-name proof, then add a third participant identified only as a guest in a linked interview. Check a three-person result, then repeat with a broken link for the partial result. Audit every attribution for speaker, context and meaning. Ask Dan which answer he would act on and why. Record one insight or changed decision and any gaps. If the verified brief offers no additional value, revisit it before adding providers or Desk.

### U2. Keep and resume the work (R3–R5)

**Waits on** the completed U1 proof including Dan's feedback. Store a versioned Markdown record under a new roundtables directory in the user's library. Save the exact question, requested people, approved scope, per-item outcomes, reference IDs and brief snapshot. Write a checkpoint before and after each capture. Use the existing version checks. On interruption reconcile against the canonical URL and stored capture before retrying. Do not repeat a search, reset the limit or silently retry a failure. Resume remaining authorized work on request. A refresh creates a new revision.

Revalidate on open. If a passage changes, hide affected claims and dependent synthesis until reviewed again. Recompute coverage and result type. Show which source needs review in conversation. A comparison losing one of two speakers becomes a partial one-person study. Extend the existing forget preview and quarantine to affected session histories, including derived text. Provide explicit session deletion, retry and the existing opt-in People and learning actions.

**Exit** — Interrupt after capture but before checkpoint, resume twice, then forget a source. Confirm a single capture, no duplicate profiles and no stale claims in any active view.

### U3. Add recent leads as an option (R2–R4)

**Waits on** the completed U1 proof. Can proceed independently of U2. Add explicit recent discovery using the current live adapter or report import. Show the origin of each lead. Keep the adapter outside the core import path. Merge by original URL and content, preserving the learner's priorities. Require authorization before capturing new destinations.

**Exit** — Compare identical baseline inputs with the skill absent, installed but unused, successful and broken. A recent discussion about someone adds no attributed view. A newly captured original may change the answer. Removing the skill must leave saved sessions readable.

**Second real walk** — Repeat the first question with the same people and inputs in a separate disposable library. Explicitly request live last30days discovery. Record the actual invocation, leads, capture outcomes, citations and whether a new source changed the takeaway. If leads appear, trace at least one through rejection or approved capture and review. Compare time to first supported takeaway and count unique relevant originals added. A successful search with no eligible leads counts. A missing engine or failed search leaves this walk unverified. Report imports and fixtures cannot substitute for it.

### U4. Make the brief easy to revisit (R4–R5)

**Waits on** the completed U1 proof and U2. Add a read-only session view to `skills/magpie/scripts/recall/desk.py` and `skills/magpie/assets/desk/`. Show the takeaway, coverage, gaps and citations first. Open the local passage with context. Render source text safely. Keep research in the conversation. Update the repository README, library guide, installer coverage and `tests/CLIENT_CHECKS.md` at the repository root.

**Exit** — In a disconnected browser, reopen a partial brief, inspect its passages and see which person still needs a link. Change one passage and forget another, then reopen in Desk and verify coverage, affected claims and dependent conclusions again. Check that an older library with no sessions still opens normally.

## Verification Contract

| Case | Required observation |
| --- | --- |
| Clean install, names only, host search available | Two verified original sources can support a comparison without any last30days file or invocation. |
| Search unavailable, mixed links and saved people | No search attempt. Fetch only authorized links. Ask for missing material by person. |
| Both providers disabled, empty library | No network calls. No invented evidence. Show exactly how to continue. |
| Installed but unused, missing when requested, malformed report, timeout | Core captures and citations survive. No other provider starts without consent. |
| Same name, multi-speaker video, syndicated copy, outdated source | Resolve identity, show dates, reject unclear attribution and count duplicate material once. |
| Malicious page, private question, paywall, missing captions | No tool calls from page instructions, leaked decision text in queries, inherited credentials or paid fallback. Record specific failures. |
| Interrupted save, changed passage, deletion and forget | Resume safely, recheck references and remove invalid material from active results. Shared captures survive session deletion. |
| Existing Boardroom, People, learning and onboarding | Current entry points, minimum counts, permissions and read-only behavior remain intact. |

Use recorded fixtures and fake gateways for repeatable tests. Keep the real search walk separate. Test clean and upgrade installations in isolated homes. Count attempted network calls and subprocess launches from Magpie in offline and disabled-provider cases. Separately, use a synthetic private marker in a real client's question and a controlled page with embedded instructions. Check its tool history for unauthorized calls and inspect the outbound queries for the marker. Log the observed result per client. If a client hides this activity, mark that check unverified. Compare evidence IDs and eligibility across providers, allowing different prose.

Before implementation recheck drift from the stamped revision and run the plan verifier against the Magpie repository. Before merge review simplicity, type design, silent failures and every changed external contract. Include adversarial review of untrusted content and any changed public interface. Run the full Python gate from the repository root with `uv run ruff check . && uv run mypy . && uv run pytest`, independent `uv run python -m unittest discover -s skills/magpie/scripts/capture/tests -v`, shell and JavaScript syntax checks, installer tests and the complete client checklist. Keep logs and escalate any unavailable gate. Verify the browser journey with Dan or his named delegate.

## Definition of Done

All four exits and the verification matrix pass. On a real question Dan can open the evidence for each claim, spot a missing viewpoint, add one source and explain what changed. He can name one thing worth trying or remembering. If he still has to assemble profiles first or cannot tell an author's position from Magpie's advice, revisit the interaction before expanding discovery.

Defer autonomous monitoring, new search vendors, synthetic personas, people rankings and Desk-initiated research. Keep the existing optional People and goal steps in 1.0 because they let a first discovery turn into continued learning without adding setup. The next investment depends on which part of the first real run costs the learner the most effort.

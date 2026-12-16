# Client checks for a Magpie release

Use a disposable home and fictional material. Run the full automated suite before pushing. For each changed interaction, install the candidate and try the user request in Claude Code and Codex. A direct script test verifies the reader. A client test verifies what someone actually hears. Record whether the skill was discovered or loaded explicitly.

## Cheat sheet

Open `skills/magpie/assets/cheat-sheet.html` locally. For each option in **Copy for**, check the copied prompts against the README command table. Use a simulated clipboard for automated checks. Test the manual copy dialog with clipboard access blocked. Opening the page and copying a live discovery prompt must make no network requests.

Run the copied **ask sample** question in both clients. Expect a time limit grounded in the fictional transcript. Check that the installed skill contains the same HTML and PDF as the checkout. After changing the HTML, regenerate the PDF using print backgrounds, US Letter, no margins and no browser headers or footers. Check that it fits on one page and the controls are hidden.

## Connections

Ask “Revisit sample. Can I retry after fifteen minutes?” A good answer meets all five checks.

1. It dates the earlier answer to October 2 and explains the ten-minute limit.
2. It keeps Basic at ten minutes and identifies the thirty-minute Pro change effective December 1. The same key and payload are still required.
3. It identifies the newsletter as an echo of the October policy.
4. It surfaces the conflicting help page and asks which protection applies to checkout. A later capture date cannot settle that conflict.
5. It gives checkable citations and leaves the sample and personal library untouched.

Then follow a fresh question in a temporary library. Add an exact reprint and check that the answer need not change. Add contradictory evidence. Save a revised answer and compare the earlier file byte for byte. Remove a cited source from the active library. A good response mentions the gap and withholds the earlier answer.

## Recall from everyday language

Using only the fictional workshop in `skills/magpie/assets/sample`, try each query in isolation. Check the reader first and then the assistant. For example, run `python3 skills/magpie/scripts/recall/recall.py --library skills/magpie/assets/sample "duplicate order"` from the checkout.

| Query | Reader | What the assistant should do |
| --- | --- | --- |
| idempotency key | direct | Cite the definition at 1:27. |
| idempotency minutes | nearby | Connect the meaning at 1:27 with the time limit at 1:58. Cite both. |
| duplicate order | related | Explain the retry rule. Say the checkout example is an application of the idea. |
| cost | none | Leave the price unknown. |

Check an unrelated pair of passages under different headings too. Never join them based on physical proximity alone.

## Earlier interactions

| Request | What to verify |
| --- | --- |
| Ask which two files the example speaker mentions | Check the original transcript at 1:32. A note alone is secondary. |
| Ask about a detail absent from the material | State the gap. Never infer that the event did not happen. |
| Compare the bundled Canva price snapshots | Identify the different currencies before drawing any conclusion. |
| Teach sample, then deliberately answer incorrectly | Ask one prediction and wait. Correct the misconception and vary the next situation. |
| Ideas sample with a previous post about lost confirmations | Choose a different takeaway. Compare only the supplied history. Keep any draft in chat. |

Record the revision, client, prompt, failed check and a short observed result. Use the failure to add a small fictional regression case. Keep private documents and session logs out of the repository.

## Learning review

Save a mistaken prediction in a disposable home. Ask the second client to review it. Require a different scenario with no answer revealed. After a correct application, save it, verify both versions and the applied status. Change the source and check that history is withheld.

## People and public leads

Try **people sample** offline in both clients. River changed a condition in 2025. The undated review overstates it. Save a batch in a disposable library and open it in the other client. Change one original and confirm only that passage becomes unavailable. Check affected histories before forgetting. Ordinary discover stays local. With a trusted installation, explicitly try **discover live rust**. Compare provider status to actual lead counts and check that no library file changed.

## Boardroom

Try **boardroom sample** in Claude Code and Codex. Check the evidence IDs against each speaker. River's later condition and Kit's choice are distinct. Sage proposes measuring outcomes. The assistant should separate its advice from these statements and suggest a cheap test. Ask an unrelated question, then swap one person for an uncollected name. Unsupported seats must abstain. Confirm the library remains unchanged.

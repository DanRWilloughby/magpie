![Magpie. Learn from anything. Build on everything. A magpie flies over a red train.](assets/magpie-hero.jpg)

# Magpie 1.0

Magpie is a free skill for Claude Code and Codex. Give it a video, podcast, article or PDF and it saves the source and a note as plain Markdown in your own folder. Later you can ask it a question, practice what you learned, compare what different people said, or check how a decision turned out. Answers point back to the line they came from. When nothing you saved covers the question, Magpie says so.

**[See it on the website](https://danbuiltthis.com/magpie)** · **[Try it in two minutes](#try-it-in-two-minutes)** · **[Install](#install)** · [Cheat sheet (PDF)](skills/magpie/assets/cheat-sheet.pdf) · [Interactive cheat sheet (HTML)](skills/magpie/assets/cheat-sheet.html) · [What changed](#whats-new-in-magpie)

| | What it does | Say |
| --- | --- | --- |
| **Capture** | Saves the source once. You pick what it is to you: learn, research, steal, rival or content. | `/magpie <link or file>` |
| **Ask** | Finds the passage that answers your question, with the timestamp or line. | `/magpie ask sample` |
| **Follow** | Compares new reading with your last saved answer. | `/magpie revisit sample` |
| **Practice** | Asks about the idea in a new situation, then shows you the original. | `/magpie desk sample` |
| **Roundtable** | Brings several people's own words to one question and shows who's missing. | `/magpie run a roundtable` |
| **Decide** | Keeps a decision with the passages behind it, so you can come back to the result. | `/magpie apply` |

In Codex, use `$magpie`. The commands that end in **sample** use a fictional library and save nothing to yours.

![How Magpie works. Capture a source, pick a lens, keep it in your Markdown library, then ask, practice, run a roundtable or decide. What you save goes back into the library.](assets/magpie-architecture.svg)

## Why you'd use it

You read how to freeze a bird in flight. A week later a train goes by. You want the number on the engine sharp and the trees behind it streaked. What would you do with the camera?

Magpie keeps the passage you saved, asks a different question later and lets you check your answer against the original line. When the idea changes a real decision, you can come back and see how that decision turned out.

Open a visual learning desk or use Claude Code and Codex with the same local Markdown library. Your existing captures, lessons, people and questions still work.

## Try it in two minutes

Double-click **Try Magpie.command** on a Mac with Python 3.9+, or run this from the checkout on macOS or Linux.

```bash
python3 -B skills/magpie/scripts/recall/desk.py --sample
```

The browser opens a fictional library. Answer a question before looking at the original. Then try a different decision, consult a saved perspective and check the result. Close the desk with Control-C in the terminal. The sample disappears and your personal library stays untouched. A browser-only [photography exercise](teaser/index.html) also works directly from the checkout.

![The Desk asks how you would photograph a passing train, before showing the source.](assets/desk-question.png)

Answer first. Then the Desk puts your words beside the original passage and asks what stuck.

![Your answer sits above the original passage, with its file and line number. You choose when to try again.](assets/desk-answer.png)

## Start with your own question

Run `python3 -B skills/magpie/scripts/recall/desk.py --library "$HOME/Documents/Magpie"` with an existing library, or substitute its full path. Set up an empty library with **init** if needed. Only open the local address on your own computer.

- **Pick something you want to do.** Choose a line from a saved source, paste an excerpt or reuse a lesson. Put the questions in order and leave a gap where a source is missing.
- **Let an interest emerge.** Choose which files to compare. Inspect the matching lines, mute a suggestion or turn it into a goal. Selecting sources and enabling check-ins are separate choices.
- **Try it again.** Make a prediction. Compare it with the source. When you need help, the question comes back sooner. A practice rating only records your judgment.
- **Use it.** Consult people whose words you saved. Record an earlier plan, a decision, the test and eventually the result. Keep a useful method with an exception.
- **Give an assistant one question.** Check-ins start off. Once enabled, a local visit may surface one question. For Duet or Grok Bot you can review and copy a dated question by hand, then bring your answer back for review. No account connection, timer or library upload. See the [private handoff](agents/README.md).

<img src="assets/desk-decision.png" width="560" alt="A saved decision with the earlier plan, an objection, a test and the two passages behind it. It is waiting for an outcome.">

Read the [personal learning guide](skills/magpie/assets/learning.md) for the chat commands, records and safeguards.

## Use a skill client

On GitHub, open the HTML file above and choose **Download raw file**. Open the saved file in your browser. Choose **Copy for**, click a prompt, then paste it into your assistant. The page only copies text. If the browser blocks copying, select the prompt in the dialog and copy it manually.

| Where you’re working | Choose | Try this |
| --- | --- | --- |
| Repository root, without installing | Local checkout | `Read skills/magpie/SKILL.md from this checkout and run desk sample` |
| Claude Code with the local skill | Claude Code | `/magpie desk sample` |
| Claude Code with the marketplace plugin | Claude plugin | `/magpie:magpie desk sample` |
| Codex with the local skill | Codex | `$magpie desk sample` |

Try **boardroom sample** to see three fictional perspectives on one decision. Try **teach sample**, **review sample**, **people sample**, **revisit sample** or **ideas sample** to explore without using your own library. **Discover live** sends a public search query only when you run it.

For a browser-only exercise, download and open the [offline lesson](skills/magpie/assets/lesson.html). Predict what happens when two recordings share a destination, then check your answer. No assistant or account needed.

## Bring back a passage while you work

In a private Claude Code or Codex chat, tell Magpie **“Bring back useful things I saved as we work.”** The decision companion starts off. Magpie suggests a few situations from your saved sources, including when to stay quiet. Review the exact quotes, questions and citations before turning it on. You can start with one capture or a previous learning guide. No course or practice check-in is required.

Suppose you say, “The receipt never arrived, so I’ll place the order again.” Magpie might ask, “Want a saved passage before you try that order again?” Say yes for the source, a reason to question it and one thing to try. Or pass and keep working. Reloading the order history should get no interruption. You can also ask for a [Roundtable](#run-a-roundtable).

Say **“Record that it changed my plan”** if it did. After a week, a similar choice can prompt a question about what you actually did. **“Mark that irrelevant”** mutes the suggestion. **“Pause the decision companion”** stops future offers. You can invite it into a new conversation with the same opening request.

The [companion](skills/magpie/assets/decision.md) shares one daily offer with learning check-ins across both clients. It works in the active conversation only. Your assistant sees the selected material. Magpie stores the approved selection, offers and any feedback you choose to record locally. To take one passage to Duet, Grok Bot, OpenAI dots, Meta Muse or another private chat, [review and copy a dated message](agents/decision-companion/README.md) yourself.

## Revisit something you learned

Try `/magpie review sample` or `$magpie review sample`. The fictional example asks you to apply a retry rule to a booking.

For a real lesson, explain your prediction and say **save lesson**. Use **review** later to see which concepts need practice. Pick one and answer a new question before seeing earlier feedback. Say **save this attempt** to keep it. Each saved attempt gets a separate Markdown file. Review runs on demand. There are no automatic reminders.

## Follow a person's thinking

Try **people sample** to see how River changed their mind about retrying orders. **Collect for NAME** previews passages across saved articles and interviews. Approve the ones to keep, then use **person NAME** to compare dated statements, secondhand accounts and gaps.

**Discover live rust** explicitly sends the public query “rust” to the optional [last30days](https://github.com/mvanhorn/last30days-skill) engine. It requests Hacker News and GitHub in a temporary home without inherited credentials. For live search use Python 3.12+ with last30days v3. Install a trusted copy separately under `~/.agents/skills/last30days` or `~/.claude/skills/last30days`. Search results are leads. Check the original before adding a passage. All other People commands work offline with saved sources.

## Run a roundtable

Say **Run a roundtable**. Magpie asks who to involve and what you want to learn. Mix names, links and people you already study. For a quick example, open **Roundtables** in the practice desk and follow one citation into the fictional source.

Magpie checks your library first. If you want new research, review the public queries, links and what will be saved. A search-capable client can find original sources from names alone. Without search, supply links or use your existing captures. The reader accepts public HTTPS articles and English captions on supported YouTube videos. Inaccessible pages and unclear speakers leave visible gaps.

Every attributed point has a saved passage. The brief separates the evidence from Magpie’s suggested experiment. Ask to add a source or resume later. **Roundtables** in Desk shows saved results offline. The private question and brief stay in your chosen Markdown library. The client model can process them during the conversation.

![A saved roundtable in the Desk. Three fictional people, one takeaway and a test to try.](assets/desk-roundtable.png)

[last30days](https://github.com/mvanhorn/last30days-skill) is optional. Ask for recent leads to add Hacker News and GitHub results. Each candidate still needs an approved capture and a speaker check. Read the [Roundtable guide](skills/magpie/assets/roundtable.md) for scope, retries and removal.

### Learn from the decision

Say **“Teach me this roundtable”** or **“Turn this roundtable into a learning guide.”** To try a fictional checkout decision, use `/magpie:magpie guide sample` in the Claude plugin or `$magpie guide sample` in Codex.

Review the questions, sources and destination before saving the offline guide. Predict what you’d do, reveal one person’s view and check the citation. What would change your mind? Choose one small experiment. Anything you type in the guide stays in that tab.

For a saved Roundtable, **“Keep this guide for practice”** previews a separate local goal. Once you approve it, try **next question** or **apply**. Check-ins stay under your control. [How to keep a guide](skills/magpie/assets/guide.md) · [Ask Duet or Grok Bot one question](agents/README.md)

### Make a brief for your team

After a saved Roundtable, say **“Turn this roundtable into something I can share with my team.”** To try it with a fictional checkout decision, use `/magpie:magpie artifact sample` in the Claude plugin or `$magpie artifact sample` in Codex.

Magpie shows you the destination and everything your team would see. Your question becomes the title unless you give it a public one. Check the wording for private details. Public HTTPS links are optional. Raw passages and search queries stay out of the file.

Approve the preview to save one HTML file. Open it offline, filter by person, follow the numbered citations or print it. Your colleagues need only a browser. You decide who gets a copy. Forgetting a source later cannot recall that copy. [How the preview and export work](skills/magpie/assets/artifact.md)

## Bring three perspectives to one decision

Try `/magpie boardroom sample` or `$magpie boardroom sample`. Three fictional sources disagree about what checkout should do after an order times out. See what each actually said, where it applies and what to test first.

For your own decision, choose at least three saved people and ask **boardroom compare**, **boardroom debate** or **boardroom advice** followed by their names and your question. The local reader checks passages. Your assistant explains the tradeoffs and cites the sources. A seat can stay empty when evidence is missing or unclear. Boardroom runs on demand and saves nothing.

## Ask about something you saved

**Try it before saving anything.** Run `/magpie teach sample` in Claude Code or `$magpie teach sample` in Codex. A fictional workshop explains how to retry a request without placing the same order twice. The assistant asks what you think happens when one detail changes. The sample never reads your personal library.

Use `/magpie` in Claude Code or `$magpie` in Codex. Try these after saving a talk.

- **Ask** “Which two files did the speaker say I need to run the model? Show the timestamp.”
- **Teach** “Explain the parameters file so I can follow a developer conversation.” You can also paste a phrase directly. Predict the outcome, then explain it back in your own words.
- **Quiz** “Give me a different situation where that matters.” The assistant waits for your answer before giving feedback.
- **Discover** “Compare what I saved about inference with this last30days report.” Give it the path to a saved agent JSON file. Results stay separate from your reading. No automatic search or import.

To try retrieval without installing, run this from the checkout. Look for the passage at **1:32** in the example transcript.

```bash
python3 skills/magpie/scripts/recall/recall.py --library examples "parameters file"
```

The reader first looks for all query words on a single line of Markdown or plain text under `raw/`, `notes/` and `rivals/`. It skips hidden folders, links, capture metadata and binary documents. It reports unreadable files and returns up to eight passages by default. Use `--limit 20` for more. Add `--report path/to/report.json` for a last30days agent export (schema 1.3). The assistant interprets the results. Search itself runs offline and saves nothing.

When a search misses, the reader checks up to five lines together in one section of one file. It keeps the original passages and timestamps separate. If that misses too, it can suggest a related technical phrase. Built-in hints cover a few English phrases about duplicate requests, simultaneous changes and cache expiry. Use `--also` to specify a different phrase for any subject. These suggestions never count as direct matches or change a followed topic.

Try **ask sample** with “Did the speaker mention a duplicate order?” The transcript describes a retry. Applying it to an order is an analogy. Ask how long the key lasts and look for both 1:27 and 1:58.

```bash
python3 skills/magpie/scripts/recall/recall.py --library skills/magpie/assets/sample "idempotency minutes"
python3 skills/magpie/scripts/recall/recall.py --library skills/magpie/assets/sample --also "idempotency" "repeat purchase"
```

## What changed since last time?

Try `/magpie revisit sample` in Claude Code or `$magpie revisit sample` in Codex. A fictional service changes its retry policy. A newsletter repeats the old rule and a help page disagrees. Ask whether it is safe to retry an order after fifteen minutes. The sample stays separate from your library.

1. **Follow** “Is a retry after fifteen minutes safe?” Save an answer from your library with its supporting references. Magpie gives you a topic name, such as `retries`.
2. Save new reading as usual. Ask **revisit retries** to compare with your last saved answer. Ask **topics** to see the names.
3. Say **save this update** to keep a new version. **Unfollow retries** quarantines the history while preserving the original reading.

This is an on-demand comparison of saved text. It runs no background searches. The reader detects changes in wording. The assistant interprets the evidence and flags unresolved disagreements. [See the library format](LIBRARY.md#following-a-question).

## Write from a lesson

Try `/magpie ideas sample` in Claude Code or `$magpie ideas sample` in Codex. Pick an angle and say “brief 2” or “tweet that.” This uses the fictional workshop and keeps your draft in chat.

With your own library, use **ideas** to look across recent captures and an older source. **Brief** turns one angle into a question, supporting evidence, a counterargument and possible openings. **Tweet** works straight from a passage or lesson. Share past headlines or posts in the conversation for a repeat check. Magpie only compares the examples you supply. It never posts for you.

Preview the source selection offline from the checkout with `python3 skills/magpie/scripts/recall/recall.py --library examples --ideas`. The reader returns starting passages. Your assistant reads the surrounding context to develop each idea.

## Install

For a local checkout, choose one install command on macOS or Linux with Bash and Python 3.9+. The default installs for Claude Code. Both clients can use one library.

```bash
./install.sh
./install.sh --client codex
./install.sh --client both
```

Both cheat sheets come with the skill in its `assets/` folder. Restart the client. Try `/magpie demo` in Claude Code or `$magpie demo` in Codex. Ask Magpie to run doctor, then start. Local skills go under `~/.claude/skills/magpie` and `~/.agents/skills/magpie` respectively. The installer leaves a previous skill copy outside the skills folder and prints its location. It refuses linked installations.

To install from GitHub, choose one of the options below. A client that copies only the skill folder can set up its own library by running Magpie's `init` command.

```bash
# Claude Code plugin marketplace
/plugin marketplace add DanRWilloughby/magpie
/plugin install magpie@magpie

# skills.sh
npx skills add DanRWilloughby/magpie --skill magpie

# or clone it
git clone https://github.com/DanRWilloughby/magpie && cd magpie && ./install.sh
```

When using the Claude plugin, use the namespaced command `/magpie:magpie init`. A standalone copy also includes `scripts/init.sh`. Run it with Bash from the skill folder. Setup adds missing files and keeps existing personal edits.

Not just video URLs — audio files and podcast URLs go through the same capture engine (frames skipped automatically), and PDFs, slide decks, and images get filed and read directly (decks convert to PDF — automatic if LibreOffice is installed, or a one-click export from PowerPoint/Keynote).

Your library lands at `~/Documents/Magpie`. To change it, set `MAGPIE_LIBRARY` to the same absolute path during setup and inside both clients. Setup copies existing rules into the missing client file once. If you later edit CLAUDE.md or AGENTS.md, keep any shared rules in sync. Finish manual note and queue edits in one client at a time.

Media capture reserves one destination at a time. Keep any unexpected files and use a fresh destination if recovery is needed. [Read how retries work](LIBRARY.md). Without captions, the Python CLI can upload audio if a transcription key is configured. Pass `--no-whisper` for local processing. The skill asks before using external transcription.

## Why this exists

What makes a source worth keeping?

**Watch-then-discard.** The agent watches the video, answers your question brilliantly, and the workdir gets deleted. Next week you ask about the same video and it starts from zero. The capability was never the problem. Keeping is the problem.

**The bookmark graveyard.** You saved 400 bookmarks because saving feels like knowing. A bookmark is a URL and a pang of intention. Nothing was extracted, so nothing compounds.

**The next decision.** The wording changes. The stake changes. The useful part is recognizing which idea still applies, then seeing what happens when you use it.

## How it works

See [the diagram at the top](#magpie-10) · [Visual tour and command reference](HOW-IT-WORKS.html) · [Library layout](LIBRARY.md) · [Example sources](examples/)

Two axes, one command.

**Axis 1 — what the thing is** (video, article, website, product, thread, file). Magpie picks the capture adapter. Mechanics, solved for you.

**Axis 2 — what the thing is *to you*.** That's the lens, and it changes everything about the output:

| Lens | You're saying | You get |
|---|---|---|
| **Learn** | "distill this" | Takeaways that change how you'd act |
| **Research** | "evidence toward my question" | Cited findings, a verdict |
| **Steal** | "I admire this craft" | The replicable playbook |
| **Rival** | "this is a competitor" | A living dossier that diffs itself over time |
| **Content** | "teardown, then help me post" | Hook analysis, angles, an optional drafted reply in your voice |

The same URL can be steal or rival. The relationship decides, and only you know the relationship.

Rival is the one I built Magpie for. Every competitor gets one living dossier — positioning in their words, features against yours, pricing, what to counter and what to adopt. Re-capture next quarter and it tells you what changed on their pricing page.

## What you end up with

Magpie keeps captures, notes, competitor snapshots, followed questions, lessons and people in your [local library](LIBRARY.md). Run **digest** for a recap. **Forget** previews an item and any affected histories before moving them to quarantine. **Unfollow**, **retire lesson** and **retire person** set individual histories aside and keep the underlying sources.

## What's new in Magpie

**1.0** lets you practice a lesson, bring sources to a roundtable, save a decision and come back to see what happened. An optional companion can suggest one check-in. You choose what to share and when. A hosted assistant still needs a separate connection.

| Version | Changes on main |
| --- | --- |
| [1.0](https://github.com/DanRWilloughby/magpie/pull/10) | Set goals, practice on the Desk, check a roundtable against the original passages and follow up on a decision. |
| [0.8](https://github.com/DanRWilloughby/magpie/pull/8) | Compare, debate or get advice on one decision using three or more saved perspectives. |
| [0.7](https://github.com/DanRWilloughby/magpie/pull/7) | Build dated profiles and optionally discover new public sources through last30days. |
| [0.6](https://github.com/DanRWilloughby/magpie/pull/6) | Save a learning attempt and apply the lesson in a new scenario. |
| [0.5.1](https://github.com/DanRWilloughby/magpie/pull/5) | Find nearby passages and distinguish direct answers from related examples. |
| [0.5](https://github.com/DanRWilloughby/magpie/pull/4) | Follow a question and compare new evidence with the last saved answer. |
| [0.4](https://github.com/DanRWilloughby/magpie/pull/3) | Develop angles, briefs and short drafts from reading. |
| [0.3](https://github.com/DanRWilloughby/magpie/pull/2) | Ask, learn, take a quiz or compare saved research with your sources. |
| [0.2](https://github.com/DanRWilloughby/magpie/pull/1) | Share a library across clients and protect captures during retries and upgrades. |

## The original v0.1 release

- [x] **The shape** — this README, the architecture, and a visual tour ([HOW-IT-WORKS.html](HOW-IT-WORKS.html), download and open in a browser)
- [x] **The library** — the file contract ([LIBRARY.md](LIBRARY.md)) + a pre-populated [example library](examples/) you can poke through
- [x] **The capture engine** — caption-first video capture in seconds, chapter-aware frames, cost receipts ([read it](skills/magpie/scripts/capture/))
- [x] **The lens system** — same capture, different output: learn, research, steal, rival, content ([read it](skills/magpie/SKILL.md))
- [x] **Rival dossiers** + the diff demo — a real teardown, live capture vs a nine-month-old baseline ([read it](examples/rivals/canva.md))
- [x] **Maintenance verbs** — doctor, forget, digest + the voice seam ([read them](skills/magpie/SKILL.md))
- [x] **v0.1** — install via plugin marketplace and skills.sh (see [Install](#install))

## What stays local

The library needs no Magpie account or hosted database. The reader searches local files. Your assistant may process material you share with it. Fetching a link, using external transcription and running **discover live** can send data to other services. Writing commands leave drafts in chat.

## License

MIT. Take it, fork it, make it yours.

> *See something shiny? Take it home.*

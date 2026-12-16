# Magpie 0.8

> *Magpies don't just admire shiny things. They take them home.*

![Magpie architecture](assets/magpie-architecture.svg)

Your AI reads everything and remembers nothing. Claude can watch a video now, read a competitor's whole site, tear through a 40-page article. Then the session ends and all of it is gone.

Magpie fixes that. Everything you feed it lands in a plain-markdown library you own, processed through a lens that matches *why* you're consuming it. The library stays on your machine. Your assistant and optional transcription service may process the material you give them.

**Try it in two minutes.** Download and open the [offline lesson](skills/magpie/assets/lesson.html) in a browser. Predict what happens when two recordings share a destination, check your reasoning and take a writing idea away. It uses invented material and needs no account.

The existing skill name `magpie`, configuration variables and library location stay the same.

## Revisit something you learned

Try `/magpie review sample` or `$magpie review sample`. The fictional example asks you to apply a retry rule to a booking.

For a real lesson, explain your prediction and say **save lesson**. Use **review** later to see which concepts need practice. Pick one and answer a new question before seeing earlier feedback. Say **save this attempt** to keep it. Each saved attempt gets a separate Markdown file. Review runs on demand. There are no automatic reminders.

## Follow a person's thinking

Try **people sample** to see how River changed their mind about retrying orders. **Collect for NAME** previews passages across saved articles and interviews. Approve the ones to keep, then use **person NAME** to compare dated statements, secondhand accounts and gaps.

**Discover live rust** explicitly sends the public query “rust” to the optional [last30days](https://github.com/mvanhorn/last30days-skill) engine. It requests Hacker News and GitHub in a temporary home without inherited credentials. For live search use Python 3.12+ with last30days v3. Install a trusted copy separately under `~/.agents/skills/last30days` or `~/.claude/skills/last30days`. Search results are leads. Check the original before adding a passage. All other People commands work offline with saved sources.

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

Restart the client. Try `/magpie demo` in Claude Code or `$magpie demo` in Codex. Ask Magpie to run doctor, then start. Local skills go under `~/.claude/skills/magpie` and `~/.agents/skills/magpie` respectively. The installer leaves a previous skill copy outside the skills folder and prints its location. It refuses linked installations.

For the distributed version, choose one of the following alternatives. A client that copies only the skill folder can set up its own library by running Magpie's `init` command.

```bash
# Claude Code plugin marketplace
/plugin marketplace add DanRWilloughby/magpie
/plugin install magpie@magpie

# skills.sh
npx skills add DanRWilloughby/magpie

# or clone it
git clone https://github.com/DanRWilloughby/magpie && cd magpie && ./install.sh
```

When using the Claude plugin, use the namespaced command `/magpie:magpie init`. A standalone copy also includes `scripts/init.sh`. Run it with Bash from the skill folder. Setup adds missing files and keeps existing personal edits.

Not just video URLs — audio files and podcast URLs go through the same capture engine (frames skipped automatically), and PDFs, slide decks, and images get filed and read directly (decks convert to PDF — automatic if LibreOffice is installed, or a one-click export from PowerPoint/Keynote).

Your library lands at `~/Documents/Magpie`. To change it, set `MAGPIE_LIBRARY` to the same absolute path during setup and inside both clients. Setup copies existing rules into the missing client file once. If you later edit CLAUDE.md or AGENTS.md, keep any shared rules in sync. Finish manual note and queue edits in one client at a time.

Media capture reserves one destination at a time. Keep any unexpected files and use a fresh destination if recovery is needed. [Read how retries work](LIBRARY.md). Without captions, the Python CLI can upload audio if a transcription key is configured. Pass `--no-whisper` for local processing. The skill asks before using external transcription.

## Why this exists

Three failure modes, and I kept hitting all of them.

**Watch-then-discard.** The agent watches the video, answers your question brilliantly, and the workdir gets deleted. Next week you ask about the same video and it starts from zero. The capability was never the problem. Keeping is the problem.

**The bookmark graveyard.** You saved 400 bookmarks because saving feels like knowing. A bookmark is a URL and a pang of intention. Nothing was extracted, so nothing compounds.

**47,000 loose skills.** The ecosystem's answer to everything is another skill to install. Curation beats volume. A small set that works as one system outperforms a pile that doesn't know itself. Magpie is one front door.

## How it works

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

Rival is the one I built Magpie for. Every competitor gets one living dossier — positioning in their words, features against yours, pricing, what to counter and what to adopt. Re-capture next quarter and it tells you what changed on their pricing page. Nobody's agent does that today.

## What you end up with

A folder of markdown. That's the whole trick: transcripts, frame manifests, dossiers, digests, all plain files, all grep-able, all yours. Works offline. Survives every tool change and every pricing change, because it's just files.

## The original v0.1 release

- [x] **The shape** — this README, the architecture, and a visual tour ([HOW-IT-WORKS.html](HOW-IT-WORKS.html), download and open in a browser)
- [x] **The library** — the file contract ([LIBRARY.md](LIBRARY.md)) + a pre-populated [example library](examples/) you can poke through
- [x] **The capture engine** — caption-first video capture in seconds, chapter-aware frames, cost receipts ([read it](skills/magpie/scripts/capture/))
- [x] **The lens system** — same capture, different output: learn, research, steal, rival, content ([read it](skills/magpie/SKILL.md))
- [x] **Rival dossiers** + the diff demo — a real teardown, live capture vs a nine-month-old baseline ([read it](examples/rivals/canva.md))
- [x] **Maintenance verbs** — doctor, forget, digest + the voice seam ([read them](skills/magpie/SKILL.md))
- [x] **v0.1** — install via plugin marketplace and skills.sh (see [Install](#install))

## What Magpie will never do

No accounts. No cloud sync. No server. No team features. Search uses local text and optional alternative phrases. Local-first is the point.

## License

MIT. Take it, fork it, make it yours.

> *See something shiny? Take it home.*

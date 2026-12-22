# Bring one passage to a private chat

Ask Magpie on your computer, “Prepare one passage for a decision I might make today in Duet.” Name the assistant you plan to use. Review the proposed situation, exclusions, question, title and exact quote. Remove sensitive details by revising the selection locally before approving it. The assistant will see **all five fields immediately**, even if you later decline its offer.

Reserve the approved message for that day. Paste only that message into one private conversation. Keep your library, source files and history on your computer. The message works as a standalone prompt. [One-question practice](../README.md) has its own separate process.

## Choose one assistant

- **[Claude Duet](https://support.claude.com/en/articles/17631495-get-started-with-claude-duet)**. Paste the message into your private chat. Duet shares Claude skills, so you can also install the [instructions alone](SKILL.md) as a [custom Claude skill](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills). Keep dated messages out of the skill.
- **[Grok Bot](https://docs.grok.com/grok-bot/skills-routines-and-automations)**. Choose a private Bot and verify who can read the chat. If you want reusable guidance, copy only the instructions below the heading in [SKILL.md](SKILL.md). A private skill may be available to your other Bots. Paste the dated message only in the chosen conversation.
- **[OpenAI dots](https://developers.openai.com/training/walkthroughs/dots/get-started)**. Open a private chat for the work and paste the dated prompt there.
- **[Meta Muse](https://www.meta.com/help/superintelligence/1331373868832401/)**. Start a private conversation and paste the prompt when you're ready to discuss the decision.
- **Another assistant**. Choose “other” locally and paste the message only if you can confirm the chat is private.

To make an optional Duet ZIP on a Mac, run these commands from the Magpie repository root. The printed path points to a fresh archive containing just the skill instructions.

```sh
out="$(mktemp -d)" && (
  cd agents && zip -Xq "$out/decision-companion.zip" decision-companion/SKILL.md &&
  printf '%s\n' "$out/decision-companion.zip"
)
```

## During the conversation

Keep working. The assistant should stay quiet during an unrelated task, a deadline or a discussion of a past choice. When you're about to act, it may ask once if you want a passage. Say yes to see the quote and its title, or pass. Discuss whether it changes the plan. If you want to keep the result, tell Magpie locally in your own words. No reply code or transcript is needed.

The date, permission check and one-off limit are requests to the other assistant. Magpie cannot enforce them, recall a copy or verify a source after transfer. To stop, ask the assistant to drop the passage and use the host's controls to manage chat history. No account connection, background monitoring or scheduled delivery is involved.

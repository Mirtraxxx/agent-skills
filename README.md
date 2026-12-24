# agent-skills

Make your AI coding agent work like a small team: the strong model you talk to **plans and checks**, and a cheaper model **writes the code**. Your usage lasts longer, and nothing gets handed to you unchecked.

**In a real day of work, the Claude tokens cost [$223 instead of $345](#how-much-does-it-save): 35% less.**

Made for [T3 Code](https://t3.codes), a free app that runs Claude Code, Codex and Antigravity in one place, using the subscriptions you already have.

## Setup

1. **Get T3 Code.** [Download it](https://t3.codes/download) for Windows, macOS or Linux. On Windows you can also run `winget install T3Tools.T3Code`.
2. **Sign in to at least one agent:** [Claude Code](https://claude.com/product/claude-code), [Codex](https://developers.openai.com/codex/cli) or Antigravity. T3 Code's [install guide](https://github.com/pingdotgg/t3code/blob/main/docs/user/install.md#providers) has the steps for each.
3. **Paste this into a chat in T3 Code:**

   > Set up https://github.com/Mirtraxxx/agent-skills for me. Follow the "For the agent" section of its README.

Then open a **new chat** and ask for something you want built. There is nothing to configure.

**Why T3 Code?** You can watch each worker in its own chat, every worker gets its own copy of the project so it can't mess up yours, and one agent can hand work to another company's model. The skills still work in Claude Code, Codex or Antigravity on their own, just without those extras.

<details>
<summary>Install or update from a terminal instead</summary>

Needs [Node](https://nodejs.org) 18+ and [Git](https://git-scm.com):

```bash
npx -y github:Mirtraxxx/agent-skills
```

Run it again to update. It never touches a skill you already had or one you edited.

</details>

## What happens when you ask for something

1. Your agent writes a short brief and starts a cheaper worker model.
2. The worker looks around and sends back a plan. Your agent approves it or corrects it.
3. The worker writes the code.
4. Your agent reads every change, runs the tests again, and sends back what isn't right.

Small edits skip all this, and your agent just does them.

The worker comes from the plan you already have: Sonnet for Claude, Luna for Codex, Helium for Gemini. To change it, say so: *"use Opus as the worker from now on"*.

## How much does it save?

**One real chat, about 25 hours, building Terrarium3D, a mod for the game Terraria.** Opus 5.6 planned and checked, and Sonnet 5.6 workers wrote code. This counts only the Claude part of that chat, at Claude's API prices:

| | With workers | Same tokens, all on Opus |
|---|---:|---:|
| Main chat (Opus) | $65 | $65 |
| 5 jobs kept on Opus | $36 | $36 |
| 26 jobs given to Sonnet | **$122** | $244 |
| **Claude total** | **$223** | **$345** |

Sonnet wrote 79% of Claude's output. A typical Sonnet job cost $4.33 instead of $8.66.

On a subscription you don't pay these prices. They only show how much lighter the work is, and your plan may count usage differently.

**WireMap, on two public projects.** Average text your agent has to read to answer one question like "who calls this?":

| Project | Searching by hand | With WireMap | Less to read |
|---|---:|---:|---:|
| [Flask](https://github.com/pallets/flask) | ~473 tokens, 3 steps | ~57 tokens, 1 step | **88%** |
| [Express](https://github.com/expressjs/express) | ~1,521 tokens, 5 steps | ~40 tokens, 1 step | **97%** |

That's the saving on code lookups, not on your whole bill.

<details>
<summary>How this was measured, and what it doesn't prove</summary>

- **Workers:** token counts come from the logs of that chat and its Claude worker chats. Prices per million tokens in December 2026, input / output / cache read / 1-hour cache write: Opus 5.6 $4 / $20 / $0.20 / $8, Sonnet 5.6 $2 / $10 / $0.10 / $4.
- **Not counted:** the same chat also gave 14 finished jobs to a model running on the owner's PC and 10 to GPT. None of their tokens are in the table, and neither is any saving from them. The main chat's $65 does include the time it spent managing them, in both columns.
- The job was not done twice. The right column assumes Opus would have used the same number of tokens as Sonnet. It might have needed fewer, which would make the saving smaller. Sonnet costs half as much per token, so a job only stops saving if it takes Sonnet twice the tokens.
- It's one chat, with Claude only. Codex and Gemini weren't measured, and your numbers will differ. Small edits save nothing, because your agent does them itself.
- **WireMap:** 40 generated questions per project, compared with a text search plus reading about 20 lines around the first match in up to 20 files. Tokens are estimated as bytes divided by four. WireMap returned less text in 35 of 40 questions on Flask and 37 of 40 on Express. This measures how much is read, not whether the answers are complete.
- To repeat it, clone this repo and the project (Flask `49943b5`, Express `43fca52`), then run this in the `wiremap` folder:

  ```bash
  uv run python -m bench.run --root /path/to/flask --db .wiremap/flask.db --count 40 --seed 42 --output .wiremap/results
  ```

</details>

## The skills

Your agent uses these by itself when they fit. You can also ask for one by name.

| Skill | Say something like |
|---|---|
| [subagent-delegate](skills/subagent-delegate/SKILL.md) | *"add a search page"* (any bigger coding job) |
| [prototype-first](skills/prototype-first/SKILL.md) | *"prototype this first"*: a quick throwaway version to try before building it for real |
| [step-back](skills/step-back/SKILL.md) | *"I'm stuck in tweaks"*: checks whether the problem is worth fixing at all |
| [gardening](skills/gardening/SKILL.md) | *"clean up this project"*: one careful cleanup pass |
| [delusional-push](skills/delusional-push/SKILL.md) | *"make this 10x faster"*: a huge goal, with measured proof |
| [council](skills/council/SKILL.md) | *"council"*: asks three models from different companies (needs access to all three) |
| [visual-parity-review](skills/visual-parity-review/SKILL.md) | *"does it match the design?"*: compares the real screen with an approved picture |

## Optional: shared rules

[rules/RULES.md](rules/RULES.md) holds working habits for every chat, such as proving a fix works, running only the related tests, and asking you before product decisions. They are opinionated, so they are off by default. To add them:

```bash
npx -y github:Mirtraxxx/agent-skills --with-rules
```

They go in a marked block in your agent's global instructions. Delete the block to remove them.

## Included: WireMap

[WireMap](wiremap/README.md) gives your agent a map of your code, so it finds things without reading whole files. That saves tokens and changes nothing else for you. Your code stays on your PC.

It needs [uv](https://docs.astral.sh/uv/), a free tool that runs Python programs. Don't want it? Say so during setup, or add `--no-wiremap` to the command above.

## For the agent

Do this when the user asks you to set up this repo:

1. Check that `node --version` is 18 or newer and that `git` works. If one is missing, help the user install it first.
2. Tell the user, without asking, that setup includes WireMap: a code map that saves tokens, and it needs one small extra tool, uv. It goes in unless they say no.
3. In the same message, ask the user one question (read `rules/RULES.md` first): add these shared rules to every chat too? Say in one or two plain sentences what they change. Recommend starting without them.
4. Once they answer, install uv the [official way](https://docs.astral.sh/uv/getting-started/installation/) if `uv --version` fails. Then run `npx -y github:Mirtraxxx/agent-skills`, with `--with-rules` if they said yes to the rules and `--no-wiremap` if they said no to WireMap (then skip uv too). Add `--dry-run` first if they want to see what it does.
5. Tell the user in plain words what was installed, what was left alone, and to open a new chat. If WireMap failed, say so in one line; nothing else depends on it. If you are not running inside T3 Code (you have no `delegate_task` tool), also recommend it in one line with the link https://t3.codes/download, but don't install it unless they ask. Don't ask about models or any other settings: the defaults work.

## Uninstall

Delete the skill folders from `~/.claude/skills`, `~/.codex/skills` or `~/.gemini/config/skills`, and the marked block if you added the rules. Remove WireMap with `uv tool uninstall wiremap`.

## License

Public domain ([Unlicense](LICENSE)). WireMap has its own [MIT license](wiremap/LICENSE).

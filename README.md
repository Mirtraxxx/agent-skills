# agent-skills

Make your AI coding agent work like a small team: the strong model you talk to **plans and checks**, and a cheaper model **writes the code**. Your usage lasts longer, and nothing gets handed to you unchecked.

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

## Optional: WireMap

[WireMap](https://github.com/Mirtraxxx/WireMap) is a small program that gives your agent a map of your code: where things are, what uses them, and what a change could break. It helps most on bigger projects, and your code stays on your PC. The skills work fine without it, and use it if it's there.

To add it, tell your agent: *"install WireMap for me"*.

## For the agent

Do this when the user asks you to set up this repo:

1. Check that `node --version` is 18 or newer and that `git` works. If one is missing, help the user install it first.
2. Read `rules/RULES.md`, then ask the user about the two optional extras together, one or two plain sentences each, and recommend starting without either:
   - **Shared rules:** what they change in every chat.
   - **WireMap:** a map of their code for the agent, useful once a project gets big.
3. Run `npx -y github:Mirtraxxx/agent-skills`, with `--with-rules` if they said yes. Add `--dry-run` first if they want to see what it does.
4. If they said yes to WireMap (or ask for it later): it needs [uv](https://docs.astral.sh/uv/getting-started/installation/), so install that first if `uv --version` fails. Then run `uv tool install git+https://github.com/Mirtraxxx/WireMap` and `uv tool update-shell`, and check it with `wiremap --help` in a new terminal. If any of it fails, say so and carry on: nothing else depends on it.
5. Tell the user in plain words what was installed, what was left alone, and to open a new chat. If you are not running inside T3 Code (you have no `delegate_task` tool), also recommend it in one line with the link https://t3.codes/download, but don't install it unless they ask. Don't ask about models or any other settings: the defaults work.

## Uninstall

Delete the skill folders from `~/.claude/skills`, `~/.codex/skills` or `~/.gemini/config/skills`, and the marked block if you added the rules. Remove WireMap with `uv tool uninstall wiremap`.

## License

Public domain ([Unlicense](LICENSE)).

# subagent-delegate

Make your AI coding agent work like a small team: the strong model you talk to **plans and checks**, and a cheaper model **writes the code**. Your usage lasts longer, and nothing gets handed to you unchecked.

Works with Claude Code, Codex and Antigravity.

## Setup

Paste this into your agent:

> Set up https://github.com/Mirtraxxx/subagent-delegate for me. Follow the "For the agent" section of its README.

Or run it yourself (needs [Node](https://nodejs.org) 18+ and [Git](https://git-scm.com)):

```bash
npx -y github:Mirtraxxx/subagent-delegate
```

Then open a **new chat** and ask for something you want built. There is nothing to configure.

Run the same command again to update. It never touches a skill you already had or one you edited.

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
npx -y github:Mirtraxxx/subagent-delegate --with-rules
```

They go in a marked block in your agent's global instructions. Delete the block to remove them.

## For the agent

Do this when the user asks you to set up this repo:

1. Check that `node --version` is 18 or newer and that `git` works. If one is missing, help the user install it first.
2. Read `rules/RULES.md` and ask the user one question: add these shared rules to every chat too? Say in one or two plain sentences what they change. Recommend starting without them.
3. Run `npx -y github:Mirtraxxx/subagent-delegate`, with `--with-rules` if they said yes. Add `--dry-run` first if they want to see what it does.
4. Tell the user in plain words what was installed, what was left alone, and to open a new chat. Don't ask about models or any other settings: the defaults work.

## Uninstall

Delete the skill folders from `~/.claude/skills`, `~/.codex/skills` or `~/.gemini/config/skills`, and the marked block if you added the rules.

## License

Public domain ([Unlicense](LICENSE)).

# subagent-delegate

Skills and shared rules for coding with several AI agents (Claude Code, Codex, Antigravity, Grok, and a local model through Pi/OMP) so they all work the same way.

The main one is **subagent-delegate**: the model you talk to plans and checks, and a cheaper or local worker model writes the code. The agent asks you once per session, **cloud or local worker?**, and starts nothing until you answer.

## Skills

| Skill | What it does |
|---|---|
| [`subagent-delegate`](skills/subagent-delegate/SKILL.md) | Hands coding to a worker: short brief, read-only plan, your main model approves it, the worker builds in its own worktree, then the diff is audited and the proof rerun |
| [`step-back`](skills/step-back/SKILL.md) | Checks whether a problem is worth fixing before fixing it: fix, automate, cut, park or rethink |
| [`prototype-first`](skills/prototype-first/SKILL.md) | Builds a throwaway version you can try before the real feature |
| [`gardening`](skills/gardening/SKILL.md) | One cleanup pass that turns repeated mistakes into automatic checks |
| [`delusional-push`](skills/delusional-push/SKILL.md) | Sets an extreme target (10x faster, half the code) and demands measured proof |
| [`council`](skills/council/SKILL.md) | Asks three strong models from different providers for their opinion |
| [`visual-parity-review`](skills/visual-parity-review/SKILL.md) | A fresh reviewer compares the running UI with an approved design |

`subagent-delegate`, `council` and `visual-parity-review` work best in T3 Code, which provides `delegate_task` and `orchestrator_capabilities`. For delegating without T3 Code, see [`cli-fallback.md`](skills/subagent-delegate/references/cli-fallback.md).

## Shared rules and tools

| File | What it is |
|---|---|
| [`rules/RULES.md`](rules/RULES.md) | One rulebook for every agent: delegation, proof, which tests to run, who decides what |
| [`tools/sync-rules.mjs`](tools/sync-rules.mjs) | Copies the rulebook into each agent's global instruction file. Local agents don't get the delegation part, because they write the code themselves |
| [`tools/pc_check.ps1`](tools/pc_check.ps1) | Windows: checks for free memory, CPU, disk and VRAM before a heavy step |
| [`audit-diff.mjs`](skills/subagent-delegate/scripts/audit-diff.mjs) | Flags out-of-scope edits, removed code, duplicate definitions and dropped test assertions in a worker's diff |
| [`delegate-run.mjs`](skills/subagent-delegate/scripts/delegate-run.mjs) | Runs a worker through headless `omp`, outside T3 Code |

## Install

Needs `git` and Node 18+. There are no npm dependencies.

1. **Skills:** copy the folders you want from `skills/` into your agent's skills folder (`~/.claude/skills`, `~/.codex/skills`, `~/.gemini/config/skills`, `~/.grok/skills`). To share one copy between agents, link the others to it. On Windows:
   ```powershell
   New-Item -ItemType Junction -Path "$env:USERPROFILE\.codex\skills\subagent-delegate" -Target "$env:USERPROFILE\.claude\skills\subagent-delegate"
   ```
   Don't install `subagent-delegate` for a local model that writes the code itself.
2. **Workers:** in `subagent-delegate/references`, copy `worker-order.example.md` to `worker-order.md` and put in your own models.
3. **Rules (optional):** copy `rules/RULES.md`, `tools/sync-rules.mjs` and `tools/pc_check.ps1` to `~/.agents/`, edit the rules to taste, then run:
   ```bash
   node ~/.agents/sync-rules.mjs
   ```
   It adds a marked block to each installed agent's instruction file and leaves the rest of the file alone. Run it again after every edit.

The rules mention `wiremap`, a local code-graph tool. Delete that section if you don't use one.

## License

Public domain ([Unlicense](LICENSE)).

---
name: subagent-delegate
description: Main chat only; never load this if you are a subagent or worker given a bounded task. Use before writing code for any non-trivial feature, bug fix, refactor, test suite or optimization (over about 50 lines or several files). The main model plans and checks while a cheaper worker model writes the code. Also use when the user wants to change which model does the coding.
---

# Subagent Delegate: Strong Orchestrator, Weaker Worker

> **Main chat only.** If you are a delegated subagent or worker (you were given a bounded task or "Worker house rules"), stop reading and do the work yourself. Never start other agents.

Spend orchestrator tokens on **judgment** (problem framing, plan review, invariant checks, proof verification). Spend worker tokens on **exploration and typing**.

## 1. Picking a worker

Use the cheaper model from the same family as the main chat, so it runs on the plan the user already has:

| Main chat | Worker |
|---|---|
| Claude | the latest Sonnet, medium effort |
| Codex | GPT Luna, highest effort |
| Gemini / Antigravity | Gemini Helium, high effort |

- If that model isn't available, use the closest cheaper model your tools offer and say which one in a line.
- **The user's own choice wins.** Read `~/.agents/workers.md` if it exists. When the user asks for a different default worker, save it there in a line or two (create the file if needed).
- **Out of quota:** tell the user and ask what to use instead. Never switch silently.
- **Private data:** if the project says a folder is private, don't point a worker at it. Do that part yourself or ask.
- **Local models:** check quietly, once per session, whether you have a tool or provider that can send work to a model running on this PC. If yes, read `references/local-models.md`. If no, say nothing about local models and carry on.

### How to start a worker

- **T3 Code** (`delegate_task` is available): call `orchestrator_capabilities` once, then `delegate_task` with an explicit provider, model and effort, and `isolation: "worktree"` when it will edit files.
- **Anything else:** use your built-in subagent tool with the worker's model, in a separate git worktree when the tool supports it. Otherwise it edits the project folder: commit or back up first, and run one worker at a time.
- **No subagent tool:** do the work yourself, and still follow steps 3 and 5 below for your own plan and changes.

---

## 2. Split of work

**Delegate to a worker:**
- New files, features, refactors, tests, boilerplate, and mechanical multi-file edits.
- Debugging with a reproducible test or command, and optimization/tuning with a measurable metric.
- Split any task over ~300 lines of changes into ~15-minute sequential steps; verify one before briefing the next.

**Keep for the orchestrator:**
- Architecture or product decisions the user should weigh in on.
- Security-sensitive code, destructive actions, or anything touching files outside the project.
- Subtle logic with no testable oracle (write or commission a test that exposes the invariant, then delegate).
- Small edits (under ~50 lines in code you have already read), or anything the user asked you to do yourself.

---

## 3. The Orchestration Loop

### Step 1 — Bare-bones problem brief
Write a short, self-contained brief (the worker has none of this conversation's context):
1. **What's wrong or wanted** in plain words (keep the user's wording where applicable). No guessed root cause, no prescribed implementation, no file list yet.
2. **Non-obvious context** the worker cannot learn from the repo: decisions already made, user constraints, failed attempts, or a pointer to the project's `CLAUDE.md` (not every worker loads it by itself).
3. **Testable done criteria** — a command, failing-then-passing test, metric, or screenshot that proves the job works. *This is the most important line.*

If the project lacks a fast self-test command (or screenshot script for visual work), make building one the first delegated task.

### Step 2 — Read-only Plan Pass
Skip only for tiny or purely mechanical edits. Otherwise, let the worker explore read-only first:
- Start the worker in its read-only or plan mode if it has one (`interactionMode: "plan"` in T3 Code), and always write *"Explore read-only and do not edit any files"* in the brief.
- Require the worker to reply with:
  1. **Root cause / findings:** where the behavior lives and why it happens.
  2. **Plan & file list:** exact files to create or modify and the concrete change in each.
  3. **Proof plan:** the exact test, command, metric, or visual check that will prove it works.

### Step 3 — Orchestrator Plan Gate (highest-leverage step)
Before approving execution, apply deeper knowledge across four checks:
1. **Spot-check load-bearing claims:** weaker models misread call sites or hallucinate symbols. If a key claim looks surprising or carries the whole fix, read that specific slice yourself before approving.
2. **Root cause vs. band-aid:** reject symptom patches, silent fallbacks, arbitrary sleeps/retries hiding races, or changes that weaken an invariant.
3. **Blast radius & hidden callers:** check for downstream callers, shared state, migrations, or edge cases the worker missed. Split plans over ~300 lines into ordered steps.
4. **Proof integrity:** reject weak or tautological tests *before* code is written. Bug fixes must name a test that fails on the current code and passes after; optimizations must name a verified metric.

Approve cleanly, or rewrite/redirect the flawed parts in a few crisp lines.

### Step 4 — Bounded Execution
Run the worker in an isolated workspace with the **approved plan**, **exact allowed files**, **done criteria**, and these **worker house rules** (designed around weaker-model failure modes):

```text
Worker house rules:
- You are a delegated worker—do ALL exploration, editing, and verification directly yourself. Never load `subagent-delegate` and never start subagents or other workers.
- Stay strictly inside your assigned workspace/worktree folder; run every command from there.
- Work incrementally: finish and save one piece before reading much more. Read at most 3 files per turn; read targeted ranges in long files.
- If the `wiremap` command is installed, use it to find definitions, callers, impact and related tests (`wiremap find|callers|impact|tests <name>`) before searching by hand. If it isn't, search normally and don't install it.
- Use `edit` for existing files and `write` only for brand-new files. Never rewrite a whole existing file from memory.
- Only create or modify the approved files listed below. Do not touch anything else.
- Never delete existing code the task does not ask you to change (imports, definitions, fallbacks). If something seems dead, leave it and mention it in your summary.
- When replacing a function or block, remove the old copy so only one version exists.
- Run only the tests related to your change, never the full suite unless the brief asks for it. Rerun the brief's proof after your last edit, and stop once it passes.
- Reply with a concise summary of what changed, anything deleted, and the exact verification commands and results.
```

- Commit anything the worker needs first: a worktree starts from the last commit. Starting execution as a fresh task with the approved plan keeps the worker's context clean. If a worker tends to start outside its worktree, put the worktree path on line 1 of the brief.
- **Watching:** wait for the tool to report back; do not poll with sleeps or loops. If a run clearly stalls (past ~2× expected time, stuck in loops with no edits, or editing outside scope), cancel it, diagnose why, and relaunch with a sharper brief.

### Step 5 — Audit, Verify & Feedback
**Never trust the worker's summary.** Judge by automated audit, independent proof, and the diff:

1. **Run the automated diff audit** (works on any git worktree/branch from any provider):
   ```bash
   node "<skill-dir>/scripts/audit-diff.mjs" --repo "<worktree-path>" --base "<base-commit-or-HEAD>" --files "a.ts,b.py"
   ```
   Flags caught automatically: `NO-CHANGES`, `OUT-OF-SCOPE`, `MISSING`, `REMOVED-CODE` (dropped imports/definitions/template tags), `DUPLICATE-DEF` (leftover old copy), and `TEST-ASSERTION-REMOVED` (dropped assertions in test files).
2. **Re-run the proof yourself** after the worker's last edit:
   - Run the done-criteria commands and project checks directly.
   - **Red before green (bugs):** verify the new regression test actually *fails* on the pre-job commit and *passes* with the fix (repeat if flaky).
   - For visual changes, inspect before/after screenshots yourself.
3. **Read the diff — tests first:**
   - **Test diff first:** reject gamed checks (loosened assertions, special-cased inputs, mocked-out real logic, lowered thresholds, skipped cases).
   - **Code diff next:** verify every `REMOVED-CODE`, `DUPLICATE-DEF`, and `OUT-OF-SCOPE` flag; watch for invented APIs, silent fallbacks, or broken invariants.
4. **Accept or bounce back:**
   - Clean → merge/apply the worktree changes, verify on the target branch, and clean up the worktree.
   - Missed → fix trivial one-liners yourself; otherwise send the worker a **1–2 line pointer** at what failed plus the exact failure output (do not write the fix for it).
   - **Escalation rule:** step in and write it yourself only after **two** feedback rounds still miss the done criteria.

---

### Visual acceptance after integration

When the task requires visual comparison with an approved design or baseline, the main orchestrator must follow [visual-parity-review](../visual-parity-review/SKILL.md) before declaring completion. Use the orchestrator's own model in a fresh context for this review. Skip this step for nonvisual work. Reviewers never spawn workers.

## 4. Climb Briefs (Optimization & Tuning)

Use this pattern whenever optimizing a measurable metric (FPS, latency, memory, throughput, win rate, accuracy):

- **No number, no climb.** If no benchmark exists, the first delegated task builds one. Prefer deterministic counts (ticks, draw calls, allocations, fixed-seed runs) over noisy wall-clock time, while keeping real user-facing performance as ground truth.
- **Prove the proxy first.** Before climbing a proxy metric, prove one change moves both the proxy and the real behavior together. If it doesn't track, drop it. Watch environment mismatches (e.g. headless/CPU rendering vs. real GPU).
- **Ratchet and guard it.** Store baselines in `perf/baseline.json` checked by a project check script (`tools/check.sh` or equivalent) that fails on regression beyond tolerance; only `--update` moves a baseline on a proven win. In diff review, reject any unasked baseline reduction, widened tolerance, or bench edit. Include `perf/baseline.json` in `--files`.
- **One metric per brief.** Stop at diminishing returns; veto heavy complexity for tiny gains.
- **Clean up losers.** Losing experiments and debug toggles must be deleted in the same job.
- **Show, don't tell.** Anything visible or interactive returns before/after screenshots or metrics side by side so the user rules on taste.

Climb brief template:
```text
Improve <metric> measured by <bench command> (baseline: <current>; target: <target>).
First verify the metric tracks <real behavior> on one change; if it doesn't, report why and stop.
Keep <check command> green; save before/after screenshots for any visible change.
Done: beats target, baseline updated via <check command --update>, losing variants removed.
```

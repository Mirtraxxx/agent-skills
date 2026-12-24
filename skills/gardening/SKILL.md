---
name: gardening
description: >-
  Use when the user asks to run gardening, Samwise gardening, clean up a project,
  pull recurring weeds, prune dead instructions or comments, or turn past mistakes
  into automatic guardrails. Runs one disciplined cleanup pass over one repo.
---

# Gardening

One cleanup pass over one project, only after the user says yes.
Goal: every weed you pull becomes an automatic guardrail so it cannot grow back.

## 1. Before starting

1. **Confirm approval:** Make sure the user explicitly asked for a gardening pass on this project. If not, propose a brief scope and wait for yes.
2. **Match the current setup:**
   - Default to **1–3 high-value weeds, handled sequentially one at a time**, using fast deterministic checks. This keeps runs clean and reliable on both local and cloud models.
   - Only run expensive multi-replicate blinded instruction evals or parallel sweeps if the user explicitly asks for deep mode (and never on a single-slot local model).
   - If you skip or shrink an ablation eval, state that clearly so nobody mistakes it for a full blinded eval.

## 2. What to look for (the pass)

Look for real recurring friction—not cosmetic churn or style bikeshedding:

- **Recurring mistakes:** Inspect recent git history, bugs, and repeated workarounds. Fix each mistake class at the highest deterministic level that works:
  1. Architecture or data structure (make the bad state impossible)
  2. Types or schema check
  3. Linter or automated check whose error message names the fix
  4. Automated test
  5. Written rules/docs **last**, only for irreducible judgment calls
- **Dead or misleading comments:** Delete comments that merely restate code. If a comment protects a real constraint, encode that constraint in code, types, or a check, then remove the prose.
- **Bloated instructions / prose:** Audit agent-facing text (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, rules, skills, stale specs). Classify each claim as:
  - Restates code/types → delete
  - Mechanically enforceable → convert into a lint/type/check first, then delete the prose
  - Irreducible judgment call → keep only if short and clear
- **Silent rot:** Watch for lint suppressions creeping in, duplicate helpers, and copy-pasted workarounds.

## 3. Prove every guardrail empirically

- **Actually run the code and checks.** Never assume a fix works by reading it.
- **Prove the check catches the weed:** Before trusting any new lint, type check, or test, verify it *fails* on the broken/weed version and *passes* on the fixed version.

## 4. Delivery and safety

- Keep changes small, isolated, and independently verifiable (one clean commit or PR per weed—never bundle unrelated fixes).
- Never merge, push, or apply risky/user-visible changes without the user's approval.

## 5. Report

Report concisely in plain English:
- What weed was pulled, what guardrail now stops it from coming back, and what proved it works.
- If nothing real needed pulling, say so in one line—never invent busywork.
- Never claim automated checks prove product intent or feel; only the user can judge that.

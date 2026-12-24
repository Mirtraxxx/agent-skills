---
name: delusional-push
description: >-
  Use when the user asks for a delusional-push, delusional prompt, big ambitious
  improvement (10x-100x speedup, cut codebase or complexity in half, turn past
  bugs into permanent checks, or hunt hidden assumptions and edge cases), or asks
  to prove improvements empirically.
---

# Delusional Push (Ambitious Goal + Empirical Proof)

Pair an ambitious ("delusional") target with strict empirical proof.
The extreme goal forces structural thinking instead of tiny band-aids; empirical proof prevents bluffing, guessing, or silent regressions.

## 1. Non-negotiable rules

- **Measure before touching anything:** Capture a real baseline (timing, size/complexity, or passing user-flow checks) before making edits.
- **Prove empirically after:** Show real before-and-after numbers or reproduced examples from actually running the code. Never claim victory from reading code alone.
- **Protect user behavior:** Do not silently break or alter existing user-facing behavior. If a tradeoff changes how the app behaves, pause and ask the user.
- **Work sequentially:** Test one structural hypothesis or slice at a time. Avoid heavy parallel swarms (especially on local models). Delete losing experiments and temporary debug code before finishing.
- **Be honest about ceilings:** If the real physical or architectural limit is 8x instead of 100x, report the measured 8x and explain what hits the wall.

## 2. Playbooks (pick the one matching the request)

### A. Speedup ("make this 10x–100x faster")
1. Create or run a repeatable benchmark and record the baseline.
2. Profile where time or work actually goes—attack the real bottleneck (algorithm, redundant work, I/O, rendering, caching), not micro-tweaks.
3. Verify the metric tracks real user-facing speed (not a gamed proxy) and all existing checks pass.
4. Report before-and-after numbers side by side.

### B. Cut complexity in half ("delete half without breaking anything")
1. Identify the main user flows and verify automated or hands-on checks cover them *before* deleting anything.
2. Look for duplicated abstractions, dead paths, over-engineered wrappers, and unused layers that can be collapsed cleanly.
3. Simplify in small steps, re-verifying all checks after each step so nothing breaks silently.
4. Report before-and-after footprint and every check run to prove behavior stayed identical.

### C. Past-bug shield ("turn past bugs into permanent checks")
1. Review recent bug fixes and recurring issues to group them into failure classes (not just one-off typos).
2. Build automated checks or property/invariant tests covering the whole *class* of mistake.
3. Prove empirically that each check catches the broken version (fails before / passes after).

### D. Hidden-assumption hunt ("find hidden traps and prove or break them")
1. List implicit assumptions the project quietly relies on (ordering, empty/unexpected inputs, retries, concurrency, limits, state transitions).
2. Actively test each assumption with concrete probes or stress tests to find real counterexamples.
3. Report only real, reproduced failures—not guesses—along with clear options to fix them.

## 3. Report

Keep the summary short and in plain English:
- **Baseline vs. Result:** Concrete measured numbers or reproduced examples.
- **What changed:** The structural change made (and any losing attempts discarded).
- **Proof:** Exact checks run showing nothing broke.
- Wait for the user's approval before merging, pushing, or keeping risky changes.

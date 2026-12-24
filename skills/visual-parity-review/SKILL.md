---
name: visual-parity-review
description: Main orchestrator only. Use after implementation when acceptance depends on comparing rendered visuals with an approved mockup, design, screenshot or visual baseline. Skip for nonvisual tasks, code-only reviews and design brainstorming.
---

# Independent visual review

Only the main orchestrator starts reviews. A reviewer performs the comparison directly and never delegates.

1. Identify the approved reference for each changed state. Freeze those references before implementation. Record routes, viewport sizes, fixture state and interaction steps needed to reproduce them. Use synthetic or sanitized content for cloud reviews. Keep private media and credentials local. Do not send private references to a remote reviewer.
2. After integration and functional checks, capture the actual running interface at matching sizes. Exercise open menus, scroll, navigation, motion and responsive states where relevant. Preserve independent reference and implementation captures at comparable scale. Never substitute a mockup, DOM dump or passing test for a rendered implementation.
3. Start a fresh read-only reviewer using the orchestrator's exact model, without inherited conversation or implementation history. Use native no-history delegation when supported or an explicit same-model isolated-context task. Do not substitute a different model. Provide only the comparison brief below, relevant references and safe reproduction instructions. If the model or visual evidence is unavailable, report the gap and keep the check open.
4. Fix material differences, run affected checks and recapture the current build. Start a fresh independent comparison after each correction, including nearby views that could have regressed. Keep original references unchanged. Finish only after the reviewer explicitly passes the current build with no unresolved material mismatch or uninspected required view. Report scope, limitations and any intentional differences to the user.

## Reviewer brief

Compare the approved references with the rendered implementation. Work read-only, inspect the actual visuals and do not delegate. For every supplied screen and state, check hierarchy, spacing, typography, controls, image fit, alignment, overflow and relevant transitions. Allow fixture content differences where they do not change layout or meaning. Return PASS, FIX or BLOCKED, coverage, and concrete differences by view and viewport with evidence. Mark unavailable views as unverified. Do not change files or provide implementation advice.

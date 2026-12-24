---
name: prototype-first
description: >-
  Use when the user asks to add or design a new feature using a quick throwaway
  prototype they can actually try before building it for real, or says
  "prototype-first" / "prototype this feature".
---

# Prototype First (Try Before Wiring)

Never wire a new feature into the real app until the user has tried a quick throwaway prototype and confirmed it actually feels worth building.

## 1. Build a quick throwaway prototype first

- **Do not touch the real app yet.** Keep the prototype completely isolated (a temporary standalone preview, disposable sandbox, or tiny local side-by-side sample run) so it can be thrown away cleanly with zero mess left behind.
- **Optimize for real feel, not plumbing:** Focus on the exact interaction, layout, or real output quality the user needs to judge. Skip persistence, settings wiring, migrations, and deep backend hooks until the feel is approved.
- **Keep it realistic:** Use realistic sample/offline data (never modify live user data; if real private data or images are needed, stay strictly local and never send them to cloud models).
- **Show options only when there's a real fork:** If there are 2 genuinely different ways the feature could feel, show both side by side in the prototype rather than describing them in text.
- **Stay fast and sequential:** Build one focused prototype quickly—don't over-engineer it or spawn heavy parallel runs (especially on local models).

## 2. Hands-on gut-check gate (hard stop)

- Give the user the simplest way to open, click through, or view the prototype right now (e.g., open a standalone HTML preview, local URL, or side-by-side output).
- Ask a short, direct gut-check question: **worth building for real, tweak the prototype first, or scrap it?**
- **Stop and wait.** Never start wiring into the real app until the user explicitly approves the prototype.
- If it doesn't feel right: either tweak the throwaway prototype cheaply or delete it cleanly—zero guilt, zero leftovers in the real app.

## 3. Build for real (only after approval)

Once the user says the prototype feels right:
1. **Integrate cleanly:** Build the real feature fitting naturally into the app's existing style, architecture, and rules (avoid bolting on clutter or duplicate paths).
2. **Delete the throwaway prototype:** Remove all temporary prototype files/sandboxes so no dead clutter stays behind.
3. **Prove empirically:** Actually run the real feature end-to-end (and inspect real screenshots for UI changes) to confirm it matches the approved prototype's feel and didn't break or slow down existing flows. Add a focused automated check for the new behavior.

## 4. Handoff (plain English)

- Keep updates short and jargon-free: how to try the prototype (Phase 2), or what changed and what proved it works (Phase 3).
- Never merge, push, or remove existing features without the user's approval.

---
name: step-back
description: Check direction before fixing friction. Use when the user runs /step-back or says they're annoyed, stuck in tweaks, unsure the work is worth it, or asks what to work on next. Also use it on your own, as a short inline check, when a request patches friction in a feature that was itself added to fix friction, is the third or more request on the same feature, would add a chore the user must operate (a button, setting, manual step or list to maintain), or comes with annoyance or doubt ("idk if this even fixes my problem"). It compares the request with the project's written goal and decides: fix, cut, automate, park or rethink.
---

# Step back: aim at the real goal, not the nearest friction

The pattern: something annoys them, they ask for a fix, the fix is a better version of the thing that annoyed them, and the next annoyance comes from that. Each step is a local maximum. Your job here is to ask whether the problem should be worked on at all before fixing it, and to aim at the better optimum: the most of what they actually want for the least of their time and attention.

Example: an app's goal says "the user only swipes", but its tags panel keeps growing manual lists and buttons, and the user has made hundreds of edits by hand. Improving the list is a local fix; automating what the list is for moves toward the goal.

## The goal, written down

Many projects are whims with no goal, and that is fine: don't ask for one or make one up. Judge the friction by what they reacted to with excitement or annoyance, and let "is this still fun or useful to you?" replace the goal and score below.

A project the user keeps coming back to for a purpose has its goal in the user's words: what they want out of it, how they'd know it works (the score), and what they don't want to do. It lives in the project's existing goal section, or else in a `## Goal` section near the top of the project's `CLAUDE.md`.

If such a project has none written, draft one from what the user has said and show it to them for a yes or an edit. That is the one thing worth asking. When the user learns something about what they want, add it to the goal with their words and the date.

## Inline check (most of the time)

Before doing a request that triggered this skill, write at most three lines:

1. **Friction:** what hurts, in one line.
2. **Goal:** which part of the goal it touches, or "none".
3. **Call:** one of the following, with a one-line reason.
   - **Fix:** it's on the path and cheap. Do it.
   - **Automate:** the friction is the user doing a job the system should do. Build the automatic version, not a better manual tool.
   - **Cut:** the thing causing the friction isn't needed for the goal. Hide it (hide, don't delete code).
   - **Park:** it's real but not now. Note it in the project's plan.
   - **Rethink:** the request conflicts with the goal. Maybe the goal is wrong, so ask.

Then act. The user leaves technical calls to you. Ask first only for Cut when it removes something they actively use, and for Rethink. Small fixes that are clearly on the path don't need the check; just do them.

## Full session (/step-back)

1. **Read** the goal, the last couple of weeks of work (`git log`, the project's feature notes), and what's queued or running.
2. **Count** where the work went: per area, how many changes were friction fixes and how many moved the goal's score.
3. **Score:** what is the goal's own score now, and did the recent work move it? If nothing measures it, that's the first finding.
4. **Find the loops:**
   - fixes that led to more fixes;
   - chores the user ended up doing by hand;
   - tools built to teach the system that the user now has to maintain.
5. **Ask** two or three sharp questions at most, only where the answer changes direction (AskUserQuestion). For example:
   - "When did you last enjoy using it, and for what?"
   - "If it only did X perfectly, would that be enough?"
   - "What would you happily never do again?"
6. **Recommend:**
   - the next one to three things with the biggest move toward the goal per minute of the user's time;
   - what to cut or park, including queued work.

   Update the goal file with what came out of it.

Keep it to about a page. Don't publish anything unless asked.

## Rules

- Question the problem, not the user. No lecturing, no therapy tone.
- Don't stall work: the inline check is three lines, then act.
- The user's current words beat the goal file. When they conflict, say so in a line, and update the file once the user confirms.
- Sunk cost doesn't count: a feature that took days can still be cut.
- Prefer removing a chore over making it nicer.

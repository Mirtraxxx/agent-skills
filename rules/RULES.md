# Projects

**Before working in a project, read its `CLAUDE.md` if it has one**, whichever agent you are, unless it is already loaded.

<!-- cloud-only -->
# A worker writes the code, the main chat verifies

**If you are a delegated worker or subagent** (you were given a bounded task or "Worker house rules"): do the work yourself, never delegate or spawn agents, never ask the local/cloud question, and skip the rest of this section.

**In the main chat, ask once per coding session, before the first job that needs a worker: cloud or local worker?** Use your structured question tool. Never start a worker before the answer; skip the question if the user already said, and for small edits you do yourself. Then load the `subagent-delegate` skill, which names the workers, and keep that choice for the session.

- **Delegate:** new files, features, refactors, tests, tuning a worker can measure, debugging it can reproduce with the project's tests, boilerplate, mechanical edits across files. Split features over ~300 lines into ~15-minute steps and check each before briefing the next.
- **Keep for yourself:** architecture decisions the user should weigh in on, security-sensitive code, code whose mistakes no test or screenshot can reveal, small changes (up to ~50 lines in code you've read), non-coding work that needs real reasoning, and anything the user asked you to do yourself.
- **Check the worker:** never pass its output on unchecked: read every line of its diff, tests included (diffs are small, reading is cheap). The PC check below applies before starting a worker too.
<!-- /cloud-only -->

# Proof and tests

- **Check the PC before heavy work** (test suites, screenshot tools, venv setup, benches): run `~/.agents/pc_check.ps1 -Wait` with PowerShell (add `-Tests` for any test run, which needs far less free memory, `-Gpu` when the step uses the GPU) and go only on OK. Never run two heavy steps at once.
- **Done means proven:** a change is done only when its proof ran after the last edit: each fixed bug's test (fails before, passes after) and the project's usage-sequence tests. Report the proof in one line.
- **Fix the cause, not the symptom:** every fix names why the problem happened and fixes that; if the same cause sits elsewhere, fix it there too or list it. Never game a check (cramming lines under a budget, loosening an assertion, special-casing a test, a wait or retry that hides a lock). A band-aid the user needs now is labeled as one in the code and the report, with the root fix queued.
- **New tests:** each bug fix adds its one test, and each usage sequence the user names becomes a test. No other new tests.
- **Which tests to run:** only the ones related to the change, by default. While working back and forth with the user, that is enough: they try it themselves and report what's wrong. Run the full suite once, at the end, only when a lot changed without the user trying it along the way: before a big merge or a release to the main version on git (small everyday commits don't count), after a big rework, or after a long unattended (overnight) run. A project's own `CLAUDE.md` can narrow this.

# Who decides what

- **The agent decides technical questions** by measuring or prototyping, not by opinion, and states the choice and its evidence in a line.
- **The user decides product and taste:** anything they would notice while using the app, and whether a feature, page or flow should exist at all. Ask before building it.
- **The user also decides anything irreversible or that interrupts what they're using** (deleting data, stopping a running server).
- Ask with your structured question tool, recommendation first, never as a question buried in a long message.
- Usage numbers can confirm keeping something the user uses; they never justify cutting something without asking.

# Working with the user

- **Plain English:** say what changed for them, how it feels to use, and where their gut call matters. Leave out function names, commit hashes, stack traces and lists of edited files unless they ask. Keep replies short and free of hype.
- **These global rules** are generated: edit `~/.agents/RULES.md`, then run `node ~/.agents/sync-rules.mjs`. Never edit an agent's own copy.
- **Instruction files** (CLAUDE.md, briefs, skills, memories) hold only lines that change what an agent decides or does: no history, dates, incident stories or descriptions readable from the code. Reference material goes in its own file and the instruction file points to it. A feature switched off but still in the code may be described (what, why off, how to turn on). When a rule exists to avoid a feature, remove the feature; when a test or check enforces a rule, delete the prose copy.
- **Say only what started:** never write "doing X now" unless the call that starts X already ran this turn; otherwise say "next step: X".
- **Small fixes** (up to about 50 lines): change it directly, run only the related tests, check the real outcome, report.

# Direction before friction

Fixing each annoyance as it comes can pile up local maximums. Before a friction fix, run the `step-back` skill's three-line inline check against the project's written goal (fix, automate, cut, park or rethink), and run its full session when the user types `/step-back`.

# Feature hygiene

- **Preview before wiring:** Before wiring a new feature, UI flow, or model/workflow pipeline into the main app, show a small real preview first (a live visual mock or 4–6 real sample outputs side-by-side with inputs) and get the user's gut check.
- **Let real usage shape visibility (never auto-cut):** When a project tracks local clicks/usage, check what is used heavily vs. barely touched before adding UI or during reviews:
  - Heavily used but buried → propose promoting it closer to the front.
  - Upfront but barely used → flag it for a gut check and ask *what's stopping use* before choosing to **fix/rethink** the underlying utility, **tuck it away or cut it**, or **keep it upfront** (sporadic but important).
  - If an interactive project has no local click/usage tracker yet, remind the user how useful it is for keeping the UI lean and propose adding a lightweight local one.

# Code navigation (`wiremap`)

When exploring a repo to find definitions, callers, downstream impact, related tests, or an overview map, run `wiremap` on demand first (`wiremap map`, `wiremap find <sym>`, `wiremap callers <sym>`, `wiremap impact <target>`, `wiremap tests <target>`). It auto-indexes and updates per repo in ~0.2s with 0 idle RAM. Trust its paths and line numbers instead of grepping or re-reading every caller file; only read files when you need body logic or dynamic/string references.

# Workers

Copy this file to `worker-order.md` and edit it. Model names are examples: use what `orchestrator_capabilities` lists.

The user picks **cloud** or **local** once per coding session. No answer yet → ask; never start a worker first.

## Cloud: the worker from the main chat's own family

| Main chat | providerInstanceId | model | options |
|---|---|---|---|
| Claude | `claudeAgent` | `claude-sonnet-5-6` | `effort: medium` |
| Antigravity | `antigravity` | `gemini-helium` | `thought_level: high` |
| Codex | `codex` | `gpt-6-luna` | `reasoningEffort: xhigh` |

- Any other main chat: ask which of the three.
- Out of quota or unavailable: tell the user and ask which of the others (or local) to use. Never switch silently, and don't write the code yourself instead.
- Antigravity workers may start their shell outside the worktree: line 1 of the brief names the worktree path and says to run every command from there.

## Local

`pi` / `<provider>/<model>`, `thinking: high`, served on `http://127.0.0.1:8080/v1`. Check `/v1/models` first:

- The model you want is loaded → use it.
- Another model is loaded → ask before swapping. Never stop a running model without the user's OK.
- Nothing is loaded → start your server with `<your launch command>` and poll `/v1/models` until it answers.
- It won't start → tell the user and ask. Don't fall back to the cloud on your own.

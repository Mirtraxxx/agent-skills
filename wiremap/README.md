# WireMap

WireMap answers “who calls this?”, “what could break?” and “which tests touch it?”
from a local SQLite index. It gives you and your coding agent a way to follow
references without repeatedly reading whole files. No cloud account, Docker
service or telemetry. Source stays on your machine.

## Start here

Install [uv](https://docs.astral.sh/uv/) and [Git](https://git-scm.com), then run

```sh
uv tool install "git+https://github.com/Mirtraxxx/agent-skills#subdirectory=wiremap"
```

WireMap needs Python 3.11 or newer. uv downloads it if you don't have it.
Update with `uv tool upgrade wiremap`, remove with `uv tool uninstall wiremap`.

To try it on the small example project, clone this repo and run these inside its `wiremap` folder.

```sh
wiremap index tests/fixtures/mixed
wiremap find normalize --root tests/fixtures/mixed
wiremap callers utils.py::normalize --root tests/fixtures/mixed
wiremap impact normalize --depth 2 --root tests/fixtures/mixed
wiremap tests normalize --root tests/fixtures/mixed --json
```

For your own project, run `wiremap index .` at its root. Try `wiremap map` and
`wiremap status --check`. Reindex after edits. Unchanged files are skipped by
size and timestamp. Add `--verify` to hash them or `--rebuild` for a fresh graph.
Use `path/to/file.py::qualified_name` for ambiguous names.

The default database lives in your user data directory, keyed by repository
path. To override it, pass the same `--db` to every command. The scanner respects
Git ignore patterns, `.wiremapignore` and repeated `index --exclude` globs.
It skips links, binaries, files over 2 MiB and common generated or private
directories including `data`, `shots` and `vendor`.

## Connect an agent

Index the project first, then register the read-only stdio server.

```sh
codex mcp add wiremap -- wiremap mcp --root "/absolute/path/to/repo"
```

See [MCP setup](docs/mcp.md) for Claude Code, Codex and Antigravity.
Your MCP client controls what it sends to its model.

## Limits

WireMap parses Python, JavaScript/JSX, TypeScript/TSX, C and C++ syntax.
It has no compiler or SCIP integration. Dynamic dispatch, macros, aliases and
ambiguous names can hide real dependencies. Impact follows resolved edges.
Related tests and filename suggestions are leads, not coverage measurements.

## Reproduce the benchmark

From the checkout with dependencies installed, run

```sh
uv run pytest -q
uv run python -m bench.run --root tests/fixtures/mixed --db .wiremap/fixture.db --truth tests/fixtures/ground_truth.json --output .wiremap/results
```

Read `summary.md` for totals and `summary.json` for first-pass locations and
truncation. Without truth, the runner samples 30 questions with seed 42.
To save and replay a workload, run

```sh
uv run python -m bench.workloads --root . --db .wiremap/local.db --count 30 --seed 42 --output .wiremap/questions.json
uv run python -m bench.run --root . --db .wiremap/local.db --workload .wiremap/questions.json --output .wiremap/results
```

Both commands refresh the index before measurement. Repeat any `--exclude`
patterns on both. The runner uses 2 warmup passes and 10 measured passes by
default. It times the query and MCP text rendering on a persistent connection,
excluding indexing, connection setup and protocol overhead.

The baseline searches eligible files for the identifier, restricting tests
queries to test files. Except for find, it reads up to 10 lines on either side
of the first hit in each of up to 20 files. This measures retrieval cost.
Only WireMap returns graph answers scored against exact expected symbols.
Bytes count UTF-8 tool output. `est_tokens_chars4` rounds total bytes divided
by four up to estimate tokens without a tokenizer.

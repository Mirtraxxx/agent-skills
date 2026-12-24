# WireMap over MCP

## One-time global setup

Install WireMap with `uv tool install "git+https://github.com/Mirtraxxx/agent-skills#subdirectory=wiremap"`. In T3 Code, Claude Code,
Codex, or Antigravity, register one user-wide stdio server named `wiremap`
with command `wiremap` and arguments `["mcp", "--auto"]`.
`wiremap mcp` also defaults to auto mode.

Ask your agent to pass the active project's absolute folder as `root` on
**every call**, including for new projects and Git worktrees. For example,
`wiremap_find` accepts `{"root": "/path/to/worktree", "symbol": "normalize"}`.
Omitting `root` uses the server's working directory or its enclosing Git root.
A shared server cannot infer which project tab is active.

WireMap builds a separate index per resolved folder on first use. On Windows
the index lives at `%LOCALAPPDATA%\WireMap\repos\<hash>\graph.db`. Calls
within five seconds reuse the last check. The next call after that interval
updates the index incrementally. Use `wiremap_status` with the same `root`
and `check=true` to refresh immediately. Auto mode rejects `--db` and
`WIREMAP_DB`. Only enable it for trusted clients that may index local folders.

## Pinned read-only setup

To restrict a server to one repository, index it first and pin its absolute path.

```sh
wiremap index "/path/to/repo"
wiremap mcp --root "/path/to/repo"
```

Pinned mode never indexes automatically. Run the index command again after edits.
The next tool call sees the committed index. For a custom database, pass the
same `--db "/path/to/graph.db"` to both the index and MCP commands.

## Global client examples

### Claude Code

```sh
claude mcp add --scope user --transport stdio wiremap -- wiremap mcp --auto
```

### Codex

```sh
codex mcp add wiremap -- wiremap mcp --auto
```

### Antigravity

Open **MCP Servers > Manage MCP Servers > View raw config** and merge this
entry into [the MCP configuration](https://antigravity.google/docs/mcp/).

```json
{
  "mcpServers": {
    "wiremap": {
      "command": "wiremap",
      "args": ["mcp", "--auto"]
    }
  }
}
```

## Running from a checkout

To skip installation, configure the client to launch `uv` with these arguments.
Always pass the project folder on calls because `--directory` sets the server's cwd.

```sh
uv run --directory "/path/to/WireMap" wiremap mcp --auto
```

Try `wiremap_status` with `check=true` to check freshness. Use `wiremap_map`,
`wiremap_find`, `wiremap_callers`, `wiremap_impact`, and `wiremap_tests` to
explore the index. Qualify ambiguous symbols as `path/to/file.py::name`.
The server exposes no indexing, source reading, SQL, or shell tools.

"""MCP queries for a pinned index or projects indexed on demand."""

from contextlib import closing
import os
from pathlib import Path, PureWindowsPath
import sqlite3
from time import monotonic

from . import db, queries
from .indexer import index
from .output import render
from .paths import database, root_for


def _validate(target):
    if not target.strip():
        raise ValueError("Specify a symbol or repository-relative file")
    # Query targets are index keys, never filesystem lookups. Check both separators.
    path = PureWindowsPath(target.partition("::")[0])
    if path.anchor or ".." in path.parts:
        raise ValueError("Use a repository-relative path without '..'")


def _project(path):
    if path is not None and not path.strip():
        raise ValueError("Pass a project folder as root")
    try:
        root = root_for(path)
    except (OSError, RuntimeError) as exc:
        raise ValueError("Pass an existing project folder as root") from exc
    if not root.is_dir() or root == root.parent or (
        root == Path.home().resolve() and not (root / ".git").exists()
    ):
        raise ValueError("Pass a project folder as root, avoiding drive roots and bare home folders")
    return root


def run_stdio(root, db_path, *, auto=False):
    from mcp.server.fastmcp import FastMCP
    from mcp.types import ToolAnnotations

    usage = (
        " Use WireMap tools (wiremap_map, wiremap_find, wiremap_callers, wiremap_impact, "
        "wiremap_tests) as the primary source for definitions, callers, downstream impact, "
        "and related tests. Trust returned paths and line numbers instead of repeating the "
        "same lookup with grep or re-reading every caller file; only read files when you "
        "need function body logic or dynamic/string references outside the syntax graph."
    )
    instructions = (
        (
            "Pass the active project's absolute folder or Git worktree path as root on every "
            "tool call. Omitting root uses the server's working directory or enclosing Git root."
            if auto else "This server is pinned to one repository. Omit root on tool calls."
        ) + usage
    )
    server = FastMCP("WireMap", instructions=instructions, log_level="WARNING")
    tool = server.tool(annotations=ToolAnnotations(readOnlyHint=True), structured_output=False)

    pinned = root
    checked = {}

    def read(command, target=None, limit=20, depth=3, check=False, *, root=None):
        if target is not None:
            _validate(target)
        if auto:
            root = _project(root)
            path = database(root)
            if (check or root not in checked or monotonic() - checked[root] >= 5
                    or not path.is_file()):
                try:
                    index(root, path)
                except ValueError as exc:
                    if "version mismatch" not in str(exc):
                        raise
                    # The index also reports this error for a different project root.
                    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as conn:
                        if db.metadata(conn).get("root") != os.path.normcase(str(root)):
                            raise
                    index(root, path, rebuild=True)
                checked[root] = monotonic()
        else:
            if root is not None and root_for(root) != pinned:
                raise ValueError("This server is pinned to a different project")
            root, path = pinned, db_path
        limit = max(1, min(limit, 100))
        depth = max(1, min(depth, 10))
        # connect starts a read transaction. Closing it releases this call's snapshot.
        with closing(db.connect(path, root, readonly=True)) as conn:
            if command == "status":
                result = queries.status(conn, root, check)
            elif command == "map":
                result = queries.overview(conn, root, limit)
            else:
                if command != "find":
                    definitions = queries.find(conn, target, prefix=False)
                    if not any(not row["declaration"] for row in definitions):
                        if command == "callers" or not conn.execute(
                            "SELECT 1 FROM files WHERE path=?", (target,)
                        ).fetchone():
                            raise ValueError(f"No indexed definition or file for {target!r}")
                result = queries.query(conn, command, target, limit, depth)
                if command == "find" and not result["results"]:
                    raise ValueError(f"No indexed symbol matching {target!r}")
        return render(result, False)

    @tool
    def wiremap_status(check: bool = False, root: str | None = None) -> str:
        """Show index counts. Set check to refresh in auto mode or check pinned freshness."""
        return read("status", check=check, root=root)

    @tool
    def wiremap_find(symbol: str, limit: int = 20, root: str | None = None) -> str:
        """Find symbols by name or prefix, optionally path::name."""
        return read("find", symbol, limit, root=root)

    @tool
    def wiremap_callers(symbol: str, limit: int = 20, root: str | None = None) -> str:
        """List calls, inheritance, exception and type references. Use path::name to disambiguate."""
        return read("callers", symbol, limit, root=root)

    @tool
    def wiremap_impact(target: str, depth: int = 3, limit: int = 20,
                       root: str | None = None) -> str:
        """Trace dependents of a symbol or repository-relative file up to 10 levels."""
        return read("impact", target, limit, depth, root=root)

    @tool
    def wiremap_tests(target: str, limit: int = 20, root: str | None = None) -> str:
        """List related tests for a symbol or repository-relative file."""
        return read("tests", target, limit, root=root)

    @tool
    def wiremap_map(limit: int = 20, root: str | None = None) -> str:
        """Summarize languages, directories and heavily referenced symbols."""
        return read("map", limit=limit, root=root)

    server.run(transport="stdio")

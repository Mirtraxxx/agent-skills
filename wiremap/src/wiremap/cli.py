import argparse
import os
from contextlib import closing
from dataclasses import asdict
import sqlite3

from . import db, queries
from .indexer import index
from .output import render
from .paths import database, root_for


def main(argv=None):
    parser = argparse.ArgumentParser(prog="wiremap")
    commands = parser.add_subparsers(dest="command", required=True)
    mcp = commands.add_parser("mcp", help="Serve WireMap queries over MCP stdio")
    mode = mcp.add_mutually_exclusive_group()
    mode.add_argument("--root", help="Pin a pre-indexed repository for read-only access")
    mode.add_argument("--auto", action="store_true", help="Index projects on demand (default)")
    mcp.add_argument("--db")
    for command in ("index", "status", "find", "callers", "impact", "tests", "map"):
        sub = commands.add_parser(command)
        sub.add_argument("--db")
        sub.add_argument("--json", action="store_true")
        if command == "index":
            sub.add_argument("root")
            sub.add_argument("--verify", action="store_true")
            sub.add_argument("--rebuild", action="store_true")
            sub.add_argument("--exclude", action="append", default=[])
            continue
        sub.add_argument("--root")
        if command == "status":
            sub.add_argument("--check", action="store_true")
            continue
        sub.add_argument("--limit", type=int, default=20)
        if command != "map":
            sub.add_argument("target")
        if command == "impact":
            sub.add_argument("--depth", type=int, default=3)
    args = parser.parse_args(argv)
    try:
        if args.command == "mcp":
            from .mcp_server import run_stdio
            auto = args.auto or args.root is None
            if auto and (args.db is not None or os.getenv("WIREMAP_DB")):
                parser.error("--db and WIREMAP_DB require a pinned mcp --root")
            root = None if auto else root_for(args.root)
            return run_stdio(root, None if auto else database(root, args.db), auto=auto)
        root = root_for(args.root)
        path = database(root, args.db)
        if args.command == "index":
            result = asdict(index(root, path, verify=args.verify, rebuild=args.rebuild,
                                  exclude=args.exclude))
        else:
            if not path.is_file() or (args.command == "status" and args.check):
                index(root, path)
            try:
                conn = db.connect(path, root, readonly=True)
            except ValueError as exc:
                if "version mismatch" not in str(exc) and "Run index first" not in str(exc):
                    raise
                index(root, path, rebuild="version mismatch" in str(exc))
                conn = db.connect(path, root, readonly=True)
            with closing(conn):
                if args.command == "status":
                    result = queries.status(conn, root, args.check)
                elif args.command == "map":
                    result = queries.overview(conn, root, args.limit)
                else:
                    result = queries.query(conn, args.command, args.target, args.limit,
                                           getattr(args, "depth", 3))
        print(render(result, args.json))
    except (OSError, sqlite3.Error, ValueError) as exc:
        parser.error(str(exc))

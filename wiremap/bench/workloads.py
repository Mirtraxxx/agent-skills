"""Generate a stable JSON list of command/target pairs from a local index."""

import argparse
from contextlib import closing
import json
from pathlib import Path
import random

from wiremap.db import connect
from wiremap.indexer import index

COMMANDS = ("find", "callers", "impact", "tests")


def generate(conn, count, seed):
    rows = conn.execute("""
        SELECT f.path, s.qualified, s.end_line > s.line AS multiline,
               (SELECT count(*) FROM edges WHERE target=s.id) AS incoming
        FROM symbols s JOIN files f ON f.id=s.file_id
        WHERE NOT s.declaration AND NOT f.failed
        GROUP BY f.path, s.qualified HAVING count(*)=1
        ORDER BY f.path, s.qualified
    """).fetchall()
    if not rows:
        raise ValueError("No queryable definitions in the index")
    rng = random.Random(seed)
    rng.shuffle(rows)
    rows.sort(key=lambda r: (r["incoming"] >= 2, r["multiline"] or r["incoming"] > 0),
              reverse=True)
    # Rotate commands on each pass so even small indexes get varied questions.
    workload = []
    for i in range(count):
        cycle, offset = divmod(i, len(rows))
        path, name, *_ = rows[offset]
        command = COMMANDS[(i + (cycle if len(rows) % 2 == 0 else 0)) % len(COMMANDS)]
        workload.append(dict(command=command, target=f"{path}::{name}"))
    return workload


def parser():
    p = argparse.ArgumentParser()
    p.add_argument("--root", required=True, type=Path)
    p.add_argument("--db", required=True, type=Path)
    p.add_argument("--exclude", action="append", default=[])
    p.add_argument("--count", type=int, default=30)
    p.add_argument("--seed", type=int, default=42)
    return p


def main():
    p = parser()
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    if args.count < 1:
        p.error("count must be positive")
    root, path = args.root.resolve(strict=True), args.db.resolve()
    index(root, path, exclude=args.exclude, verify=True)
    with closing(connect(path, root, readonly=True)) as conn:
        workload = generate(conn, args.count, args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(workload, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

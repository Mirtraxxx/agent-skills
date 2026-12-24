"""Compare local text search with warm WireMap queries."""

from contextlib import closing
import json
from pathlib import Path
from time import perf_counter

from wiremap import db, queries
from wiremap.indexer import index
from wiremap.output import render

from . import baseline, metrics, workloads


def measure(conn, command, target):
    start = perf_counter()
    result = queries.query(conn, command, target)
    size = len(render(result, False).encode())
    elapsed = (perf_counter() - start) * 1000
    locations = [f"{r['path']}::{r['qualified']}" for r in result["results"]]
    return dict(tool_calls=1, bytes=size, elapsed_ms=elapsed, locations=locations,
                truncated_results=result["truncated"])


def questions(args, conn):
    if args.truth:
        truth = json.loads(args.truth.read_text("utf-8"))
        return [dict(command=cmd, target=target, expected=expected)
                for target, commands in truth.items() for cmd, expected in commands.items()]
    if args.workload:
        return json.loads(args.workload.read_text("utf-8"))
    return workloads.generate(conn, args.count, args.seed)


def benchmark(args, conn, tasks):
    samples = {"baseline": [], "wiremap": []}
    actual, expected, details = set(), set(), []
    for iteration in range(-args.warmups, args.repetitions):
        for i, task in enumerate(tasks):
            cmd, target = task["command"], task["target"]
            naive = baseline.measure(args.root, args.exclude, cmd, target)
            graph = measure(conn, cmd, target)
            if iteration < 0:
                continue
            for key, row in (("baseline", naive), ("wiremap", graph)):
                samples[key].append({k: row[k] for k in ("tool_calls", "bytes", "elapsed_ms")})
            if iteration == 0:
                details.append(dict(**task, baseline=naive, wiremap=graph))
                if args.truth:
                    actual.update((i, loc) for loc in graph["locations"])
                    expected.update((i, loc) for loc in task["expected"])

    report = {key: metrics.summarize(rows) for key, rows in samples.items()}
    report.update(questions=len(tasks), repetitions=args.repetitions, warmups=args.warmups,
                  seed=args.seed, exclude=args.exclude, storage=metrics.storage(args.db),
                  first_pass=details)
    report["reduction_pct"] = {
        k: metrics.reduction(v, report["wiremap"][k]) for k, v in report["baseline"].items()
    }
    if args.truth:
        report["wiremap_quality"] = metrics.scores(actual, expected)
    return report


def markdown(report):
    lines = ["# WireMap local benchmark", "",
             f"{report['questions']} questions × {report['repetitions']} measured passes "
             f"after {report['warmups']} warmups. "
             f"DB {report['storage']['db_bytes']} bytes, WAL {report['storage']['wal_bytes']} bytes.",
             "", "| Metric | Baseline | WireMap | Reduction |", "|---|---:|---:|---:|"]
    for key, value in report["baseline"].items():
        other = report["wiremap"][key]
        pct = report["reduction_pct"][key]
        change = "n/a" if pct is None else f"{pct:.1f}%"
        fmt = ".3f" if key.endswith("_ms") else ""
        lines.append(f"| {key} | {value:{fmt}} | {other:{fmt}} | {change} |")
    if quality := report.get("wiremap_quality"):
        lines.extend(["", "WireMap exact symbol matches (micro) — " +
                      ", ".join(f"{k} {v:.2%}" for k, v in quality.items())])
    lines.extend(["", "Warm query + rendering only. Search returns text locations, not graph answers.",
                  "est_tokens_chars4 estimates total UTF-8 bytes divided by four, rounded up."])
    return "\n".join(lines) + "\n"


def main(argv=None):
    p = workloads.parser()
    source = p.add_mutually_exclusive_group()
    source.add_argument("--truth", type=Path)
    source.add_argument("--workload", type=Path)
    p.add_argument("--repetitions", type=int, default=10)
    p.add_argument("--warmups", type=int, default=2)
    p.add_argument("--output", type=Path, default=Path(".wiremap/benchmark"))
    args = p.parse_args(argv)
    if min(args.count, args.repetitions) < 1 or args.warmups < 0:
        p.error("count and repetitions must be positive, warmups nonnegative")
    args.root, args.db = args.root.resolve(strict=True), args.db.resolve()
    index(args.root, args.db, exclude=args.exclude, verify=True)
    with closing(db.connect(args.db, args.root, readonly=True)) as conn:
        tasks = questions(args, conn)
        if not tasks or any(t["command"] not in workloads.COMMANDS for t in tasks):
            p.error("Provide at least one question and use supported commands")
        report = benchmark(args, conn, tasks)
    args.output.mkdir(parents=True, exist_ok=True)
    table = markdown(report)
    (args.output / "summary.json").write_text(json.dumps(report, indent=2) + "\n", "utf-8")
    (args.output / "summary.md").write_text(table, "utf-8")
    print(table, end="")


if __name__ == "__main__":
    main()

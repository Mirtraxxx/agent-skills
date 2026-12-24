from math import ceil
from pathlib import Path
from statistics import median


def scores(actual, expected):
    actual, expected = set(actual), set(expected)
    hits = len(actual & expected)
    return dict(precision=hits / len(actual) if actual else float(not expected),
                recall=hits / len(expected) if expected else 1.0,
                f1=2 * hits / (len(actual) + len(expected)) if actual or expected else 1.0)


def reduction(baseline, wiremap):
    return 100 * (baseline - wiremap) / baseline if baseline else None


def summarize(samples):
    times = sorted(row["elapsed_ms"] for row in samples)
    result = dict(median_ms=median(times), p95_ms=times[ceil(.95 * len(times)) - 1])
    for key in ("tool_calls", "bytes"):
        values = [row[key] for row in samples]
        result["median_" + key] = median(values)
        result["total_" + key] = sum(values)
    result["est_tokens_chars4"] = ceil(result["total_bytes"] / 4)
    return result


def storage(path):
    wal = Path(str(path) + "-wal")
    return dict(db_bytes=path.stat().st_size, wal_bytes=wal.stat().st_size if wal.exists() else 0)

from contextlib import closing
import json
from pathlib import Path
import sys

import pytest

# The checkout-only benchmark is outside the installed src package.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bench import baseline, metrics, run, workloads
sys.path.pop(0)
from conftest import FIXTURES, MIXED
from wiremap.db import connect
from wiremap.indexer import index


def test_metrics():
    assert metrics.scores("abc", "ad") == pytest.approx(
        dict(precision=1/3, recall=1/2, f1=2/5))
    assert metrics.reduction(80, 20) == 75
    assert metrics.reduction(20, 30) == -50
    assert metrics.reduction(0, 0) is None
    stats = metrics.summarize([dict(elapsed_ms=i, bytes=5, tool_calls=1)
                               for i in range(1, 21)])
    assert stats == dict(median_ms=10.5, p95_ms=19, median_bytes=5, total_bytes=100,
                         median_tool_calls=1, total_tool_calls=20, est_tokens_chars4=25)


def test_fixture_benchmark(tmp_path):
    run.main(["--root", str(MIXED), "--db", str(tmp_path / "graph.db"),
              "--truth", str(FIXTURES / "ground_truth.json"), "--output", str(tmp_path),
              "--warmups", "1", "--repetitions", "2"])
    report = json.loads((tmp_path / "summary.json").read_text("utf-8"))
    assert report["wiremap_quality"] == dict(precision=1, recall=1, f1=1)
    assert report["questions"] == 10
    assert report["wiremap"]["total_tool_calls"] == 20
    assert report["baseline"]["total_tool_calls"] > 20
    assert report["storage"]["db_bytes"] > 0
    assert (tmp_path / "summary.md").read_text("utf-8") == run.markdown(report)


def test_search_budget(tmp_path):
    for i in range(22):
        (tmp_path / f"{i:02}.py").write_text("café()\ncafé()\n", "utf-8")
    result = baseline.measure(tmp_path, ["21.py"], "callers", "café")
    assert result["tool_calls"] == 21
    assert result["truncated_files"] == 1
    assert len(result["locations"]) == 42
    assert result["bytes"] == len("\n".join(result["locations"]).encode()) + 20 * len(
        "1: café()\n2: café()".encode())
    assert baseline.measure(tmp_path, [], "tests", "café")["locations"] == []


def test_generation(graph):
    tasks = workloads.generate(graph, 12, 42)
    assert tasks == workloads.generate(graph, 12, 42)
    assert {t["command"] for t in tasks} == set(workloads.COMMANDS)
    for task in tasks:
        run.measure(graph, **task)


def test_rebuild_reclaims_space(tmp_path):
    path = tmp_path / "graph.db"
    index(MIXED, path)
    with closing(connect(path, MIXED)) as conn, conn:
        conn.execute("INSERT INTO meta VALUES ('padding', zeroblob(1000000))")
    before = path.stat().st_size
    index(MIXED, path, rebuild=True)
    assert path.stat().st_size < before

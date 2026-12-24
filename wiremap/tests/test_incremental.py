from contextlib import closing
import os

import pytest

from wiremap import indexer
from wiremap.db import connect
from wiremap.indexer import index
from wiremap.queries import query, status


def test_hash_and_verify(tmp_path):
    path = tmp_path / "graph.db"
    src = tmp_path / "a.py"
    src.write_text("def aaa(): pass")
    assert index(tmp_path, path).reparsed == 1
    run = index(tmp_path, path)
    assert run.reparsed == run.rehashed == 0
    timestamp = src.stat().st_mtime_ns + 2_000_000_000
    os.utime(src, ns=(timestamp, timestamp))
    run = index(tmp_path, path)
    assert run.rehashed == 1 and run.reparsed == 0
    src.write_text("def bbb(): pass")
    os.utime(src, ns=(timestamp, timestamp))
    assert index(tmp_path, path).reparsed == 0
    assert index(tmp_path, path, verify=True).reparsed == 1
    with closing(connect(path, tmp_path, readonly=True)) as db:
        assert query(db, "find", "bbb")["results"]


def test_reresolve(tmp_path):
    path = tmp_path / "graph.db"
    (tmp_path / "caller.py").write_text("def run(): work()")
    first = tmp_path / "one.py"
    second = tmp_path / "two.py"

    def check(resolved, ambiguous, reparsed):
        assert index(tmp_path, path).reparsed == reparsed
        with closing(connect(path, tmp_path, readonly=True)) as db:
            stats = status(db, tmp_path)
            assert (stats["resolved"], stats["ambiguous"]) == (resolved, ambiguous)
            if resolved:
                assert query(db, "callers", "work")["results"][0]["qualified"] == "run"

    check(0, 0, 1)
    first.write_text("def work(): pass")
    check(1, 0, 1)
    second.write_text(first.read_text())
    check(0, 1, 1)
    first.unlink()
    check(1, 0, 0)
    second.rename(first)
    check(1, 0, 1)
    first.unlink()
    check(0, 0, 0)


def test_traversal_failure_rolls_back(tmp_path, monkeypatch):
    path = tmp_path / "graph.db"
    (tmp_path / "a.py").write_text("def a(): pass")
    index(tmp_path, path)

    def fail(*args):
        raise PermissionError()

    monkeypatch.setattr(indexer, "scan", fail)
    with pytest.raises(PermissionError):
        index(tmp_path, path, rebuild=True)
    with closing(connect(path, tmp_path, readonly=True)) as db:
        assert status(db, tmp_path)["files"] == 1

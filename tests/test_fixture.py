import json

import pytest

from conftest import FIXTURES, MIXED
from wiremap.queries import query, status


@pytest.mark.parametrize("target,truth", json.loads(
    (FIXTURES / "ground_truth.json").read_text()).items())
def test_ground_truth(graph, target, truth):
    for command, expected in truth.items():
        rows = query(graph, command, target)["results"]
        assert sorted(f"{r['path']}::{r['qualified']}" for r in rows) == sorted(expected)


def test_exclusions_and_failures(graph):
    paths = {r[0] for r in graph.execute("SELECT path FROM files")}
    assert not any(p.startswith(("data/", "shots/", "vendor/", "ignored/")) for p in paths)
    assert len(paths) == 14
    stats = status(graph, MIXED, True)
    assert stats["failed"] == stats["ambiguous"] == 1
    assert stats["stale"] == 0
    assert not graph.execute("""SELECT * FROM refs JOIN edges ON ref=refs.id
                              WHERE name IN ('duplicate','unavailable','normalize')""").fetchall()
    assert len(query(graph, "find", "engine_tick")["results"]) == 2


def test_depth_and_cycles(graph):
    def impact(name, depth):
        return [r["qualified"] for r in query(graph, "impact", name, depth=depth)["results"]]
    assert impact("left", 100) == ["right"]
    assert impact("recursive", 100) == []
    assert impact("normalize", 1) == ["process"]
    assert impact("normalize", 2) == ["process", "test_process"]
    assert impact("normalize", 0) == []


def test_ambiguous_query(graph):
    with pytest.raises(ValueError, match="Ambiguous"):
        query(graph, "callers", "duplicate")
    assert not query(graph, "callers", "other.py::duplicate")["results"]
    assert query(graph, "find", "player.cpp::Player::update")["results"][0]["line"] == 3

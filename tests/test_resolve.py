from contextlib import closing

from wiremap.db import connect
from wiremap.indexer import index
from wiremap.output import plain
from wiremap.queries import query, status


def test_exception_references_and_sites(tmp_path):
    (tmp_path / "mod.py").write_text("class MyError(Exception): pass")
    (tmp_path / "client.py").write_text("""import mod
from mod import MyError
class SubError(MyError): pass
def handle(x):
    try:
        raise MyError
    except MyError:
        pass
    except (mod.MyError, ValueError):
        pass
    isinstance(x, MyError)
    MyError()
    MyError()
""")
    (tmp_path / "test_client.py").write_text("""import pytest
from mod import MyError
def test_error():
    with pytest.raises(MyError):
        pass
""")
    path = tmp_path / "graph.db"
    index(tmp_path, path)
    with closing(connect(path, tmp_path, readonly=True)) as db:
        callers = query(db, "callers", "MyError")
        assert [(r["qualified"], r["site"], r["kind"]) for r in callers["results"]] == [
            ("SubError", 3, "inherits"), ("handle", 6, "raise"), ("handle", 7, "except"),
            ("handle", 9, "except"), ("handle", 11, "type_ref"), ("handle", 12, "call"),
            ("handle", 13, "call"), ("test_error", 4, "type_ref")]
        impact = query(db, "impact", "MyError")
        assert [r["qualified"] for r in impact["results"]] == ["SubError", "handle", "test_error"]
        tests = query(db, "tests", "MyError")
        assert [r["qualified"] for r in tests["results"]] == ["test_error"]
        for result in (callers, impact, tests):
            assert result["definition"] == dict(path="mod.py", line=1, qualified="MyError", kind="class")
            assert next(plain(result)) == "definition mod.py:1 MyError (class)"
        assert "definition" not in query(db, "impact", "client.py")
        assert "definition" not in query(db, "find", "MyError")


def test_explicit_import_wins_and_missing_import_blocks_guess(tmp_path):
    (tmp_path / "a.py").write_text("def work(): pass")
    (tmp_path / "b.py").write_text("def work(): pass\ndef unique(): pass")
    (tmp_path / "client.py").write_text("""import a as lib
from absent import unique
def run():
    lib.work()
    unique()
""")
    path = tmp_path / "graph.db"
    index(tmp_path, path)
    with closing(connect(path, tmp_path, readonly=True)) as db:
        assert status(db, tmp_path)["missing"] == 1
        assert not query(db, "callers", "unique")["results"]
        assert not query(db, "callers", "b.py::work")["results"]
        assert query(db, "callers", "a.py::work")["results"][0]["confidence"] == "explicit_import"


def test_test_suggestions_separate_and_truncation(tmp_path):
    (tmp_path / "thing.py").write_text("def start(): pass\ndef a(): start()\ndef b(): start()")
    (tmp_path / "test_thing.py").write_text("def test_other(): pass")
    path = tmp_path / "graph.db"
    index(tmp_path, path)
    with closing(connect(path, tmp_path, readonly=True)) as db:
        tests = query(db, "tests", "start")
        assert tests["results"] == []
        assert tests["suggestions"]["results"] == [{"path": "test_thing.py"}]
        assert query(db, "callers", "start", limit=1)["truncated"] == 1


def test_heuristic_ignores_builtins_and_test_helpers(tmp_path):
    (tmp_path / "deck.py").write_text("def next(): pass\ndef local(): next()")
    (tmp_path / "other.py").write_text("def use(x): return next(x)")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_helper.py").write_text("def say(): pass")
    (tmp_path / "app.py").write_text("def run(): say()")
    path = tmp_path / "graph.db"
    index(tmp_path, path)
    with closing(connect(path, tmp_path, readonly=True)) as db:
        next_callers = query(db, "callers", "deck.py::next")["results"]
        assert [r["path"] for r in next_callers] == ["deck.py"]
        assert query(db, "callers", "tests/test_helper.py::say")["results"] == []


def test_direct_reexport_resolves_to_origin(tmp_path):
    pkg = tmp_path / "pkg"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("")
    (pkg / "common.py").write_text("def helper(): pass\n")
    (pkg / "orchestrator.py").write_text("from .common import helper\n")
    (pkg / "settings.py").write_text("from pkg.orchestrator import helper\ndef run(): helper()\n")
    path = tmp_path / "graph.db"
    index(tmp_path, path)
    with closing(connect(path, tmp_path, readonly=True)) as db:
        callers = query(db, "callers", "pkg/common.py::helper")["results"]
        assert [(r["path"], r["qualified"], r["confidence"]) for r in callers] == [
            ("pkg/settings.py", "run", "explicit_import")
        ]


def test_attribute_access_through_reexport_module(tmp_path):
    pkg = tmp_path / "pkg"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("")
    (pkg / "common.py").write_text("def helper(): pass\n")
    (pkg / "orchestrator.py").write_text("from .common import helper\n")
    (tmp_path / "check.py").write_text("from pkg import orchestrator\ndef run(): orchestrator.helper()\n")
    path = tmp_path / "graph.db"
    index(tmp_path, path)
    with closing(connect(path, tmp_path, readonly=True)) as db:
        callers = query(db, "callers", "pkg/common.py::helper")["results"]
        assert [(r["path"], r["qualified"], r["confidence"]) for r in callers] == [
            ("check.py", "run", "explicit_import")
        ]


def test_multihop_dotted_qualifier_chain(tmp_path):
    pkg = tmp_path / "pkg"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("")
    (pkg / "comfy.py").write_text("class MyError(Exception): pass\n")
    (pkg / "orchestrator.py").write_text("from . import comfy\n")
    (tmp_path / "test_orch.py").write_text("""import pytest
from pkg import orchestrator
def test_boom():
    try:
        raise orchestrator.comfy.MyError()
    except orchestrator.comfy.MyError:
        pass
    with pytest.raises(orchestrator.comfy.MyError):
        pass
""")
    path = tmp_path / "graph.db"
    index(tmp_path, path)
    with closing(connect(path, tmp_path, readonly=True)) as db:
        callers = query(db, "callers", "pkg/comfy.py::MyError")["results"]
        assert [(r["path"], r["qualified"], r["kind"], r["confidence"]) for r in callers] == [
            ("test_orch.py", "test_boom", "call", "explicit_import"),
            ("test_orch.py", "test_boom", "except", "explicit_import"),
            ("test_orch.py", "test_boom", "type_ref", "explicit_import"),
        ]
        tests = query(db, "tests", "pkg/comfy.py::MyError")["results"]
        assert [r["qualified"] for r in tests] == ["test_boom"]


def test_reexport_cycle_terminates_unresolved(tmp_path):
    (tmp_path / "a.py").write_text("from .b import x\ndef call_x(): x()\n")
    (tmp_path / "b.py").write_text("from .a import x\n")
    path = tmp_path / "graph.db"
    index(tmp_path, path)
    with closing(connect(path, tmp_path, readonly=True)) as db:
        stats = status(db, tmp_path)
        assert stats["resolved"] == 0
        assert stats["missing"] == 1


def test_reexport_ambiguity_is_preserved(tmp_path):
    pkg = tmp_path / "pkg"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("")
    (pkg / "a.py").write_text("def helper(): pass\n")
    (pkg / "b.py").write_text("def helper(): pass\n")
    (pkg / "orchestrator.py").write_text("from .a import helper\nfrom .b import helper\n")
    (tmp_path / "client.py").write_text("from pkg.orchestrator import helper\ndef run(): helper()\n")
    path = tmp_path / "graph.db"
    index(tmp_path, path)
    with closing(connect(path, tmp_path, readonly=True)) as db:
        assert query(db, "callers", "pkg/a.py::helper")["results"] == []
        assert query(db, "callers", "pkg/b.py::helper")["results"] == []
        assert status(db, tmp_path)["ambiguous"] == 1


def test_js_reexport_resolves_to_base(tmp_path):
    (tmp_path / "base.ts").write_text("export function fn() {}\n")
    (tmp_path / "index.ts").write_text("export { fn } from './base';\n")
    (tmp_path / "client.ts").write_text("import { fn } from './index';\nexport function run() { fn(); }\n")
    path = tmp_path / "graph.db"
    index(tmp_path, path)
    with closing(connect(path, tmp_path, readonly=True)) as db:
        callers = query(db, "callers", "base.ts::fn")["results"]
        assert [(r["path"], r["qualified"], r["confidence"]) for r in callers] == [
            ("client.ts", "run", "explicit_import")
        ]


def test_compact_plain_formatting():
    callers = {
        "definition": {"path": "mod.py", "line": 1, "qualified": "target", "kind": "function"},
        "results": [
            {"id": 1, "path": "a.py", "line": 10, "qualified": "fn", "site": 12,
             "confidence": "explicit_import", "kind": "call"},
            {"id": 2, "path": "b.py", "line": 5, "qualified": "Sub", "site": 5,
             "confidence": "same_file", "kind": "inherits"},
            {"id": 3, "path": "c.py", "line": 9, "qualified": "handle", "site": 14,
             "confidence": "explicit_qualified", "kind": "except"},
            {"id": 4, "path": "d.py", "line": 2, "qualified": "boom", "site": 3,
             "confidence": "same_scope", "kind": "raise"},
            {"id": 5, "path": "e.py", "line": 4, "qualified": "check", "site": 7,
             "confidence": "local_include", "kind": "type_ref"},
            {"id": 6, "path": "f.py", "line": 10, "qualified": "bar", "site": 12,
             "confidence": "heuristic", "kind": "call"},
        ],
        "truncated": 0,
    }
    assert list(plain(callers)) == [
        "definition mod.py:1 target (function)",
        "a.py:10 fn @12",
        "b.py:5 Sub @5 [inherits]",
        "c.py:9 handle @14 [except]",
        "d.py:2 boom @3 [raise]",
        "e.py:4 check @7 [type_ref]",
        "f.py:10 bar @12 [heuristic]",
    ]

    impact = {
        "definition": {"path": "mod.py", "line": 1, "qualified": "target", "kind": "function"},
        "results": [
            {"id": 1, "path": "a.py", "line": 1, "qualified": "one", "site": 2,
             "confidence": "explicit_import", "kind": "call", "depth": 1},
            {"id": 2, "path": "b.py", "line": 1, "qualified": "two", "site": 3,
             "confidence": "heuristic", "kind": "call", "depth": 2},
            {"id": 3, "path": "c.py", "line": 1, "qualified": "three", "site": 4,
             "confidence": "explicit_import", "kind": "except", "depth": 2},
        ],
        "truncated": 4,
    }
    assert list(plain(impact)) == [
        "definition mod.py:1 target (function)",
        "depth 1 (1)",
        "a.py:1 one @2",
        "depth 2 (2)",
        "b.py:1 two @3 [heuristic]",
        "c.py:1 three @4 [except]",
        "+4 more",
    ]

    tests = {
        "definition": {"path": "mod.py", "line": 1, "qualified": "target", "kind": "function"},
        "results": [
            {"id": 1, "path": "tests/t1.py", "line": 1, "qualified": "test_a", "site": 2,
             "confidence": "explicit_import", "kind": "call", "depth": 1},
            {"id": 2, "path": "tests/t2.py", "line": 1, "qualified": "test_b", "site": 3,
             "confidence": "explicit_import", "kind": "call", "depth": 2},
        ],
        "truncated": 5,
        "file_count": 4,
        "suggestions": {"results": [], "truncated": 0},
    }
    assert list(plain(tests)) == [
        "definition mod.py:1 target (function)",
        "7 tests in 4 files (2 shown, +5 more)",
        "depth 1 (1)",
        "tests/t1.py:1 test_a @2",
        "depth 2 (1)",
        "tests/t2.py:1 test_b @3",
        "filename suggestions",
        "0 results",
    ]

    empty_tests = {
        "results": [],
        "truncated": 0,
        "file_count": 0,
        "suggestions": {"results": [{"path": "test_mod.py"}], "truncated": 0},
    }
    assert list(plain(empty_tests)) == [
        "0 tests",
        "filename suggestions",
        "test_mod.py",
    ]

    found = {
        "results": [
            {"id": 1, "path": "utils.py", "line": 1, "qualified": "normalize",
             "kind": "function", "end_line": 3, "declaration": 0},
            {"id": 2, "path": "engine.h", "line": 2, "qualified": "engine_tick",
             "kind": "function", "end_line": 2, "declaration": 1},
        ],
        "truncated": 0,
    }
    assert list(plain(found)) == [
        "utils.py:1 normalize (function)",
        "engine.h:2 engine_tick (function) [declaration]",
    ]

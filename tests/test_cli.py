import json

from conftest import MIXED
from wiremap.cli import main


def test_cli(tmp_path, capsys):
    args = ["--db", str(tmp_path / "graph.db")]
    main(["index", str(MIXED), *args])
    capsys.readouterr()
    for command in ("find", "callers", "impact", "tests"):
        request = [command, "normalize", "--root", str(MIXED), *args]
        main(request)
        plain = capsys.readouterr().out
        main([*request, "--json"])
        data = json.loads(capsys.readouterr().out)
        assert data["results"]
        for row in data["results"]:
            assert f"{row['path']}:{row['line']} {row['qualified']}" in plain


def test_cli_auto_indexes_on_demand(tmp_path, capsys):
    db_path = tmp_path / "auto.db"
    assert not db_path.exists()
    main(["callers", "normalize", "--root", str(MIXED), "--db", str(db_path)])
    out = capsys.readouterr().out
    assert db_path.is_file()
    assert "pipeline.py:5 process @8" in out

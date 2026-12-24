from contextlib import closing
import os
import subprocess

from wiremap.db import connect
from wiremap.indexer import index
from wiremap.scan import scan, MAX_SIZE
from wiremap.queries import status


def test_scan(tmp_path):
    for directory in ("data", "SHOTS", "build-debug", "Dossie", "node_modules", "src"):
        folder = tmp_path / directory
        folder.mkdir()
        (folder / "ok.py").touch()
    (tmp_path / ".gitignore").write_text("*.js\n")
    (tmp_path / "src/.gitignore").write_text("!ok.js\nbad.py\n")
    (tmp_path / "src/.wiremapignore").write_text("temp.py\n")
    for name in ("bad.py", "ok.js", "bad.js", "temp.py", "custom.py"):
        (tmp_path / "src" / name).touch()
    (tmp_path / "big.c").write_bytes(b"a" * (MAX_SIZE + 1))
    (tmp_path / "binary.py").write_bytes(b"hello\0")
    path = tmp_path / "graph.db"
    index(tmp_path, path, exclude=["**/custom.py"])
    with closing(connect(path, tmp_path, readonly=True)) as db:
        assert status(db, tmp_path, check=True)["stale"] == 0
        assert {r[0] for r in db.execute("SELECT path FROM files")} == {"src/ok.py", "src/ok.js"}


def test_escape(tmp_path):
    folder = tmp_path / "repo"
    folder.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "secret.py").touch()
    link = folder / "escape"
    if os.name == "nt":
        subprocess.run(["powershell", "-NoProfile", "-Command",
                        "New-Item -ItemType Junction -Path './escape' -Target '../outside'"],
                       cwd=folder, check=True)
    else:
        link.symlink_to(outside, target_is_directory=True)
    assert link.is_dir()
    assert not list(scan(folder))

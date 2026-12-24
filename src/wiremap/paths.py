import hashlib
import os
from pathlib import Path
import sys


def root_for(path=None):
    if path:
        return Path(path).resolve(strict=True)
    cwd = Path.cwd().resolve()
    return next((p for p in (cwd, *cwd.parents) if (p / ".git").exists()), cwd)


def database(root, override=None):
    if value := override or os.getenv("WIREMAP_DB"):
        return Path(value).expanduser().resolve()
    key = hashlib.sha256(os.fsencode(os.path.normcase(str(root.resolve())))).hexdigest()
    if os.name == "nt":
        base = Path(os.getenv("LOCALAPPDATA") or Path.home() / "AppData/Local")
    elif sys.platform == "darwin":
        base = Path.home() / "Library/Application Support"
    else:
        base = Path(os.getenv("XDG_DATA_HOME") or Path.home() / ".local/share")
    return base / "WireMap/repos" / key / "graph.db"

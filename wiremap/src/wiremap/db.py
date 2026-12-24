import os
from pathlib import Path
import sqlite3
import tempfile

from . import parser_version, schema_version


def metadata(db):
    return dict(db.execute("SELECT key,value FROM meta"))


def update(db, **values):
    db.executemany("INSERT OR REPLACE INTO meta VALUES (?,?)",
                   [(k, str(v)) for k, v in values.items()])


class _Rebuild(sqlite3.Connection):
    """Publish the fresh file only after the index transaction succeeds."""

    destination = None

    def __exit__(self, exc_type, exc, traceback):
        super().__exit__(exc_type, exc, traceback)
        if exc_type is None:
            super().close()  # Checkpoint the private WAL before replacing the index.
            self.staged.replace(self.destination)

    def close(self):
        super().close()
        if self.destination is not None:
            self.staged.unlink(missing_ok=True)
            self.destination = None


def connect(path, root, *, readonly=False, rebuild=False):
    if not readonly:
        path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path.as_uri() + ("?mode=ro" if readonly else "?mode=rwc"),
                         uri=True, timeout=5)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys=ON")
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if tables and "meta" not in tables:
            raise ValueError("Unrecognized database")
        expected = dict(root=os.path.normcase(str(root)), schema=schema_version,
                        parser=parser_version)
        if tables:
            meta = metadata(db)
            if "schema" not in meta or "parser" not in meta:
                raise ValueError("Unrecognized database")
            if not rebuild and any(meta.get(k) != v for k, v in expected.items()):
                raise ValueError("Root or version mismatch, run index --rebuild")
        if not readonly:
            if rebuild:
                # Checkpoint and retire old sidecars. SQLite refuses if readers are busy.
                db.execute("PRAGMA journal_mode=DELETE").fetchone()
                db.close()
                with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
                    staged = Path(tmp.name)
                try:
                    db = sqlite3.connect(staged, factory=_Rebuild)
                except Exception:
                    staged.unlink(missing_ok=True)
                    raise
                db.staged, db.destination = staged, path
                db.row_factory = sqlite3.Row
                db.execute("PRAGMA foreign_keys=ON")
                tables = set()
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("BEGIN IMMEDIATE")
            if not tables:
                for sql in Path(__file__).with_name("schema.sql").read_text().split(";"):
                    if sql.strip():
                        db.execute(sql)
                update(db, **expected)
        elif not tables:
            raise ValueError("Run index first")
        else:
            db.execute("BEGIN")
        return db
    except Exception:
        db.close()
        raise


def replace(db, record, digest, result):
    db.execute("DELETE FROM files WHERE path=?", (record.path,))
    file_id = db.execute("INSERT INTO files VALUES(NULL,?,?,?,?,?,?)",
                         (record.path, record.language, record.mtime_ns, record.size,
                          digest, result.failed)).lastrowid
    ids = [db.execute("INSERT INTO symbols VALUES(NULL,?,?,?,?,?,?,?)",
                      (file_id, s.name, s.qualified, s.kind, s.line, s.end_line,
                       s.declaration)).lastrowid for s in result.symbols]
    db.executemany("INSERT INTO refs VALUES(NULL,?,?,?,?,?,?)", (
        (file_id, r.name, r.qualifier, ids[r.owner] if r.owner is not None else None,
         r.line, r.kind) for r in result.refs))
    db.executemany("INSERT INTO imports VALUES(?,?,?,?,?)", (
        (file_id, i.module, i.name, i.alias, i.line) for i in result.imports))

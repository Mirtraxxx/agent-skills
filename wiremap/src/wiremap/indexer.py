from contextlib import closing
from hashlib import blake2b
import json
from time import perf_counter

from . import db
from .models import IndexStats
from .parsers import parse
from .resolve import resolve
from .scan import scan, MAX_SIZE


def index(root, path, *, verify=False, rebuild=False, exclude=()):
    start = perf_counter()
    stats = IndexStats()
    with closing(db.connect(path, root, rebuild=rebuild)) as conn, conn:
        old = {r["path"]: r for r in conn.execute("SELECT * FROM files")}
        binary = json.loads(db.metadata(conn).get("binary", "{}"))
        skipped_binary = {}
        for f in scan(root, exclude):
            stats.scanned += 1
            fingerprint = [f.mtime_ns, f.size]
            if not verify and binary.get(f.path) == fingerprint:
                skipped_binary[f.path] = fingerprint
                stats.skipped += 1
                continue
            prev = old.get(f.path)
            if (prev and not verify and prev["mtime_ns"] == f.mtime_ns
                    and prev["size"] == f.size):
                old.pop(f.path)
                stats.skipped += 1
                continue
            with (root / f.path).open("rb") as stream:
                source = stream.read(MAX_SIZE + 1)
            if b"\0" in source or len(source) > MAX_SIZE:
                skipped_binary[f.path] = fingerprint
                stats.skipped += 1
                continue
            old.pop(f.path, None)
            digest = blake2b(source, digest_size=16).digest()
            stats.rehashed += 1
            if prev and prev["digest"] == digest:
                conn.execute("UPDATE files SET mtime_ns=?,size=? WHERE path=?",
                             (f.mtime_ns, f.size, f.path))
                stats.skipped += 1
                continue
            result = parse(source, f.language, f.path)
            db.replace(conn, f, digest, result)
            stats.reparsed += 1
            stats.failed += int(result.failed)
        conn.executemany("DELETE FROM files WHERE path=?", [(p,) for p in old])
        stats.deleted = len(old)
        if stats.deleted or stats.reparsed or "resolved" not in db.metadata(conn):
            resolve(conn)
        db.update(conn, exclude=json.dumps(exclude), binary=json.dumps(skipped_binary))
    stats.elapsed_ms = round((perf_counter() - start) * 1000)
    return stats

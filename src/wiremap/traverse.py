from collections import deque
from pathlib import PurePosixPath
import re

REVERSE = """
SELECT s.id,f.path,coalesce(s.qualified,'<module>') AS qualified,
       coalesce(s.line,r.line) AS line,r.line AS site,e.confidence,r.kind
FROM edges e JOIN refs r ON r.id=e.ref JOIN files f ON f.id=r.file_id
LEFT JOIN symbols s ON s.id=r.owner WHERE e.target=?
ORDER BY f.path,r.line
"""


def callers(db, ids):
    seen = set()
    for symbol in ids:
        for row in db.execute(REVERSE, (symbol,)):
            key = row["path"], row["id"], row["site"], row["kind"]
            if row["kind"] in ("call", "inherits", "except", "raise", "type_ref") and key not in seen:
                seen.add(key)
                yield dict(row)


def impact(db, ids, depth=3):
    queue = deque((i, 0) for i in ids)
    seen = set(ids)
    while queue:
        symbol, level = queue.popleft()
        if level >= depth:
            continue
        for row in db.execute(REVERSE, (symbol,)):
            key = row["id"] or row["path"]
            if key in seen:
                continue
            seen.add(key)
            yield dict(row, depth=level + 1)
            if row["id"]:
                queue.append((row["id"], level + 1))


def is_test(path, name=""):
    p = PurePosixPath(path.lower())
    return (bool({"test", "tests", "__tests__"} & set(p.parts))
            or re.search(r"(^test_|[._](test|spec)$)", p.stem)
            or name.split(".")[-1].split("::")[-1].startswith("test_"))


def related(db, ids, paths):
    hits = [r for r in impact(db, ids, 3) if is_test(r["path"], r["qualified"])]
    known = {r["path"] for r in hits}
    stems = {PurePosixPath(p).stem.lower() for p in paths}
    suggestions = []
    for (path,) in db.execute("SELECT path FROM files ORDER BY path"):
        stem = PurePosixPath(path).stem.lower()
        if path not in known and is_test(path) and any(
            stem in (s, "test_" + s, s + "_test", s + ".test", s + ".spec") for s in stems
        ):
            suggestions.append(dict(path=path))
    return hits, suggestions

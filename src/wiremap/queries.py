import json

from . import traverse
from .db import metadata
from .scan import scan

SYMBOLS = """SELECT s.id,f.path,s.qualified,s.kind,s.line,s.end_line,s.declaration
             FROM symbols s JOIN files f ON f.id=s.file_id """


def status(db, root, check=False):
    meta = metadata(db)
    result = {table: db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
              for table in ("files", "symbols", "refs", "imports", "edges")}
    result.update({k: int(meta[k]) for k in ("resolved", "ambiguous", "missing")})
    result["failed"] = db.execute("SELECT count(*) FROM files WHERE failed").fetchone()[0]
    if check:
        indexed = {r[0]: tuple(r[1:]) for r in db.execute("SELECT path,mtime_ns,size FROM files")}
        indexed.update({k: tuple(v) for k, v in json.loads(meta.get("binary", "{}")).items()})
        current = {f.path: (f.mtime_ns, f.size) for f in scan(root, json.loads(meta["exclude"]))}
        result["stale"] = sum(indexed.get(k) != current.get(k) for k in indexed.keys() | current.keys())
    return result


def find(db, target, prefix=True):
    path, sep, name = target.partition("::")
    if not sep or not db.execute("SELECT 1 FROM files WHERE path=?", (path,)).fetchone():
        path, name = "", target
    where = "WHERE (s.name=? OR s.qualified=?)"
    args = [name, name]
    if prefix:
        where = "WHERE (s.name=? OR s.qualified=? OR instr(s.name,?)=1 OR instr(s.qualified,?)=1)"
        args.extend([name, name])
    if path:
        where += " AND f.path=?"
        args.append(path)
    order = " ORDER BY (s.name=? OR s.qualified=?) DESC,s.declaration,f.path,s.line"
    return [dict(r) for r in db.execute(SYMBOLS + where + order, [*args, name, name])]


def page(rows, limit):
    return dict(results=rows[:limit], truncated=max(0, len(rows) - limit))


def query(db, command, target, limit=20, depth=3):
    limit = max(1, min(100, limit))
    if command == "find":
        return page(find(db, target), limit)
    matches = [s for s in find(db, target, False) if not s["declaration"]]
    if not matches and command in ("impact", "tests"):
        matches = [dict(r) for r in db.execute(SYMBOLS + "WHERE f.path=?", (target,))]
    elif len(matches) > 1:
        raise ValueError("Ambiguous symbol, specify path::qualified_name")
    ids = [s["id"] for s in matches]
    if command == "callers":
        result = page(list(traverse.callers(db, ids)), limit)
    elif command == "impact":
        result = page(list(traverse.impact(db, ids, depth)), limit)
    else:
        hits, suggestions = traverse.related(db, ids, {s["path"] for s in matches})
        result = dict(**page(hits, limit), suggestions=page(suggestions, limit),
                      file_count=len({r["path"] for r in hits}))
    if len(matches) == 1 and not matches[0]["declaration"]:
        result["definition"] = {k: matches[0][k] for k in ("path", "line", "qualified", "kind")}
    return result


def overview(db, root, limit):
    limit = max(1, min(limit, 100))
    dirs = db.execute("""SELECT CASE WHEN instr(path,'/') THEN substr(path,1,instr(path,'/')-1)
                       ELSE '.' END AS directory,count(*) AS files FROM files
                       GROUP BY directory ORDER BY files DESC,directory""")
    busy = db.execute("""SELECT f.path,s.qualified,s.line,count(*) AS incoming FROM edges e
                       JOIN symbols s ON s.id=e.target JOIN files f ON f.id=s.file_id
                       GROUP BY s.id ORDER BY incoming DESC,f.path,s.line""")
    return dict(counts=status(db, root),
                languages=dict(db.execute("SELECT language,count(*) FROM files GROUP BY language")),
                directories=page([dict(r) for r in dirs], limit),
                busiest=page([dict(r) for r in busy], limit))

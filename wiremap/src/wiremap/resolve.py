import builtins
from collections import defaultdict
import posixpath as pp
import re

from .db import update

MAX_IMPORT_DEPTH = 6
PY_BUILTINS = frozenset(name for name in dir(builtins) if not name.startswith("_"))
JS_BUILTINS = frozenset({
    "Object", "Array", "String", "Number", "Boolean", "Symbol", "BigInt",
    "Math", "Date", "JSON", "Map", "Set", "WeakMap", "WeakSet", "Promise",
    "Error", "TypeError", "RangeError", "SyntaxError", "RegExp", "URL",
    "URLSearchParams", "console", "fetch", "parseInt", "parseFloat",
    "isNaN", "isFinite", "setTimeout", "clearTimeout", "setInterval",
    "clearInterval", "queueMicrotask", "structuredClone", "encodeURI",
    "decodeURI", "encodeURIComponent", "decodeURIComponent", "globalThis",
})
_TEST_PATH_RE = re.compile(
    r"(?:^|/)(?:tests?|__tests__)/|(?:^|/)test_[^/]+$|_test\.[^/.]+$|\.test\.[^/.]+$|\.spec\.[^/.]+$",
    re.IGNORECASE,
)


def is_test_path(path):
    return bool(_TEST_PATH_RE.search(path))


def is_builtin(name, group):
    if group == "py":
        return name in PY_BUILTINS
    if group == "js":
        return name in JS_BUILTINS
    return False


def family(lang):
    return "native" if lang in ("c", "cpp") else "py" if lang == "python" else "js"


def module_paths(path, module, group):
    folder = pp.dirname(path)
    if group == "py":
        dots = len(module) - len(module.lstrip("."))
        base = module[dots:].replace(".", "/")
        if dots:
            base = pp.normpath(pp.join(folder, "../" * (dots - 1), base))
        return {base + ext for ext in (".py", ".pyi", "/__init__.py")}
    base = pp.normpath(pp.join(folder, module))
    if group == "native":
        return {base, module}
    stem, ext = pp.splitext(base)
    if ext in (".js", ".jsx", ".mjs", ".cjs"):
        base = stem
    return {base} | {base + prefix + suffix for prefix in ("", "/index")
                     for suffix in (".ts", ".tsx", ".js", ".jsx", ".mts", ".cts", ".mjs", ".cjs")}


def resolve(db):
    db.execute("DELETE FROM edges")
    files = {f["id"]: (f["path"], family(f["language"])) for f in db.execute("SELECT * FROM files")}
    file_ids = {path: fid for fid, (path, _) in files.items()}
    names = defaultdict(list)
    symbols = {}
    defs_by_file_name = defaultdict(list)
    for s in db.execute("SELECT * FROM symbols"):
        symbols[s["id"]] = s
        names[files[s["file_id"]][1], s["name"]].append(s)
        if not s["declaration"]:
            defs_by_file_name[s["file_id"], s["name"]].append(s)
    imports = defaultdict(list)
    exports = {}
    for i in db.execute("SELECT * FROM imports"):
        path, group = files[i["file_id"]]
        if group == "js" and not i["module"]:
            exports[path, i["alias"]] = i["name"]
        else:
            imports[i["file_id"]].append((i, module_paths(path, i["module"], group)))

    def existing_modules(paths, group):
        return {
            dest_fid for dest in paths
            if (dest_fid := file_ids.get(dest)) is not None and files[dest_fid][1] == group
        }

    def follow_import(fid, imp, paths, group, depth, visited):
        mods = set()
        syms = {}
        if not imp["name"]:
            mods |= existing_modules(paths, group)
            return mods, syms
        target_name = imp["name"]
        for dest_fid in existing_modules(paths, group):
            m, s = resolve_attr(dest_fid, target_name, group, depth + 1, visited)
            mods |= m
            syms.update(s)
        if not mods and not syms and group == "py" and target_name != "*":
            sep_dot = "" if imp["module"].endswith(".") else "."
            submod = imp["module"] + sep_dot + target_name
            mods |= existing_modules(module_paths(files[fid][0], submod, group), group)
        return mods, syms

    def resolve_attr(fid, sym_name, group, depth=0, visited=None):
        if depth > MAX_IMPORT_DEPTH:
            return set(), {}
        if visited is None:
            visited = set()
        key = (fid, sym_name)
        if key in visited:
            return set(), {}
        visited = visited | {key}
        direct = [s for s in defs_by_file_name[fid, sym_name] if s["qualified"] == sym_name]
        if direct:
            return set(), {s["id"]: s for s in direct}
        if group == "js":
            aliased = exports.get((files[fid][0], sym_name))
            if aliased and aliased != sym_name:
                m, s = resolve_attr(fid, aliased, group, depth + 1, visited)
                if m or s:
                    return m, s
        mods = set()
        syms = {}
        for imp, paths in imports[fid]:
            if imp["alias"] and imp["alias"] == sym_name:
                m, s = follow_import(fid, imp, paths, group, depth, visited)
                mods |= m
                syms.update(s)
        return mods, syms

    def initial_bindings(fid, parts, group):
        path = files[fid][0]
        start_mods = defaultdict(set)
        start_syms = defaultdict(dict)
        fallback = []
        bound = False
        for imp, paths in imports[fid]:
            if not imp["alias"]:
                continue
            if group == "py" and not imp["name"] and "." in imp["module"]:
                mod_parts = imp["module"].split(".")
                if imp["alias"] == mod_parts[0]:
                    if parts[:len(mod_parts)] == mod_parts:
                        bound = True
                        start_mods[len(mod_parts)] |= existing_modules(paths, group)
                    elif parts[0] == imp["alias"]:
                        bound = True
                        fallback.append(mod_parts[0])
                    continue
            if imp["alias"] == parts[0]:
                bound = True
                m, s = follow_import(fid, imp, paths, group, 0, set())
                start_mods[1] |= m
                start_syms[1].update(s)
        if not start_mods and not start_syms and fallback:
            for root_mod in fallback:
                start_mods[1] |= existing_modules(module_paths(path, root_mod, group), group)
        return bound, start_mods, start_syms

    def step_attrs(mods, syms, attr, group, sep):
        next_mods = set()
        next_syms = {}
        for mfid in mods:
            m, s = resolve_attr(mfid, attr, group)
            next_mods |= m
            next_syms.update(s)
        for sym in syms.values():
            target_q = sym["qualified"] + sep + attr
            for ns in defs_by_file_name[sym["file_id"], attr]:
                if ns["qualified"] == target_q:
                    next_syms[ns["id"]] = ns
        return next_mods, next_syms

    def choose(ref):
        fid, name, q = ref["file_id"], ref["name"], ref["qualifier"]
        path, group = files[fid]
        sep = "::" if group == "native" else "."
        owner = symbols.get(ref["owner"])
        scope = owner["qualified"].rpartition(sep)[0] if owner else ""
        candidates = names[group, name]
        defs = [s for s in candidates if not s["declaration"]]
        if q in ("self", "cls", "this"):
            q = scope or "?"
        if not q:
            local = [s for s in defs if s["file_id"] == fid]
            if owner:
                for prefix in (owner["qualified"], scope):
                    scoped = [s for s in local if s["qualified"] == prefix + sep + name]
                    if scoped:
                        return scoped, "same_scope"
            direct = [s for s in local if s["qualified"] == name]
            if direct:
                return direct, "same_file"
        if group != "native":
            if not q:
                matches = {}
                bound = False
                for imp, paths in imports[fid]:
                    if imp["alias"] and imp["alias"] == name:
                        bound = True
                        _, s = follow_import(fid, imp, paths, group, 0, set())
                        matches.update(s)
                if bound:
                    return list(matches.values()), "explicit_import"
            else:
                parts = q.split(".")
                bound, start_mods, start_syms = initial_bindings(fid, parts, group)
                if bound:
                    matches = {}
                    for consumed in set(start_mods) | set(start_syms):
                        cur_mods, cur_syms = start_mods[consumed], start_syms[consumed]
                        for attr in parts[consumed:]:
                            cur_mods, cur_syms = step_attrs(cur_mods, cur_syms, attr, group, sep)
                            if not cur_mods and not cur_syms:
                                break
                        if cur_mods or cur_syms:
                            _, final_syms = step_attrs(cur_mods, cur_syms, name, group, sep)
                            matches.update(final_syms)
                    return list(matches.values()), "explicit_import"
        if q:
            return [s for s in defs if s["qualified"] == q + sep + name], "explicit_qualified"
        if group == "native":
            included = set().union(*(paths for _, paths in imports[fid]))
            hits = [s for s in candidates if files[s["file_id"]][0] in included]
            if hits:
                bases = {pp.splitext(files[s["file_id"]][0])[0] for s in hits}
                nearby = [s for s in defs if pp.splitext(files[s["file_id"]][0])[0] in bases]
                if nearby:
                    return nearby, "local_include"
        if is_builtin(name, group):
            return [], "missing"
        return [
            s for s in defs
            if s["qualified"] == name and not is_test_path(files[s["file_id"]][0])
        ], "heuristic"

    counts = dict(resolved=0, ambiguous=0, missing=0)
    for ref in db.execute("SELECT * FROM refs"):
        hits, confidence = choose(ref)
        if len(hits) == 1:
            db.execute("INSERT INTO edges VALUES(?,?,?)", (ref["id"], hits[0]["id"], confidence))
            counts["resolved"] += 1
        else:
            counts["ambiguous" if hits else "missing"] += 1
    update(db, **counts)

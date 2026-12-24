import json

HIGH_CONFIDENCE = frozenset({
    "same_file", "same_scope", "explicit_import", "explicit_qualified", "local_include",
})


def _format_row(row):
    fields = dict(row)
    path = fields.pop("path", "")
    if "line" in fields:
        path += f":{fields.pop('line')}"
    name = fields.pop("qualified", "")
    fields.pop("id", None)
    fields.pop("end_line", None)
    fields.pop("depth", None)
    declaration = fields.pop("declaration", False)
    is_ref = "site" in fields or "confidence" in fields
    site = fields.pop("site", None)
    kind = fields.pop("kind", None)
    confidence = fields.pop("confidence", None)

    parts = [p for p in (path, name) if p]
    if is_ref:
        if site is not None:
            parts.append(f"@{site}")
        if kind and kind != "call":
            parts.append(f"[{kind}]")
        if confidence and confidence not in HIGH_CONFIDENCE:
            parts.append(f"[{confidence}]")
    else:
        if kind:
            parts.append(f"({kind})")
        if declaration:
            parts.append("[declaration]")
    parts.extend(f"{k}={v}" for k, v in fields.items())
    return " ".join(parts)


def _tests_summary(data):
    results = data["results"]
    shown = len(results)
    truncated = data["truncated"]
    total = shown + truncated
    if not total:
        return "0 tests"
    total_files = data.get("file_count")
    if total_files is None:
        files = len({r["path"] for r in results if "path" in r})
        unit = "file" if files == 1 else "files"
        if truncated:
            return f"{shown} shown in {files} {unit} (+{truncated} more)"
        test_unit = "test" if total == 1 else "tests"
        return f"{total} {test_unit} in {files} {unit}"
    unit = "file" if total_files == 1 else "files"
    test_unit = "test" if total == 1 else "tests"
    if truncated:
        return f"{total} {test_unit} in {total_files} {unit} ({shown} shown, +{truncated} more)"
    return f"{total} {test_unit} in {total_files} {unit}"


def plain(data):
    if "results" in data:
        if "definition" in data:
            yield "definition {path}:{line} {qualified} ({kind})".format(**data["definition"])
        is_tests = "suggestions" in data
        if is_tests:
            yield _tests_summary(data)
        results = data["results"]
        if results and any("depth" in row for row in results):
            groups = {}
            for row in results:
                groups.setdefault(row.get("depth"), []).append(row)
            for depth in sorted(groups, key=lambda d: (d is None, d)):
                rows = groups[depth]
                yield f"depth {depth} ({len(rows)})" if depth is not None else f"other ({len(rows)})"
                for row in rows:
                    yield _format_row(row)
        else:
            for row in results:
                yield _format_row(row)
        if not results and not is_tests:
            yield "0 results"
        if data["truncated"] and not is_tests:
            yield f"+{data['truncated']} more"
        if is_tests:
            yield "filename suggestions"
            yield from plain(data["suggestions"])
    elif any(isinstance(v, dict) for v in data.values()):
        for key, values in data.items():
            yield key
            yield from plain(values)
    else:
        yield " ".join(f"{k}={v}" for k, v in data.items())


def render(data, as_json):
    return json.dumps(data, ensure_ascii=False, indent=2) if as_json else "\n".join(plain(data))

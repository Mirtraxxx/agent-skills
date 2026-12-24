"""One text search followed by bounded reads, with no graph access."""

import re
from time import perf_counter

from wiremap.scan import scan
from wiremap.traverse import is_test


def measure(root, exclude, command, target):
    start = perf_counter()
    name = target.split("::")[-1].split(".")[-1]
    pattern = re.compile(r"(?<!\w)" + re.escape(name) + r"(?!\w)")
    locations = []
    first = {}
    for path in sorted(f.path for f in scan(root, exclude)):
        if command == "tests" and not is_test(path):
            continue
        source = (root / path).read_bytes()
        if b"\0" in source:
            continue
        for number, line in enumerate(source.decode("utf-8", "replace").splitlines(), 1):
            if pattern.search(line):
                locations.append(f"{path}:{number}")
                first.setdefault(path, number)

    # Search returns one path:line per match line. Each read returns numbered text.
    size = len("\n".join(locations).encode())
    reads = [] if command == "find" else list(first)[:20]
    for path in reads:
        lines = (root / path).read_text("utf-8", errors="replace").splitlines()
        lo = max(1, first[path] - 10)
        hi = min(len(lines), first[path] + 10)
        content = "\n".join(f"{i}: {lines[i-1]}" for i in range(lo, hi + 1))
        size += len(content.encode())
    return dict(tool_calls=1 + len(reads), bytes=size, locations=locations,
                truncated_files=0 if command == "find" else len(first) - len(reads),
                elapsed_ms=(perf_counter() - start) * 1000)

import os
from pathlib import Path
import stat

from pathspec import GitIgnoreSpec

from .models import FileRecord

EXCLUDED = set("""
.git .wiremap node_modules .venv venv .build-venv __pycache__ .pytest_cache
.mypy_cache .ruff_cache dist target coverage .next .cache data shots dossie
vendor third_party external deps .local .scratch upstream
""".split())
LANG = {ext: lang for lang, extensions in {
    "python": ".py .pyi", "javascript": ".js .mjs .cjs .jsx",
    "typescript": ".ts .mts .cts", "tsx": ".tsx", "c": ".c .h",
    "cpp": ".cc .cpp .cxx .hh .hpp .hxx",
}.items() for ext in extensions.split()}
MAX_SIZE = 2 * 1024 * 1024


def linked(info):
    return stat.S_ISLNK(info.st_mode) or (
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def scan(root, exclude=()):
    extra = GitIgnoreSpec.from_lines(exclude)

    def visit(folder, prefix, inherited):
        rules = inherited.copy()
        for name in (".gitignore", ".wiremapignore"):
            path = folder / name
            try:
                info = path.lstat()
            except FileNotFoundError:
                continue
            if not linked(info) and stat.S_ISREG(info.st_mode):
                rules.append((len(prefix), GitIgnoreSpec.from_lines(
                    path.read_text("utf-8-sig", errors="replace").splitlines())))
        with os.scandir(folder) as entries:
            for entry in entries:
                if entry.is_symlink():
                    continue
                info = entry.stat(follow_symlinks=False)
                if linked(info):
                    continue
                directory = stat.S_ISDIR(info.st_mode)
                name = entry.name.casefold()
                if directory and (name in EXCLUDED or name.startswith(("build", "cmake-"))):
                    continue
                lang = LANG.get(Path(name).suffix)
                if not directory and (not lang or info.st_size > MAX_SIZE
                                      or not stat.S_ISREG(info.st_mode)):
                    continue
                rel = prefix + entry.name + ("/" if directory else "")
                if extra.match_file(rel):
                    continue
                ignored = False
                for offset, spec in rules:
                    decision = spec.check_file(rel[offset:]).include
                    if decision is not None:
                        ignored = decision
                if ignored:
                    continue
                if directory:
                    yield from visit(Path(entry.path), rel, rules)
                else:
                    yield FileRecord(rel, lang, info.st_mtime_ns, info.st_size)

    yield from visit(root, "", [])

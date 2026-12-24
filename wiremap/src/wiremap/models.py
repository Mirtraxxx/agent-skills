from dataclasses import dataclass, field


@dataclass
class FileRecord:
    path: str
    language: str
    mtime_ns: int
    size: int


@dataclass
class SymbolDef:
    name: str
    qualified: str
    kind: str
    line: int
    end_line: int
    declaration: bool = False


@dataclass
class RefItem:
    name: str
    qualifier: str
    owner: int | None  # index in ParseResult.symbols
    line: int
    kind: str = "call"


@dataclass
class ImportItem:
    module: str
    name: str = ""
    alias: str = ""
    line: int = 1


@dataclass
class ParseResult:
    symbols: list[SymbolDef] = field(default_factory=list)
    refs: list[RefItem] = field(default_factory=list)
    imports: list[ImportItem] = field(default_factory=list)
    failed: bool = False


@dataclass
class IndexStats:
    scanned: int = 0
    skipped: int = 0
    reparsed: int = 0
    rehashed: int = 0
    deleted: int = 0
    failed: int = 0
    elapsed_ms: int = 0

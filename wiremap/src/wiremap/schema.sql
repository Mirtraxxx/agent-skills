CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE files(
 id INTEGER PRIMARY KEY, path TEXT UNIQUE NOT NULL, language TEXT,
 mtime_ns INTEGER, size INTEGER, digest BLOB, failed INTEGER
);
CREATE TABLE symbols(
 id INTEGER PRIMARY KEY, file_id INTEGER REFERENCES files ON DELETE CASCADE,
 name TEXT, qualified TEXT, kind TEXT, line INTEGER, end_line INTEGER, declaration INTEGER
);
CREATE TABLE refs(
 id INTEGER PRIMARY KEY, file_id INTEGER REFERENCES files ON DELETE CASCADE,
 name TEXT, qualifier TEXT, owner INTEGER REFERENCES symbols ON DELETE CASCADE,
 line INTEGER, kind TEXT
);
CREATE TABLE imports(
 file_id INTEGER REFERENCES files ON DELETE CASCADE, module TEXT, name TEXT,
 alias TEXT, line INTEGER
);
CREATE TABLE edges(
 ref INTEGER PRIMARY KEY REFERENCES refs ON DELETE CASCADE,
 target INTEGER REFERENCES symbols ON DELETE CASCADE, confidence TEXT
);
CREATE INDEX symbols_file ON symbols(file_id);
CREATE INDEX names ON symbols(name);
CREATE INDEX qualified ON symbols(qualified);
CREATE INDEX refs_name ON refs(name);
CREATE INDEX refs_owner ON refs(owner);
CREATE INDEX refs_file ON refs(file_id);
CREATE INDEX imports_file ON imports(file_id);
CREATE INDEX reverse_edges ON edges(target);

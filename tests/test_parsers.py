from wiremap.parsers import parse


def test_python():
    r = parse(b"""from utils import clean as scrub
LIMIT = 3
class A(Base):
    async def run(self):
        return scrub(self.read())
""", "python")
    assert [s.qualified for s in r.symbols] == ["LIMIT", "A", "A.run"]
    assert r.symbols[-1].end_line == 5
    assert r.imports[0].alias == "scrub"
    assert [(x.name, x.owner, x.qualifier) for x in r.refs] == [
        ("Base", 1, ""), ("scrub", 2, ""), ("read", 2, "self")]


def test_python_exception_and_type_positions():
    r = parse(b"""try:
    raise mod.Error
except (mod.Error, ValueError):
    raise Error()
except:
    raise
pytest.raises(Error, match=Pattern)
self.assertRaises(mod.Error, callback)
isinstance(value, (Error, mod.Other))
issubclass(cls, mod.Error)
""", "python")
    assert [(x.kind, x.qualifier, x.name) for x in r.refs if x.kind != "call"] == [
        ("raise", "mod", "Error"), ("except", "mod", "Error"), ("except", "", "ValueError"),
        ("type_ref", "", "Error"), ("type_ref", "mod", "Error"), ("type_ref", "", "Error"),
        ("type_ref", "mod", "Other"), ("type_ref", "mod", "Error")]
    assert [(x.kind, x.line) for x in r.refs if x.line == 4] == [("call", 4)]


def test_javascript():
    r = parse(b"""import {work as go} from './jobs';
interface I {}
type T = I;
export class A extends B { run(){go()} }
const f = function() { return new A() };
const g = () => f();
""", "typescript")
    assert not r.failed
    assert [s.qualified for s in r.symbols] == ["I", "T", "A", "A.run", "f", "g"]
    assert r.imports[0].alias == "go"
    assert [x.name for x in r.refs] == ["B", "go", "A", "f"]
    assert not parse(b"const View = () => <div>{go()}</div>", "tsx").failed


def test_cfamily():
    r = parse(b"class A : public B { void run(); }; void A::run(){tick();}", "c", "a.h")
    assert not r.failed
    assert [(s.qualified, s.declaration) for s in r.symbols] == [
        ("A", False), ("A::run", True), ("A::run", False)]
    assert [x.name for x in r.refs] == ["B", "tick"]
    c = parse(b"typedef int ID; struct S {}; enum E { X }; int f(void);", "c")
    assert [s.kind for s in c.symbols] == ["typedef", "struct", "enum", "function"]
    assert c.symbols[-1].declaration

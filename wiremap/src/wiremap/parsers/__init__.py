from . import cfamily, javascript, python
from ..models import ParseResult


def parse(source, lang, path=""):
    try:
        if lang == "python":
            return python.parse(source)
        if lang in ("c", "cpp"):
            return cfamily.parse(source, lang, path.lower().endswith(".h"))
        return javascript.parse(source, lang)
    except (SyntaxError, ValueError, UnicodeError, RecursionError, OverflowError):
        return ParseResult(failed=True)

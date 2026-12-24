from pathlib import Path
import pytest

from wiremap.db import connect
from wiremap.indexer import index

FIXTURES = Path(__file__).parent / "fixtures"
MIXED = FIXTURES / "mixed"


def pytest_configure(config):
    (config.rootpath / ".wiremap").mkdir(exist_ok=True)


@pytest.fixture
def graph(tmp_path):
    path = tmp_path / "graph.db"
    index(MIXED, path)
    conn = connect(path, MIXED, readonly=True)
    yield conn
    conn.close()

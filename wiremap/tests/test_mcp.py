import asyncio
from contextlib import closing
import shutil

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from conftest import MIXED
from wiremap import db, parser_version
from wiremap.cli import main
from wiremap.paths import database


def test_stdio(tmp_path, capsys):
    root = shutil.copytree(MIXED, tmp_path / "mixed")
    database = str(tmp_path / "graph.db")
    options = ["--root", str(root), "--db", database]

    def reindex():
        main(["index", str(root), "--db", database])
        capsys.readouterr()

    cases = {
        "status": ({"check": True}, ["--check"]),
        "find": ({"symbol": "normalize"}, ["normalize"]),
        "callers": ({"symbol": "normalize"}, ["normalize"]),
        "impact": ({"target": "normalize"}, ["normalize"]),
        "tests": ({"target": "utils.py"}, ["utils.py"]),
        "map": ({}, []),
    }

    async def exercise():
        params = StdioServerParameters(command="wiremap", args=["mcp", *options])
        async with stdio_client(params) as streams, ClientSession(*streams) as session:
            await session.initialize()
            listed = await session.list_tools()
            assert {t.name for t in listed.tools} == {"wiremap_" + key for key in cases}

            async def compare(command, arguments, cli):
                main([command, *cli, *options])
                expected = capsys.readouterr().out.rstrip("\n")
                result = await session.call_tool("wiremap_" + command, arguments)
                assert not result.isError, result.content
                assert [item.text for item in result.content] == [expected]

            for command, (arguments, cli) in cases.items():
                await compare(command, arguments, cli)
            for symbol, message in [
                ("duplicate", "Ambiguous"),
                ("absent_symbol", "No indexed"),
                ("../utils.py::normalize", "repository-relative"),
                (r"..\utils.py::normalize", "repository-relative"),
            ]:
                result = await session.call_tool("wiremap_callers", {"symbol": symbol})
                assert result.isError and message in result.content[0].text

            await compare("impact", {"target": "normalize", "depth": 0, "limit": 0},
                          ["normalize", "--depth", "1", "--limit", "1"])
            (root / "added.py").write_text("def freshly_indexed(): pass\n")
            result = await session.call_tool("wiremap_map", {"root": str(tmp_path)})
            assert result.isError and "pinned" in result.content[0].text
            result = await session.call_tool("wiremap_find", {"symbol": "freshly_indexed"})
            assert result.isError
            reindex()
            await compare("find", {"symbol": "freshly_indexed"}, ["freshly_indexed"])

    reindex()
    asyncio.run(asyncio.wait_for(exercise(), timeout=45))


@pytest.mark.parametrize("flags", [[], ["--auto"]])
def test_auto_rejects_shared_db(flags, capsys):
    with pytest.raises(SystemExit):
        main(["mcp", *flags, "--db", "shared.db"])
    assert "--root" in capsys.readouterr().err


def test_auto_stdio(tmp_path, monkeypatch):
    env = {key: str(tmp_path) for key in ("LOCALAPPDATA", "XDG_DATA_HOME", "HOME")}
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    monkeypatch.delenv("WIREMAP_DB", raising=False)
    root = tmp_path / "project"
    root.mkdir()
    source = root / "main.py"
    source.write_text("def compute(): pass\ndef invoke(): compute()\n")
    other = tmp_path / "worktree"
    other.mkdir()
    (other / ".git").write_text("gitdir: ../project/.git/worktrees/other\n")
    (other / "other.py").write_text("def separate(): pass\n")
    assert not database(root).exists()

    async def exercise():
        params = StdioServerParameters(command="wiremap", args=["mcp", "--auto"],
                                       env=env, cwd=other)
        async with stdio_client(params) as streams, ClientSession(*streams) as session:
            await session.initialize()
            for tool in (await session.list_tools()).tools:
                assert "root" in tool.inputSchema["properties"]

            async def query(name, **args):
                result = await session.call_tool("wiremap_" + name, args)
                assert not result.isError, result.content
                return result.content[0].text

            assert "compute" in await query("find", root=str(root), symbol="compute")
            assert database(root).is_file()
            assert "invoke" in await query("callers", root=str(root), symbol="compute")
            with closing(db.connect(database(root), root)) as conn, conn:
                db.update(conn, parser="1")
                conn.execute("DELETE FROM edges")
            await query("status", root=str(root), check=True)
            with closing(db.connect(database(root), root, readonly=True)) as conn:
                assert db.metadata(conn)["parser"] == parser_version
            assert "invoke" in await query("callers", root=str(root), symbol="compute")
            assert "separate" in await query("find", symbol="separate")
            assert database(other).is_file()
            for bad in (tmp_path / "missing", source, tmp_path.anchor):
                result = await session.call_tool("wiremap_map", {"root": str(bad)})
                assert result.isError and "project folder" in result.content[0].text
            source.write_text("def updated_symbol(): pass\n")
            await query("status", root=str(root), check=True)
            assert "updated_symbol" in await query("find", root=str(root), symbol="updated_symbol")

    asyncio.run(asyncio.wait_for(exercise(), timeout=45))

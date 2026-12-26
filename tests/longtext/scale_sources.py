"""Synthetic read-only fixtures and real server probes for the local scale study."""

import json
import os
import re
import sqlite3
import subprocess
import sys
from contextlib import AsyncExitStack, closing
from datetime import datetime, timezone

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from tests import driver, real

from .choice_run import source
from .demand import READER, wire
from .large_catalog import sequence
from .measure import check


def cases(root):
    page = dict(file_path=str(root / "docs" / "sample.pdf"))
    text = str(root / "docs" / "status.txt")
    folder = dict(path=str(root / "docs"))
    repo = dict(repo_path=str(root / "local"))
    return {
        "reader_read_pdf_as_text": dict(**page, pages="1"),
        "files_read_text_file": dict(path=text),
        "git_git_status": repo,
        "sql_read_query": dict(query="SELECT code FROM sensor ORDER BY code"),
        "graph_search_nodes": dict(query="sensor"),
        "clock_convert_time": dict(source_timezone="UTC", time="12:00", target_timezone="Asia/Shanghai"),
        "reader_search_pdf_text": dict(**page, query="Sensor"),
        "files_list_directory": folder,
        "git_git_diff_unstaged": repo,
        "graph_open_nodes": dict(names=["sensor"]),
        "reader_get_pdf_info": page,
        "files_get_file_info": dict(path=text),
        "sql_describe_table": dict(table_name="sensor"),
        "git_git_log": dict(**repo, max_count=1),
        "clock_get_current_time": dict(timezone="UTC"),
        "files_search_files": dict(**folder, pattern="*.txt"),
        "reader_get_pdf_text_stats": page,
        "git_git_branch": dict(**repo, branch_type="local"),
        "files_read_multiple_files": dict(paths=[text, str(root / "docs" / "guide.txt")]),
        "graph_read_graph": {},
        "reader_get_pdf_page_info": dict(**page, page=2),
        "git_git_show": dict(**repo, revision="HEAD"),
        "files_directory_tree": folder,
        "reader_compare_pdf_pages": dict(**page, page1=1, page2=2),
        "sql_list_tables": {},
        "git_git_diff_staged": repo,
        "files_list_directory_with_sizes": folder,
        "reader_get_pdf_annotations": page,
        "git_git_diff": dict(**repo, target="HEAD"),
        "files_list_allowed_directories": {},
    }


def prepare(root):
    root.mkdir()
    (root / "docs").mkdir()
    (root / "docs" / "guide.txt").write_text("Read sensor code.")
    work = root / "local"
    work.mkdir()

    def git(*args):
        subprocess.run(
            [
                "git",
                "-c",
                "user.name=Test",
                "-c",
                "user.email=test@example.invalid",
                "-c",
                "core.hooksPath=/dev/null",
                *args,
            ],
            cwd=work,
            check=True,
            env=dict(
                PATH=os.environ["PATH"],
                HOME=str(root),
                GIT_CONFIG_NOSYSTEM="1",
                GIT_AUTHOR_DATE="2025-01-01T00:00:00Z",
                GIT_COMMITTER_DATE="2025-01-01T00:00:00Z",
            ),
        )

    git("init", "-q", "-b", "main")
    note = work / "note.txt"
    note.write_text("initial\n")
    git("add", "note.txt")
    git("commit", "--quiet", "-m", "initial snapshot")
    note.write_text("pending\n")
    git("add", "note.txt")
    with closing(sqlite3.connect(root / "data.db")) as db:
        db.execute("create table sensor (code integer)")
    update(root, 207)


def update(root, code):
    import fitz

    check(code in (207, 603), "Unsupported revision")
    message = f"Sensor {code}"
    with fitz.open() as doc:
        for text in (message, "Reference only"):
            doc.new_page().insert_text((40, 48), text)
        pdf = doc.tobytes(no_new_id=True)
    graph = dict(type="entity", name="sensor", entityType="instrument", observations=[message])
    for path, data in [
        (root / "docs" / "status.txt", message + "\n"),
        (root / "docs" / "sample.pdf", pdf),
        (root / "graph.jsonl", json.dumps(graph) + "\n"),
        (root / "local" / "note.txt", message + "\n"),
    ]:
        stat = path.stat() if path.exists() else None
        path.write_bytes(data if isinstance(data, bytes) else data.encode())
        if stat:
            os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
            check(path.stat().st_mtime_ns == stat.st_mtime_ns, "mtime changed")
    with closing(sqlite3.connect(root / "data.db")) as db:
        db.execute("delete from sensor")
        db.execute("insert into sensor values (?)", (code,))
        db.commit()


def commands(root):
    return {
        "reader": source("pdf-depot")[0],
        "files": ["mcp-server-filesystem", str(root / "docs")],
        "git": ["mcp-server-git", "-r", str(root / "local")],
        "graph": ["env", "MEMORY_FILE_PATH=" + str(root / "graph.jsonl"), "mcp-server-memory"],
        "clock": ["mcp-server-time", "--local-timezone", "UTC"],
        "sql": ["mcp-server-sqlite", "--db-path", str(root / "data.db")],
    }


def probe(root, target, code):
    cmd = {
        s: [sys.executable, "-I", real.__file__, "{receipt}", s, *args]
        for s, args in commands(root).items()
    }
    roster = cases(root)
    calls = [(s, t, args) for name, args in roster.items() for s, _, t in [name.partition("_")]]
    calls.sort(key=lambda c: c[0] + "_" + c[1] != target)
    frames = []

    def follow(body):
        names = {t["name"] for t in body["tools"]}
        check(set(roster) <= names, f"Incomplete host catalog: {set(roster) - names}")
        check(READER in names, "Lost reader")
        frames.append(body)
        if len(frames) > 1:
            return "OK"

    pdf = "reader.read_pdf_as_text"
    options = dict(
        tools=[pdf],
        onDemand=[pdf],
        allowMissingSchema=[pdf],
        stableReader=True,
        previewReads={pdf: [dict(path="/pages/0")]},
    )
    receipts, answer = driver.run(
        cmd,
        calls,
        None,
        options,
        follow=follow,
        prompt="Check the local sample. Confirm with OK.",
        max_bytes=524288,
    )
    ((server, reply, _),) = receipts
    check(server == calls[0][0] and not reply.get("isError") and answer and len(frames) == 2, target)
    check(frames[0]["tools"] == frames[1]["tools"], "Catalog changed")
    check(frames[1]["input"][:-2] == frames[0]["input"], "Unexpected history")
    check(frames[1]["input"][-2]["name"] == target, "Wrong execution")
    return dict(name=target, revision=code, frames=frames, raw=reply)


def capture(root, dest):
    dest.mkdir()
    driver.check_version()
    for code in (207, 603):
        update(root, code)
        for name in cases(root):
            path = dest / f"{code}-{name}.json"
            record = probe(root, name, code)
            path.write_text(wire(record))
            print(code, name, len(record["frames"][0]["tools"]), flush=True)


SENSITIVE = {
    "reader_read_pdf_as_text",
    "reader_search_pdf_text",
    "files_read_multiple_files",
    "files_read_text_file",
    "git_git_diff",
    "git_git_diff_unstaged",
    "sql_read_query",
    "graph_search_nodes",
    "graph_read_graph",
    "graph_open_nodes",
}


def check_revision(name, value, code):
    if name == "sql_read_query":
        check(value == f"[{{'code': {code}}}]", name)
    elif name in SENSITIVE:
        check(set(re.findall(r"\bSensor (\d+)\b", value)) == {str(code)}, name)


def reference(root, dest):
    rows = {}
    for code in (207, 603):
        for name in cases(root):
            record = json.loads((dest / f"{code}-{name}.json").read_text())
            a, b = record["frames"]
            reply = record["raw"]
            value = b["input"][-1]["output"]
            check(name == record["name"] == b["input"][-2]["name"] and record["revision"] == code, name)
            check(
                not reply.get("isError")
                and len(reply["content"]) == 1
                and value == reply["content"][0]["text"]
                and value.strip(),
                name,
            )
            check(json.loads(b["input"][-2]["arguments"]) == cases(root)[name], name)
            check_revision(name, value, code)
            rows[code, name] = (a, b)
    return rows


def validate(name, value, expected):
    if name == "clock_get_current_time":
        result = json.loads(value)
        delta = (datetime.now(timezone.utc) - datetime.fromisoformat(result["datetime"])).total_seconds()
        check(result["timezone"] == "UTC" and abs(delta) < 10, "Stale clock")
    elif name == "files_get_file_info":
        check("size: 11" in value and "isFile: true" in value, name)
    elif name == "clock_convert_time":
        result = json.loads(value)
        check("T20:00:00+08:00" in result["target"]["datetime"], name)
    else:
        check(value == expected, f"Unexpected response for {name}: {value[:120]!r}")


async def live(root, dest, output, *, schedule=sequence, trials=(1, 2, 3)):
    roster = cases(root)
    rows = reference(root, dest)
    sessions = {}
    async with AsyncExitStack() as stack:
        for server, cmd in commands(root).items():
            params = StdioServerParameters(command=cmd[0], args=cmd[1:])
            conn = await stack.enter_async_context(stdio_client(params))
            session = await stack.enter_async_context(ClientSession(*conn))
            await session.initialize()
            available = {server + "_" + t.name for t in (await session.list_tools()).tools}
            sessions.update({name: session for name in available.intersection(roster)})
        check(sessions.keys() == roster.keys(), "Incomplete MCP services")
        with output.open("w") as log:
            for n in (10, 20, 30):
                for trial in trials:
                    for i, (phase, name) in enumerate(schedule(list(roster)[:n], trial)):
                        code = (207, 603)[(i // 30 + trial - 1) % 2]
                        if i % 30 == 0:
                            update(root, code)
                        result = await sessions[name].call_tool(name.partition("_")[2], roster[name])
                        check(not result.isError and len(result.content) == 1, name)
                        value = result.content[0].text
                        validate(name, value, rows[code, name][1]["input"][-1]["output"])
                        log.write(wire([n, trial, i, phase, name, code, value]) + "\n")
                    print("passed", n, trial, flush=True)

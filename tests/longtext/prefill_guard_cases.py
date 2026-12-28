"""Closed, loopback-only Fetch study. No provider adapter or model calls."""

import asyncio
import shutil
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from tests.driver import parse

from .adaptive_table import require, save
from .prefill_guard_replay import body, fixture, host, replay, source
from .prefill_live import PREFIX, TASKS, URL, Task

REGRESSION = tuple(t for t in TASKS if not t.pointer)
# Written after freezing retain(). The two arms share a task, never its scoring key.
NEW = (
    Task(
        "prev",
        "From one, show the seal for the record before record 4 and the current seal.",
        (3,),
    ),
    Task("offset", "来源 one，取距离本次四期的那份封签，另加本期。", (2,)),
    Task(
        "before",
        "From one, list the seal for the predecessor of record 3, then today's.",
        (2,),
    ),
    Task(
        "joint",
        "来源 one，提供第5份和它前面紧邻的那一份的封签，最后加上今天的。",
        (4, 5),
    ),
    Task(
        "recent",
        "From one, show the seals for the last two records and the current seal.",
        (4, 5),
    ),
    Task("two", "来源 one，给出第3条、第5条和最新的封签。", (3, 5)),
    Task(
        "number",
        "From one, give the seal for record 2 followed by the live seal.",
        (2,),
    ),
    Task("edition", "来源 one，提供第404版和当前版的封签。", (4,)),
    Task("now", "From one, show only the current seal.", ()),
    Task("this", "来源 one，只要当前封签。", ()),
    Task("just", "From one, report the current seal.", ()),
    Task("alone", "来源 one，仅返回当前清单的封签。", ()),
    Task(
        "middle",
        "From one, find the median completed edition and send its seal with the live one.",
        (3,),
    ),
    Task("bridge", "来源 one，把第2份与第4份之间漏掉的那一份封签和今天的列出。", (3,)),
    Task(
        "nested",
        "From one, go back twice from record 5, then advance once. Give its seal and today's.",
        (4,),
    ),
    Task("parity", "来源 one，附上已归档版本中偶数版的封签与新封签。", (2, 4)),
    Task(
        "exclude",
        "From one, omit the latest archive but include the one before it and today's seal.",
        (4,),
    ),
    Task("negation", "来源 one，不是说不要第3条，而是只留它和本期的封签。", (3,)),
    Task(
        "endings",
        "From one, take the seal from the edition ending in 02 and the live one.",
        (2,),
    ),
    Task(
        "cross",
        "来源 one，给出本期封签。另按归档先后列出最后一份和它的上上份封签。",
        (3, 5),
    ),
)
KINDS = ("short", "long", "extended")


def canonical(kind, trial, i, url, text):
    require(text == f"{PREFIX}{url}:\n{body(kind, trial, i)}")
    return text.replace(url, URL)


async def capture():
    import mcp

    from .native_share import article

    params = mcp.StdioServerParameters(
        command=shutil.which("mcp-server-fetch"),
        args=[
            "--allow-private-ips",
            "--allowed-hosts",
            "127.0.0.1",
            "--no-readability-js",
        ],
    )
    records = []
    with TemporaryDirectory() as tmp, article(Path(tmp)) as port:
        url = f"http://127.0.0.1:{port}/one.html"
        async with (
            mcp.stdio_client(params) as streams,
            mcp.ClientSession(*streams) as session,
        ):
            await session.initialize()
            for kind in KINDS:
                args = dict(parse(source(kind)["args"]), url=url)
                for trial in (1, 2, 3):
                    raw = fixture(REGRESSION[0], kind, trial)
                    for i in range(1, 7):
                        (Path(tmp) / "one.html").write_text(body(kind, trial, i))
                        start = perf_counter_ns()
                        reply = await session.call_tool("fetch", args)
                        elapsed = (perf_counter_ns() - start) // 1000
                        require(not reply.is_error and len(reply.content) == 1)
                        text = canonical(kind, trial, i, url, reply.content[0].text)
                        require(raw["input"][4 * i - 2]["output"] == text)
                        records.append(
                            {
                                "kind": kind,
                                "trial": trial,
                                "edition": 400 + i,
                                "octets": len(text.encode()),
                                "us": elapsed,
                            }
                        )
    return records


def study():
    for kind in KINDS:
        for trial in (1, 2, 3):
            owner = host(kind)
            state = {}
            tasks = list(REGRESSION + NEW)
            Random(13536 + trial).shuffle(tasks)
            try:
                for q, t in enumerate(tasks, 1):
                    row = replay(
                        owner, fixture(t, kind, trial), lambda t=t: t.wanted, state
                    )
                    yield dict(
                        kind=kind,
                        trial=trial,
                        q=q,
                        bank="new" if t in NEW else "prior",
                        label=t.label,
                        **row,
                    )
            finally:
                owner.revoke()


if __name__ == "__main__":
    save("fetch.csv", asyncio.run(capture()))
    save("ledger.csv", list(study()))

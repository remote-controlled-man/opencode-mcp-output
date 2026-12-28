"""Loopback OpenCode transport probe. No external endpoint or model credentials."""

import asyncio
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from tests import driver, fixture

from .adaptive_table import require, save
from .brief_meter import charge, output, tokens
from .demand import wire
from .inline_capture import LABEL


class Transcript:
    """One scripted lane. Only the last response on this connection is available."""

    def __init__(self):
        self.last = None
        self.history = []

    def accept(self, packet, ident, item):
        parent = packet.get("previous_response_id")
        if parent is not None:
            require(parent == self.last and not packet.get("conversation"))
        items = (self.history if parent is not None else []) + packet["input"]
        self.history = items + [item]
        self.last = ident
        return items


def size_tools(packet):
    return len(wire(packet["tools"]).encode()) if packet.get("tools") else 0


async def trial(transport, hook, number):
    from aiohttp import web

    rows = []
    _, doc, _ = fixture.sample("volume")
    outputs = []
    ref = None
    step = aux = 0

    def reply(data, channel, session):
        nonlocal step, ref, aux
        packet = driver.parse(data)
        primary = bool(packet.get("tools") or packet.get("previous_response_id"))
        name = args = None
        if primary:
            step += 1
            index = step + int(hook)
            if index == 1:
                name, args = "volume_extract", location
            else:
                result = packet["input"][-1]
                require(result["type"] == "function_call_output")
                outputs.append((result["call_id"], result["output"]))
                value = driver.parse(result["output"])
                if index == 2:
                    ref = value["ref"]
                else:
                    require(value == doc["pages"][index - 3])
                if index < 8:
                    name = "mcp_output_read"
                    args = {"ref": ref, "path": f"/pages/{index - 2}"}
            require(index <= 8)
        else:
            aux += 1
        sequence = step if primary else 100 + aux
        response = driver.response_events(
            packet["model"],
            sequence,
            name,
            wire(args) if name else None,
            f"call_{sequence}",
        )
        events = [
            line[6:] for line in response.splitlines() if line.startswith(b"data: ")
        ]
        completed = json.loads(events[-1])["response"]
        items = session.accept(packet, completed["id"], completed["output"][0])
        if primary:
            require(packet.get("store") is False and not packet.get("conversation"))
            require(
                [
                    (p["call_id"], p["output"])
                    for p in items
                    if p.get("type") == "function_call_output"
                ]
                == outputs
            )
            require(
                [p["call_id"] for p in items if p.get("type") == "function_call"]
                == [p[0] for p in outputs]
            )
        full = dict(packet, input=items)
        full.pop("previous_response_id", None)
        rows.append(
            {
                "trial": number,
                "requested": transport,
                "refresh": int(hook),
                "channel": channel,
                "step": step if primary else 0,
                "parent": int(bool(packet.get("previous_response_id"))),
                "items": len(packet["input"]),
                "tools": len(packet.get("tools", [])),
                "tool_bytes": size_tools(packet),
                "input_tokens": charge(
                    dict(full, tools=packet.get("tools", [])), LABEL
                ),
                "output_tokens": output(completed["output"][0], LABEL)
                if name
                else tokens(LABEL, "OK"),
                "upload": len(data),
                "replay": len(wire(full).encode()),
                "download": len(response)
                if channel == "http"
                else sum(map(len, events)),
            }
        )
        return events, response

    async def serve(request):
        if request.method == "POST":
            _, response = reply(await request.read(), "http", Transcript())
            return web.Response(body=response, content_type="text/event-stream")
        socket = web.WebSocketResponse()
        await socket.prepare(request)
        session = Transcript()
        async for msg in socket:
            data = msg.data.encode() if isinstance(msg.data, str) else msg.data
            if (
                transport == "evict"
                and step == 3
                and not any(r["channel"] == "miss" for r in rows)
            ):
                packet = driver.parse(data)
                require(packet["previous_response_id"] == session.last)
                error = wire(
                    {
                        "type": "error",
                        "status": 400,
                        "error": {
                            "type": "invalid_request_error",
                            "code": "previous_response_not_found",
                            "message": "Previous response not found.",
                        },
                    }
                )
                rows.append(
                    {
                        "trial": number,
                        "requested": transport,
                        "refresh": 0,
                        "channel": "miss",
                        "step": 0,
                        "parent": 1,
                        "items": len(packet["input"]),
                        "tools": len(packet["tools"]),
                        "tool_bytes": size_tools(packet),
                        "upload": len(data),
                        "replay": 0,
                        "input_tokens": 0,
                        "output_tokens": 0,
                        "download": len(error),
                    }
                )
                await socket.send_str(error)
                session = Transcript()
                continue
            events, _ = reply(data, "ws", session)
            for event in events:
                await socket.send_str(event.decode())
            if transport == "cut" and step == 3:
                await socket.close()
        return socket

    app = web.Application()
    app.router.add_route("*", "/v1/responses", serve)
    runner = web.AppRunner(app)
    await runner.setup()
    try:
        await web.TCPSite(runner, "127.0.0.1", 0).start()
        port = runner.addresses[0][1]
        with TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            source = home / "volume.json"
            source.write_text(wire(doc))
            receipt = home / "receipt"
            location = {"file": str(source)}
            options = {k: ["volume.extract"] for k in ("tools", "onDemand")}
            if hook:
                options.update(
                    reuseDocuments=["volume.extract"],
                    currentFile={
                        "tool": "volume.extract",
                        "argument": "file",
                        "args": location,
                        "revision": "1",
                        "refresh": "openai-http",
                    },
                )
            settings = {"baseURL": f"http://127.0.0.1:{port}/v1", "encoding": "none"}
            if transport != "default":
                settings["transport"] = (
                    "websocket" if transport in ("cut", "evict") else transport
                )
            cfg = {
                "providers": {"openai": {"settings": settings}},
                "mcp": {
                    "servers": {
                        "volume": {
                            "type": "local",
                            "codemode": False,
                            "command": [
                                sys.executable,
                                "-I",
                                fixture.__file__,
                                "volume",
                                str(receipt),
                                str(source),
                            ],
                        }
                    }
                },
                "permissions": [
                    {"action": k, "resource": "*", "effect": "allow"}
                    for k in ("volume_extract", "mcp_output_read")
                ],
                "plugins": [
                    {
                        "package": str(Path(__file__).resolve().parents[2]),
                        "options": options,
                    }
                ],
                "tool_output": {"max_bytes": 64000},
            }
            env = {
                "HOME": str(home),
                "PATH": os.environ["PATH"],
                "NO_PROXY": "127.0.0.1",
                "OPENAI_API_KEY": "sk-local-fixture-only",
                "OPENCODE_CONFIG_CONTENT": wire(cfg),
                "OPENCODE_DISABLE_AUTOUPDATE": "1",
                "OPENCODE_DISABLE_MODELS_FETCH": "1",
                "OPENCODE_DISABLE_CLAUDE_CODE": "1",
            }
            proc = await asyncio.to_thread(
                subprocess.run,
                [
                    "opencode",
                    "run",
                    "--standalone",
                    "--model",
                    f"openai/{driver.MODEL}",
                    "Current file: show page 8",
                ],
                env=env,
                cwd=home,
                capture_output=True,
                timeout=45,
            )
            if hook and transport != "http" and proc.returncode:
                require(
                    proc.returncode != 0
                    and b"Local refresh requires HTTP" in proc.stderr
                    and not step
                    and not receipt.exists()
                )
                rows.append(
                    {
                        "trial": number,
                        "requested": transport,
                        "refresh": 1,
                        "channel": "blocked",
                        "step": 0,
                        "parent": 0,
                        "items": 0,
                        "tools": 0,
                        "tool_bytes": 0,
                        "upload": 0,
                        "replay": 0,
                        "input_tokens": 0,
                        "output_tokens": 0,
                        "download": 0,
                    }
                )
                return rows
            require(proc.returncode == 0 and step == 8 - int(hook))
            require(receipt.read_text().splitlines() == ['"extract"'])
    finally:
        await runner.cleanup()
    return rows


async def main():
    driver.check_version()
    rows = []
    for i in (1, 2, 3):
        for mode, hook in (
            ("websocket", False),
            ("http", False),
            ("default", False),
            ("websocket", True),
            ("default", True),
            ("http", True),
            ("cut", False),
            ("evict", False),
        ):
            print(i, mode, hook, flush=True)
            rows += await trial(mode, hook, i)
    save("native.csv", rows)


if __name__ == "__main__":
    asyncio.run(main())

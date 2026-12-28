"""Drive OpenCode via a scripted Responses endpoint. Adapted from MCP Output Probe v0.2.0."""

from contextlib import ExitStack, nullcontext
import gzip
import http.server
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile
import threading


MODEL = "gpt-5.5"
PROMPT = "Use the requested local MCP tools, then say OK."
CALL_ID = "call_mcp_output_probe"
NO_SOURCE = object()  # Direct answer before any source, distinct from scheduling a fresh call.


def parse(text):
    def unique(pairs):
        value = dict(pairs)
        if len(value) != len(pairs):
            raise ValueError("duplicate JSON key")
        return value
    return json.loads(text, object_pairs_hook=unique)


def check_version():
    version = subprocess.check_output(["opencode", "--version"], text=True, timeout=30).strip()
    expected = os.environ.get("OPENCODE_EXPECT_VERSION")
    if expected and version != "opencode v" + expected:
        raise AssertionError(f"Expected {expected}, got {version}")
    print(version, flush=True)


def response_events(model, number, tool, payload, call_id, usage=None):
    response = {"id": f"resp_probe_{number}", "object": "response", "created_at": 0,
                "model": model, "status": "in_progress", "output": []}
    events = [{"type": "response.created", "response": response}]
    if tool == "execute":
        program = payload
        item = {"type": "custom_tool_call", "id": "ctc_" + call_id, "call_id": call_id,
                "name": tool, "input": program, "status": "completed"}
        events.extend([
            {"type": "response.output_item.added", "output_index": 0,
             "item": {**item, "input": "", "status": "in_progress"}},
            {"type": "response.custom_tool_call_input.delta", "item_id": item["id"],
             "output_index": 0, "delta": program},
            {"type": "response.custom_tool_call_input.done", "item_id": item["id"],
             "output_index": 0, "input": program},
        ])
    elif tool:
        name = tool
        item = {"type": "function_call", "id": "fc_" + call_id, "call_id": call_id,
                "name": name, "arguments": payload, "status": "completed"}
        events.extend([
            {"type": "response.output_item.added", "output_index": 0,
             "item": {**item, "arguments": "", "status": "in_progress"}},
            {"type": "response.function_call_arguments.delta", "item_id": item["id"],
             "output_index": 0, "delta": payload},
            {"type": "response.function_call_arguments.done", "item_id": item["id"],
             "output_index": 0, "arguments": payload, "name": name},
        ])
    else:
        answer = payload if payload is not None else "OK"
        text = {"type": "output_text", "text": answer, "annotations": []}
        item = {"type": "message", "id": "msg_probe", "role": "assistant", "status": "completed",
                "content": [text]}
        events.extend([
            {"type": "response.output_item.added", "output_index": 0,
             "item": {**item, "content": [], "status": "in_progress"}},
            {"type": "response.output_text.delta", "item_id": item["id"], "output_index": 0,
             "content_index": 0, "delta": answer},
        ])
    events.append({"type": "response.output_item.done", "output_index": 0, "item": item})
    usage = usage or {"input_tokens": 1, "input_tokens_details": {"cached_tokens": 0}, "output_tokens": 1,
             "output_tokens_details": {"reasoning_tokens": 0}, "total_tokens": 2}
    events.append({"type": "response.completed", "response": {**response, "status": "completed",
                   "output": [item], "usage": usage}})
    return "".join(f"event: {event['type']}\ndata: {json.dumps({**event, 'sequence_number': index})}\n\n"
                   for index, event in enumerate(events)).encode("utf-8")


def with_selection(tool, payload, extra):
    """Extend the harness's fixed source call using JSON data only."""
    if not isinstance(extra, dict) or set(extra) != {"_mcpOutput"} or not isinstance(extra["_mcpOutput"], list):
        raise ValueError("Only a selection array is permitted")
    code = tool == "execute"
    prefix, _, raw = payload.partition("(") if code else ("", "", payload)
    args = parse(raw[:-1] if code else raw)
    if not isinstance(args, dict) or "_mcpOutput" in args:
        raise ValueError("Invalid source arguments")
    text = json.dumps({**args, **extra}, separators=(",", ":"), allow_nan=False)
    return f"{prefix}({text})" if code else text


class Provider(http.server.BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def log_message(self, *_args):
        pass

    def reply(self, content_type, data):
        self.send_response(200)
        if content_type == "text/event-stream" and getattr(self.server.follow, "restore", None):
            self.send_header("X-Lab-Restore", self.server.follow.restore)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path.split("?", 1)[0] != "/v1/models":
            self.send_error(404)
            return
        self.reply("application/json", json.dumps({"object": "list", "data": [
            {"id": MODEL, "object": "model", "owned_by": "fixture"}]}).encode())

    def do_POST(self):
        if self.path.split("?", 1)[0] not in ("/v1/responses", "/responses", "/local-choice"):
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length < 1 or length > 8 * 1024 * 1024:
                self.send_error(413)
                return
            raw = self.rfile.read(length)
            if self.headers.get("Content-Encoding") == "gzip":
                raw = gzip.decompress(raw)
            body = json.loads(raw)
            if not isinstance(body, dict):
                raise ValueError("Responses request must be an object")
        except (OSError, ValueError, EOFError):
            self.send_error(400)
            return
        server = self.server
        if self.path.split("?", 1)[0] == "/local-choice":
            try:
                if getattr(server.follow, "host_only", False):
                    raise AssertionError("Host exported candidate requests")
                decision = server.follow.decide(body["views"])
                self.reply("application/json", json.dumps(decision).encode())
            except (AttributeError, AssertionError, KeyError, TypeError, ValueError, RuntimeError) as exc:
                server.failure = exc
                self.send_error(400)
            return
        server.requests += 1
        # Native trials never schedule a source here. The first external
        # request must already contain the plugin's call and its result.
        if (server.native and not server.observed and "tools" in body and
                server.prompt in json.dumps(body.get("input"))):
            try:
                items = body["input"]
                ids = [p["call_id"] for p in items if "output" in p and
                       p.get("call_id","").startswith("call_mcp_refresh_")]
                if not ids:
                    raise AssertionError("No local refresh before inference")
                server.source_id = ids[-1]
                server.skipped = (items[-1].get("role")=="user" or
                                  items[-1].get("call_id","").startswith("call_mcp_append_"))
                if server.receipt.exists()==server.skipped:
                    raise AssertionError("Missing or unexpected local receipt")
            except Exception as exc:
                server.failure = exc
        select = getattr(server.follow,"select_source",None)
        if (select and server.steps and server.failure is None and "tools" in body and
                server.prompt in json.dumps(body.get("input"))):
            try:
                earlier = select(body)
                if earlier:
                    server.skipped = True
                    server.source_id = earlier
                    server.steps.clear()
            except Exception as exc:
                server.failure = exc
        items = [x for x in body.get("input", []) if x.get("call_id") == server.source_id]
        tool, payload, call_id = None, None, server.source_id
        if items:
            server.observed = items
        elif server.prompt in json.dumps(body.get("input")) and server.steps:
            name = server.steps[0][0]
            if any(t.get("name") == name for t in body.get("tools", [])):
                tool, payload, call_id = server.steps.pop(0)
        usage = None
        # Preserve the original failure if OpenCode makes another request.
        if server.failure is None and server.follow and server.prompt in json.dumps(body.get("input")) and "tools" in body:
            try:
                args = server.follow(body)
                usage = getattr(server.follow, 'usage', None)
                if getattr(server.follow, "defer_source", False):
                    if not tool or call_id != server.source_id or items or not server.follow.restore:
                        raise AssertionError("Unexpected source deferral")
                    server.steps.insert(0, (tool, payload, call_id))
                    tool, payload, call_id = None, None, None
                elif isinstance(args, str):
                    if not items and server.source_id is not NO_SOURCE:
                        raise AssertionError("Missing source result")
                    payload = args
                elif args is not None and not items and tool and call_id == server.source_id:
                    payload = server.extended = with_selection(tool, payload, args)
                elif args is not None:
                    if not items or not any(t.get("name") == server.reader for t in body["tools"]):
                        raise AssertionError("Reader unavailable")
                    tool, payload = server.reader, json.dumps(args, separators=(",", ":"))
                    call_id = f"read_{server.requests}" + server.suffix
            except Exception as exc:
                server.failure = exc
                tool, payload = None, None
        self.reply("text/event-stream", response_events(MODEL, server.requests, tool, payload, call_id, usage))


def run(commands, calls, program, options, setup=None, *, follow=None, max_bytes=None, prompt=PROMPT,
        dialogue=None, native=False, deny_source=False, project_file=False):
    """Use a fresh home per trial or continue one isolated dialogue (home, turn, snapshot)."""
    binary = shutil.which("opencode")
    if not binary:
        raise RuntimeError("Install @opencode/cli and put opencode on PATH")
    home, turn, snapshot = dialogue or (None, 0, False)
    workspace = nullcontext(home) if dialogue else tempfile.TemporaryDirectory()
    with http.server.HTTPServer(("127.0.0.1", 0), Provider) as server, workspace as tmp, ExitStack() as stack:
        server.skipped = snapshot
        server.suffix = "_" + str(turn) if dialogue else ""
        server.source_id = CALL_ID + (str(0 if snapshot else turn) if dialogue else "")
        work = Path(tmp)
        receipt = work / ("receipt" + server.suffix)
        server.native, server.receipt = native, receipt
        servers = {s: {"type": "local", "command": [str(x).replace("{receipt}", str(receipt)) for x in command]}
                   for s, command in commands.items()}
        if program is None:
            for spec in servers.values():
                spec["codemode"] = False
        permissions = [{"action": f"{s}_{t}", "resource": "*", "effect": "deny" if deny_source else "allow"}
                       for s, t, _ in calls + ([setup] if setup else [])]
        server.reader = getattr(follow, "reader", "mcp_output_read")
        if follow:
            permissions.append({"action": server.reader, "resource": "*", "effect": "allow"})
        if program is None:
            permissions.append({"action": "execute", "resource": "*", "effect": "deny"})
        port = server.server_port
        owner = getattr(follow, "owner", None)
        if owner is not None:
            from tests.longtext.delivery import relay
            port = stack.enter_context(relay(owner, port))
        endpoint = f"http://127.0.0.1:{port}/v1"
        config = {"providers": {"openai": {"settings": {"baseURL": endpoint, "transport": "http",
                                                         "encoding": "none"}}},
                  "permissions": permissions, "mcp": {"servers": servers}}
        if options and options.get("trial"):
            config["compaction"] = {"keep":{"tokens":0},"background":False}
        if getattr(follow, "cap", None):
            config["agents"] = {"build": {"steps": follow.cap}}
        permissions.extend(getattr(follow,"rules",()))
        if max_bytes is not None:
            config["tool_output"] = {"max_bytes": max_bytes}
        if options is not None:
            package = os.environ.get("PLUGIN_DIR", str(Path(__file__).resolve().parents[1]))
            config["plugins"] = [{"package": package, "options": options}]
        if project_file:
            # Exercise project discovery without opening or modifying a user's configuration.
            if dialogue or getattr(follow, "workspace", None):
                raise ValueError("Project file checks require a fresh temporary workspace")
            project = {"mcp": config.pop("mcp")}
            if "plugins" in config:
                (work / "opencode-mcp-output").symlink_to(Path(package).resolve(), target_is_directory=True)
                project["plugins"] = config.pop("plugins")
                project["plugins"][0]["package"] = "./opencode-mcp-output"
            with (work / "opencode.jsonc").open("x", encoding="utf-8") as fp:
                json.dump(project, fp)
        env = {k: os.environ[k] for k in ("PATH", "USER", "LANG", "TMPDIR", "TERM") if k in os.environ}
        env.update({"HOME": tmp, "NO_PROXY": "127.0.0.1", "OPENAI_API_KEY": "sk-local-fixture-only",
                    "OPENCODE_DISABLE_MODELS_FETCH": "1", "OPENCODE_DISABLE_AUTOUPDATE": "1",
                    "OPENCODE_DISABLE_CLAUDE_CODE": "1", "OPENCODE_CONFIG_CONTENT": json.dumps(config)})
        for kind in ("config", "data", "cache", "state"):
            env[f"XDG_{kind.upper()}_HOME"] = str(work / kind)
        server.prompt, server.follow, server.failure = json.dumps(prompt)[1:-1], follow, None
        server.requests, server.observed, server.steps = 0, None, []
        server.extended = None
        if setup:
            s, t, args = setup
            server.steps.append((f"{s}_{t}", json.dumps(args), "setup") if program is None else
                                ("execute", f"return await tools.{s}.{t}({json.dumps(args)})", "setup"))
        s, t, args = calls[0]
        target = (f"{s}_{t}", json.dumps(args), server.source_id) if program is None else ("execute", program, server.source_id)
        if not snapshot and not native:
            server.steps.append(target)
        thread = threading.Thread(target=server.serve_forever, args=(0.05,), daemon=True)
        thread.start()
        try:
            argv = [binary, "run", "--standalone", "--model", f"openai/{MODEL}", prompt]
            if turn:
                argv.insert(2, "--continue")
            with subprocess.Popen(argv, cwd=getattr(follow,"workspace",None) or work, env=env, stdin=subprocess.DEVNULL, start_new_session=True,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as proc:
                try:
                    status = proc.wait(timeout=90)
                finally:
                    try:
                        os.killpg(proc.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
        finally:
            server.shutdown()
            thread.join()
        if server.failure:
            raise server.failure
        if server.source_id is NO_SOURCE:
            if status or server.steps or server.observed or receipt.exists() or not server.skipped or not isinstance(follow.answer,str):
                raise AssertionError("Invalid answer without a source")
            return [], None
        if status or server.steps or not server.observed or receipt.exists() == server.skipped:
            raise AssertionError(f"exit={status}, requests={server.requests}, steps left={len(server.steps)}, "
                                 f"receipt={receipt.exists()}, output={bool(server.observed)}")
        call, reply = server.observed
        expected = server.extended or target[1]
        if call["name"] != target[0] or (call["input"] != expected if program else
                                         parse(call["arguments"]) != parse(expected)):
            raise AssertionError("unexpected tool call")
        lines = [] if server.skipped else receipt.read_text(encoding="utf-8").splitlines()
        return [parse(line) for line in lines], reply["output"]

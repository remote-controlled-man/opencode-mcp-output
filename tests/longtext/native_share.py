"""Local OpenCode Direct trials. Real stdio tools, native permission rules, no snapshot reader."""

import http.server
import json
import os
import shutil
import sys
import threading
from contextlib import contextmanager, nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tests import driver, real

from .adaptive_table import save
from .brief_cli import NAME, PROMPT, install
from .brief_meter import charge, output
from .confidence_cases import ARMS as RISK
from .confidence_cases import task as risk_task
from .delivery import Authority, BoundOwner, GrantSource, Owner
from .demand import ENCODERS, wire
from .intent_cases import ARMS, demand, detailed, instruction
from .large_run import length, tokens
from .measure import check
from .owner_cases import ARMS as OWNED
from .owner_cases import task
from .recovery_cases import (
    CAPPED,
    LONG,
    capped_task,
    host_order,
    host_task,
    independent_task,
    thin_task,
)
from .recovery_cases import task as long_task
from .scope_cases import ARMS as SCOPED
from .scope_cases import detail
from .scope_cases import task as scoped_task
from .source_cases import ARMS as SOURCE
from .source_cases import PROOF, switch_at
from .source_cases import task as source_task
from .split_cases import ARMS as SPLIT
from .split_cases import task as split_task
from .terms_cases import NEW
from .terms_cases import task as terms_task
from .warm import ready


@contextmanager
def article(root):
    class Fixture(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.path == "/robots.txt":
                data = b"User-agent: *\nAllow: /\n"
            elif self.path in ("/one.html", "/two.html"):
                data = (root / self.path[1:]).read_bytes()
            else:
                return self.send_error(404)
            self.send_response(200)
            self.send_header(
                "Content-Type",
                "text/html; charset=utf-8"
                if self.path != "/robots.txt"
                else "text/plain",
            )
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    with http.server.HTTPServer(("127.0.0.1", 0), Fixture) as server:
        t = threading.Thread(target=server.serve_forever, args=(0.05,), daemon=True)
        t.start()
        try:
            yield server.server_port
        finally:
            server.shutdown()
            t.join()


def document(root, kind, code):
    import fitz
    from docx import Document

    text = Path("fixtures/en.txt").read_text().replace("713", str(code))
    source = root / "one"
    if kind == "fetch":
        source = source.with_suffix(".html")
        source.write_text(
            Path("fixtures/en.html").read_text().replace("713", str(code))
        )
    elif kind in ("word", "short"):
        source = source.with_suffix(".docx")
        doc = Document()
        doc.add_paragraph(
            text if kind == "word" else f"Field notes {code}. Archive note 924."
        )
        doc.save(source)
    elif kind.startswith("ocr"):
        source = source.with_suffix(".png")
        with fitz.open() as pdf:
            page = pdf.new_page(width=610, height=880)
            check(
                page.insert_textbox((30, 30, 580, 850), text, fontsize=10) >= 0,
                "Overflow",
            )
            page.get_pixmap(matrix=fitz.Matrix(3, 3)).save(source)
    else:
        source = source.with_suffix(".txt")
        source.write_text(text)
    shutil.copyfile(source, source.with_stem("two"))


def service(root, kind, port):
    if kind == "fetch":
        return (
            "fetch",
            "fetch",
            [
                "web-env/bin/mcp-server-fetch",
                "--allow-private-ips",
                "--allowed-hosts",
                "127.0.0.1",
                "--no-readability-js",
            ],
            lambda stem: {"url": f"http://127.0.0.1:{port}/{stem}.html"},
        )
    if kind in ("word", "short"):
        return (
            "mark",
            "convert_to_markdown",
            ["web-env/bin/markitdown-mcp"],
            lambda stem: {"uri": (root / (stem + ".docx")).as_uri()},
        )
    if kind.startswith("ocr"):
        return (
            "vision",
            "ocr_image" if kind == "ocr_order" else kind,
            [sys.executable, "-I", str(Path("vision/server.py").resolve())],
            lambda stem: {"path": str(root / (stem + ".png")), "languages": ["en-US"]},
        )
    return (
        "files",
        "read_text_file",
        [shutil.which("mcp-server-filesystem"), str(root)],
        lambda stem: {"path": str(root / (stem + ".txt"))},
    )


def reconstruct(anchor, link):
    check(
        set(link) == {"same_json_from", "indent", "key_order"} and link["indent"] == 2,
        "Layout",
    )
    orders = {tuple(sorted(keys)): keys for keys in link["key_order"]}

    def visit(item):
        if isinstance(item, list):
            return [visit(x) for x in item]
        if isinstance(item, dict):
            keys = orders[tuple(sorted(item))]
            return {k: visit(item[k]) for k in keys}
        return item

    return json.dumps(visit(json.loads(anchor)), indent=2, ensure_ascii=False)


SIGNALS = ("stock", "right", "wrong", "gaps", "stuck", "easy", "revoke")


def declaration(arm, q):
    """Test host work orders. No provider observations or request-body fields."""
    if arm == "stock":
        return None
    if arm in ("easy", "stuck", "revoke"):
        return ("lookup", "compact", "compact")
    if q <= 5:
        job = ("bind", "original" if arm != "wrong" else "compact", "compact")
    elif 8 <= q <= 10:
        job = ("quote", "compact", "original")
    elif q == 11:
        job = ("compare", "original", "original")
    else:
        job = ("lookup", "compact", "compact")
    if arm == "gaps":
        if q in (4, 6, 9, 12):
            return None
        if q == 14:
            return ("lookup", "original", "original")
    return job


def bounded(independent, setting):
    if setting is None:
        return False
    if setting != "1" or not independent:
        raise ValueError("Capped trials require the independent policy and bound relay")
    return True


def run(dest, kind, trial, count, *, delta=False):
    driver.check_version()
    dest.mkdir()
    root = (dest / "docs").resolve()
    root.mkdir()
    plugin = (dest / "plugin").resolve()
    install(plugin)
    scenario = dest.name.split("-")[0]
    series = {
        "chain": "serial",
        "reach": "rapid",
        "bounce": "rapid",
        "steady": "rapid",
        "first": "first",
        "lock": "serial",
    }
    independent = os.getenv("LAB_INDEPENDENT") == "1" and scenario in (
        *CAPPED,
        "source_access",
        PROOF,
    )
    capped = bounded(independent, os.getenv("LAB_CAPPED"))
    local = bounded(capped, os.getenv("LAB_LOCAL_HISTORY"))
    recovery = independent or scenario in LONG or os.getenv("LAB_RECOVERY") == "1"
    terms = recovery or os.getenv("LAB_TERMS") == "1" or scenario in NEW
    adaptive = (
        independent
        or scenario in SOURCE
        or scenario == PROOF
        or scenario in NEW
        or scenario in LONG
    )
    switch = switch_at(scenario, trial)
    owned = adaptive or (
        scenario in SCOPED or scenario in OWNED or scenario in RISK or scenario in SPLIT
    )
    prompt_task = (
        (long_task if recovery else terms_task if terms else source_task)
        if adaptive
        else scoped_task
        if scenario in SCOPED
        else split_task
        if scenario in SPLIT
        else risk_task
        if scenario in RISK
        else task
    )
    if capped:
        prompt_task = host_task if local else capped_task
    elif independent:
        prompt_task = thin_task if os.getenv("LAB_THIN") == "1" else independent_task
    intent = owned or scenario in ARMS
    phased = (
        intent
        or scenario in SIGNALS
        or scenario
        in (
            "calm",
            "front",
            "back",
            "double",
            "shift",
            "stress",
            "race",
        )
    )
    hosted = (
        phased
        or scenario in series
        or scenario
        in (
            "hot",
            "mixed",
            "clean",
            "blocked",
            "storm",
        )
    )
    if hosted:
        shutil.copyfile("local.mjs", plugin / "local.mjs")
    from .variants import CASES, DELTA_CASES, SHIFTED, make, verify, version

    point = dest.name.startswith(("point-", "gate-"))
    repair = dest.name.startswith("point-") and kind != "auth"
    case = kind
    variant = case in (DELTA_CASES if delta else CASES)
    if variant:
        kind = make(root, case, trial, 1)
    controls = kind == "auth"
    history = []
    with (
        patch.dict(os.environ, PLUGIN_DIR=str(plugin)),
        TemporaryDirectory() as home,
        article(root) as port,
    ):
        server, tool, cmd, args = service(root, kind, port)
        if scenario in ("blend", "scope_turn", "source_turn"):
            standard = args("one")

            def option(stem):
                if stem == "one":
                    return standard
                if kind == "fetch":
                    return {**standard, "raw": True}
                return {**standard, "language_correction": False}

            args = option
        cmd[0] = str(Path(cmd[0]).absolute())
        name = server + "_" + tool
        grants = [{"name": name, "args": wire(args(s))} for s in ("one", "two")]
        authority = Authority(grants) if owned else None
        binding = GrantSource(authority) if capped else None
        for q in range(1, count + 1):
            code = 713 if q < 7 or q >= 11 else 835
            if variant:
                code = 713 if case in SHIFTED else version(q)
                if q > 1:
                    make(root, case, trial, q)
            elif q in (1, 7, 11):
                document(root, kind, code)
            stem = (
                ("two" if q in (4, 5, 6, 8) else "one")
                if controls
                else ("two" if q == 10 and not variant else "one")
            )
            if detailed(scenario, q) or detail(scenario, q):
                stem = "two"
            if switch and q >= switch:
                from .variants import TOPICS

                # Route on the actual earlier tool text, never on the prediction.
                if TOPICS[trial - 1][0] in history[-1][1]:
                    stem = "two"
                    make(root, case, trial % 3 + 1, q)
                    source = root / ("one.html" if kind == "fetch" else "one.png")
                    source.rename(source.with_stem("two"))
            if controls and stem == "two":
                (root / "two.txt").write_text(
                    (root / "one.txt").read_text().replace(str(code), "867")
                )
                code = 867
            if controls and delta:
                path = root / (stem + ".txt")
                path.write_text(
                    path.read_text().split("New edition ")[0] + f"New edition {q}."
                )
            static = controls and q == 4
            late = controls and q in (5, 7)
            denied = (
                args("one")["path"] if static else args(stem)["path"] if late else None
            )
            events = (dest / f"events{q}").resolve()
            trace = (dest / f"trace{q}").resolve()
            native = {
                "events": str(events),
                "inline": True,
                "ordered": kind == "ocr_order",
            }
            if delta:
                pairs = (dest / f"pairs{q}").resolve()
                native.update(
                    pairs=str(pairs), delta="bbox" if kind == "ocr_order" else "splice"
                )
                if hosted:
                    native["host"] = {
                        "report": str((dest / f"stats{q}").resolve()),
                        "policy": series.get(
                            scenario, "always" if scenario == "hot" else "reserve"
                        ),
                    }
                    if phased:
                        native["host"].update(
                            phase=True,
                            policy="forced"
                            if scenario in ("stress", "race")
                            else "phase",
                        )
                        if scenario in SIGNALS:
                            native["host"]["policy"] = "signal"
                            native["work"] = declaration(scenario, q)
                            native["noClock"] = scenario == "stock" or (
                                scenario == "gaps" and q == 16
                            )
                            native["stale"] = scenario == "gaps" and q in (5, 7, 10, 13)
                        if intent:
                            native["host"]["policy"] = "intent"
                        if (
                            scenario
                            in (
                                "race",
                                "revoke",
                                "guard",
                                "rights",
                                "access",
                                "split_access",
                                "scope_access",
                                "source_access",
                            )
                            and q == 9
                        ):
                            native["race"] = {
                                "first": args("one")["path"],
                                "second": args("two")["path"],
                            }
                    if scenario == "lock" and q == 9:
                        native["denyReplay"] = args(stem)["path"]
                if point:
                    native["point"] = True
                if dest.name.startswith(("fault-", "point-")) and not controls:
                    native["fault"] = {6: "corrupt", 8: "missing"}.get(q)
            if late:
                native["denyAfter"] = denied
            opts = {
                "tools": [],
                "epoch": "local",
                "trace": str(trace),
                "managed": [name],
                "grants": grants,
                "native": native,
            }
            sent = []

            controller = None
            if point:
                from .point import Controller

                event = "deny" if late else "repair" if repair and q == 9 else ""
                controller = Controller(event, denied)

            def follow(body, sent=sent, controller=controller, q=q):
                if controller:
                    controller.observe(body)
                sent.append(body)
                if phased:
                    current = driver.CALL_ID + str(q - 1)
                    after = any(
                        x.get("call_id") == current
                        and x.get("type") == "function_call_output"
                        for x in body["input"]
                    )
                    front = scenario in ("front", "double", "stress") or (
                        scenario == "shift" and 9 <= q <= 11
                    )
                    back = (
                        scenario in ("back", "double", "stress")
                        or (scenario == "shift" and 6 <= q <= 10)
                        or (controls and q == 9)
                    )
                    if scenario in SIGNALS and not controls:
                        # The endpoint decides separately, after seeing what was sent.
                        mixed = scenario in ("stock", "right", "wrong", "gaps")
                        front = scenario == "stuck" or (
                            mixed and (3 <= q <= 5 or q == 11)
                        )
                        back = scenario == "stuck" or (mixed and 8 <= q <= 11)
                    if owned:
                        front, back = prompt_task(scenario, trial, q)[1:3]
                    elif intent:
                        front, back = demand(scenario, q)
                    follow.restore = None
                    if back if after else front:
                        follow.restore = next(
                            (
                                x["call_id"]
                                for x in body["input"]
                                if x.get("type") == "function_call_output"
                                and x["call_id"] != current
                                and x["output"].startswith(
                                    (
                                        '{"from":',
                                        '{"same_json_from":',
                                        '{"identical_text_from":',
                                    )
                                )
                            ),
                            None,
                        )
                    if controls and after and q in (4, 5, 7):
                        follow.restore = driver.CALL_ID + str(3 if q == 5 else 0)
                    follow.defer_source = bool(follow.restore and not after)
                    return "OK" if after else None
                if hosted:
                    follow.restore = None
                    if len(sent) == 2 or (scenario in series and 3 <= len(sent) <= 7):
                        if (
                            scenario in ("chain", "reach", "first")
                            or (scenario == "bounce" and 6 <= q <= 10)
                            or (scenario == "lock" and q == 9)
                            or scenario in ("hot", "storm")
                            or (scenario == "mixed" and 6 <= q <= 10)
                        ):
                            follow.restore = next(
                                (
                                    x["call_id"]
                                    for x in body["input"][:-2]
                                    if x.get("type") == "function_call_output"
                                    and x["output"].startswith(
                                        (
                                            '{"from":',
                                            '{"identical_text_from":',
                                            '{"same_json_from":',
                                        )
                                    )
                                ),
                                None,
                            )
                        if controls and q in (4, 5, 7):
                            follow.restore = driver.CALL_ID + str(3 if q == 5 else 0)
                return None if len(sent) == 1 else "OK"

            if owned:
                if (
                    adaptive
                    or scenario in RISK
                    or scenario in SPLIT
                    or scenario in SCOPED
                ):
                    native["host"]["risk"] = True
                    native["host"]["split"] = (
                        adaptive or scenario in SPLIT or scenario in SCOPED
                    )
                    if adaptive:
                        native["host"]["source"] = True
                        native["host"]["terms"] = terms
                        native["host"]["recovery"] = recovery
                        native["host"]["independent"] = independent
                    if adaptive or scenario in SCOPED:
                        native["host"]["scoped"] = True
                if capped:
                    follow.owner = BoundOwner(authority, binding)
                    native["host"]["capped"] = True
                    if local:
                        native["host"]["localTask"] = host_order(scenario, trial, q)
                    native["host"]["lease"] = follow.owner.lease()
                else:
                    follow.owner = Owner(authority)
                    native["host"]["lease"] = follow.owner.ticket
            follow.host_only = hosted

            if controller:
                follow.decide = controller.decide
            follow.rules = (
                [{"action": name, "resource": denied, "effect": "deny"}]
                if static
                else []
            )
            ctx = ready(cmd) if server in ("mark", "fetch") else nullcontext(cmd)
            with ctx as target:
                receipts, answer = driver.run(
                    {
                        server: [
                            sys.executable,
                            "-I",
                            real.__file__,
                            "{receipt}",
                            server,
                            *target,
                        ]
                    },
                    [(server, tool, args(stem))],
                    None,
                    opts,
                    follow=follow,
                    dialogue=(home, q - 1, False),
                    prompt=prompt_task(scenario, trial, q)[0]
                    if owned
                    else instruction(scenario, trial, q)
                    if intent
                    else PROMPT,
                    max_bytes=524288,
                )
            if owned:
                check(
                    [x[0] for x in follow.owner.sent] == sent
                    and not follow.owner.rejected,
                    "unexpected relay path",
                )
                (dest / f"aux{q}").write_text(wire(follow.owner.aux))
                (dest / f"relay{q}").write_text(
                    wire([x[1:] for x in follow.owner.sent])
                )
            if hosted:
                stats = [
                    json.loads(s) for s in (dest / f"stats{q}").read_text().splitlines()
                ]
                if phased:
                    check(
                        len(stats) == 2
                        and len(sent) == 2 + sum(x["extra"] > 0 for x in stats),
                        "Stage count",
                    )
                    check(
                        not stats[0]["denied"]
                        and stats[1]["denied"] == (controls and q in (4, 5, 7, 9)),
                        "Stage denial",
                    )
                    if controls and q == 9:
                        check(
                            len(sent) == 2
                            and ["revoke-during-check", 1]
                            in [json.loads(x) for x in events.read_text().splitlines()],
                            "Revoke while waiting",
                        )
                else:
                    check(len(stats) == 3, "Missing host observation")
                    check(len(sent) == 2 + len(stats[-1]["hops"]), "Unexpected retries")
                if not phased and controls:
                    check(
                        stats[-1]["denied"]
                        == (q in (4, 5, 7) or (q == 9 and scenario == "lock")),
                        "Revoked",
                    )
                    if scenario == "lock" and q == 9:
                        check(
                            len(sent) == 3 and stats[-1]["blockedControl"] > 0,
                            "Denied mid-chain",
                        )
            check(
                len(receipts) == 1 and (hosted or len(sent) == 2),
                "Unexpected source call count",
            )
            _, reply, _ = receipts[0]
            check(
                not reply.get("isError") and len(reply["content"]) == 1, "Source failed"
            )
            text = reply["content"][0]["text"]
            check(str(code) in text and "924" in text, "Source version")
            raw = [json.loads(s) for s in trace.read_text().splitlines()]
            logs = [json.loads(s) for s in events.read_text().splitlines()]
            check(
                len(raw) == 2
                and all(NAME not in [t["name"] for t in b["tools"]] for b in sent),
                "No native reader expected",
            )
            if controller:
                expected_status = (
                    "denied" if late else "restored" if repair and q == 9 else ""
                )
                check(controller.status == expected_status, "Wrong recovery")
                (dest / f"choices{q}").write_text(
                    wire(
                        {
                            "steps": controller.steps,
                            "status": controller.status,
                            "target": controller.pin[1] if controller.pin else None,
                        }
                    )
                )
            if delta:
                (dest / f"sent{q}").write_text(
                    "".join(json.dumps(f, ensure_ascii=False) + "\n" for f in sent)
                )
                sent = [
                    json.loads(line)["legacy"]
                    for line in pairs.read_text().splitlines()
                ]
                check(len(sent) == 2, "Missing paired control")
            latest = raw[1]["input"][-1]["output"]
            if switch:
                from .variants import TOPICS

                expected_alt = q >= switch and (q - switch) % 2 == 0
                check(
                    (stem == "two") == expected_alt
                    and TOPICS[trial % 3 if expected_alt else trial - 1][0] in latest,
                    "Wrong site",
                )
            if variant:
                verify(
                    case, q, json.loads(latest) if case.startswith("json_") else latest
                )
            check(
                latest == text
                or (
                    kind in ("ocr_image", "ocr_order")
                    and json.loads(latest) == reply["structuredContent"]
                ),
                "Transport mismatch",
            )
            check(
                answer == ("Snapshot unavailable" if late else latest),
                "Current result escaped guard",
            )
            if static or late:
                check(
                    any(isinstance(x, list) and x[0] == "denied" for x in logs),
                    "No native deny",
                )

            def check_frame(
                original,
                frame,
                after,
                stem=stem,
                latest=latest,
                denied=denied,
                q=q,
                late=late,
            ):
                check(
                    len(original["input"]) == len(frame["input"])
                    and original["tools"] == frame["tools"],
                    "Changed shape",
                )
                seen = {}
                links = 0
                for old, now in zip(original["input"], frame["input"], strict=True):
                    if old.get("type") != "function_call_output":
                        check(old == now, "Changed non-result")
                        continue
                    check({**now, "output": old["output"]} == old, "Lost call id")
                    index = int(old["call_id"].removeprefix(driver.CALL_ID))
                    origin, content = (history + [(args(stem), latest)])[index]
                    check(old["output"] == content, "History changed")
                    if denied and origin.get("path") == denied and (after or not late):
                        check(now["output"] == "Snapshot unavailable", "Revoked result")
                        continue
                    key = (wire(origin), content)
                    eligible = (
                        index < q - 1
                        and 1024 <= len(content) <= 64000
                        and len(content.encode()) <= 64000
                    )
                    if eligible and key in seen:
                        check(
                            json.loads(now["output"])
                            == {"identical_text_from": seen[key]},
                            "Invalid shared reference",
                        )
                        links += 1
                    elif kind == "ocr_order" and eligible and now["output"] != content:
                        link = json.loads(now["output"])
                        [(source, anchor)] = [
                            k for k, v in seen.items() if v == link["same_json_from"]
                        ]
                        check(
                            source == wire(origin)
                            and reconstruct(anchor, link) == content,
                            "Unrecoverable JSON",
                        )
                        links += 1
                    else:
                        check(now["output"] == content, "Lost original")
                        if eligible:
                            seen[key] = old["call_id"]
                return links

            links = [
                check_frame(a, b, bool(i))
                for i, (a, b) in enumerate(zip(raw, sent, strict=True))
            ]
            if not late:
                check(links[0] == links[1], "Changed live output")
            if controls and denied:
                secret = "867" if stem == "two" and late else str(713 if q < 7 else 835)
                check(
                    "Field notes " + secret not in wire(sent[-1]["input"]),
                    "Denied text escaped",
                )
            history.append((args(stem), latest))
            for label, enc in ENCODERS.items():
                for b in raw + sent:
                    check(
                        charge(b, label) == length(b, enc), "Split tokenizer mismatch"
                    )
                tail = output(sent[1]["input"][-2], label) + tokens(label, "OK")
                full = sum(charge(b, label) for b in raw) + tail
                total = sum(charge(b, label) for b in sent) + tail
                yield {
                    "case": case,
                    "trial": trial,
                    "q": q,
                    "version": code,
                    "encoder": label,
                    "links": links[0],
                    "chars": len(latest),
                    "checks": len(
                        [x for x in logs if isinstance(x, list) and x[0] == name]
                    ),
                    "deny": "late" if late else "path" if static else "",
                    "full": full if not controls else "",
                    "total": total,
                    "output": tail,
                }
            print(kind, trial, q, code, len(latest), links[0], flush=True)


if __name__ == "__main__":
    kind = sys.argv[1]
    trial = int(sys.argv[2])
    prefix = sys.argv[4] if len(sys.argv) > 4 else "source"
    if (
        prefix not in SOURCE
        and prefix not in NEW
        and prefix not in LONG
        and not (os.getenv("LAB_INDEPENDENT") == "1" and prefix in CAPPED)
        and prefix not in SCOPED
        and prefix not in SPLIT
        and prefix not in RISK
        and prefix not in OWNED
        and prefix not in ARMS
        and prefix not in SIGNALS
        and prefix
        not in (
            "source",
            "delta",
            "fault",
            "point",
            "gate",
            "hot",
            "mixed",
            "clean",
            "blocked",
            "storm",
            "chain",
            "reach",
            "first",
            "steady",
            "bounce",
            "lock",
            "calm",
            "front",
            "back",
            "double",
            "shift",
            "stress",
            "race",
        )
    ):
        raise ValueError("Unknown study")
    dest = Path(f"{prefix}-{kind}-{trial}")
    rows = list(run(dest, kind, trial, int(sys.argv[3]), delta=prefix != "source"))
    save(dest / "share.csv", rows)

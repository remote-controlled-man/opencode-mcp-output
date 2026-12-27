"""Only synthetic two-stage sessions, plus a separate two-socket linearization test."""

import http.client
import http.server
import json
import multiprocessing
import re
import sys
import threading
from pathlib import Path
from unittest.mock import patch

from .adaptive_table import require, save
from .brief_meter import charge, output, tokens
from .delivery import Authority, BoundOwner, GrantSource, Owner, relay
from .delta_table import frames
from .native_share import driver, run


def withdraw(issuer):
    """External administrator gets no lease, sender object or callback."""
    process = multiprocessing.get_context("spawn").Process(target=issuer.revoke)
    process.start()
    process.join(4)
    require(process.exitcode == 0)
    process.close()


def probe(t, mode, arm="flare", source="json_shift"):
    count = int(mode.endswith("retry"))
    folder = Path(f"{arm}-{mode}-{t}")
    original = driver.run
    attempted = []
    seen = []

    def intercept(commands, calls, program, opts, **kwargs):
        if kwargs["dialogue"][1] == 2:
            owner = kwargs["follow"].owner
            seen.append(owner)
            write = owner.write

            def guarded(ticket, packet, send):
                if ticket == owner.ticket and len(owner.sent) == count:
                    attempted.append(packet)
                    if mode.startswith("silent"):
                        withdraw(owner.authority)
                        require(not owner.revoked)
                    else:
                        owner.revoke()
                write(ticket, packet, send)

            owner.write = guarded
        return original(commands, calls, program, opts, **kwargs)

    with patch.object(driver, "run", intercept):
        try:
            list(run(folder, source, t, 3, delta=True))
        except AssertionError as exc:
            require(
                re.fullmatch(
                    rf"exit=[1-9]\d*, requests={count}, steps left=1, receipt=False, output=False",
                    str(exc),
                )
            )
        else:
            raise AssertionError("Revocation must abort")
    (owner,) = seen
    require(len(owner.sent) == count and owner.rejected == len(attempted) == 1)
    (raw,) = frames(folder, "trace", 3)
    (pair,) = frames(folder, "pairs", 3)
    require(pair["legacy"] == raw and pair["ids"])
    require(attempted == [raw if count else pair["delta"]])
    if count:
        require(owner.sent[0][0] == pair["delta"])
    prompt = control = reply = 0
    if count:
        packet = owner.sent[0][0]
        ident = next(
            v["call_id"]
            for v in packet["input"]
            if v.get("output", "").startswith('{"from":')
        )
        prompt = charge(packet, "o200k_base")
        control = tokens(
            "o200k_base", json.dumps({"restore": ident}, separators=(",", ":"))
        )
        reply = tokens("o200k_base", "OK")
    return setup(
        folder,
        t,
        mode,
        count,
        prompt + control + reply,
        len(owner.aux),
        sum(x[1] for x in owner.aux),
    )


def setup(folder, t, mode, count=0, partial=0, aux=None, aux_bytes=None):
    total = 0
    for q in (1, 2):
        a, b = frames(folder, "sent", q)
        require([a, b] == frames(folder, "trace", q))
        total += (
            charge(a, "o200k_base")
            + charge(b, "o200k_base")
            + output(b["input"][-2], "o200k_base")
            + tokens("o200k_base", "OK")
        )
    require((folder / "trace3").exists() and not (folder / "stats3").exists())
    return {
        "trial": t,
        "mode": mode,
        "setup_questions": 2,
        "setup_tokens": total,
        "blocked_q": 3,
        "prior_sends": count,
        "partial": partial,
        "delivered_after_revoke": 0,
        "aux3": aux,
        "aux3_bytes": aux_bytes,
    }


def race(t, case, *, packet=None, permission=None, bound=False):
    target = []

    class Sink(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            target.append(
                (
                    self.rfile.read(int(self.headers["Content-Length"])),
                    list(self.headers),
                )
            )
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()

    grant = [{"name": "read", "args": "{}"}]
    modes = ("clean", "silent", "detached")
    if bound:
        modes += ("missing", "mismatch", "replace", "disconnect")
        require(case in modes)
    if packet is not None:
        require(case in modes and permission is not None)
        grant = [permission]
    issuer = Authority(grant)
    if bound:
        source = GrantSource(Authority(grant) if case == "mismatch" else issuer)
        owner = BoundOwner(issuer, None if case == "missing" else source)
        issued = False
        try:
            issued = owner.lease() == owner.ticket
        except PermissionError:
            require(case in ("missing", "mismatch"))
        require(issued == (case not in ("missing", "mismatch")))
        # Even when the host declined a lease, exercise the write guard
        # with the internal ticket to verify an attempted send is denied.
    else:
        owner = Owner(issuer)
    body = {
        "input": [
            {
                "type": "function_call",
                "name": "read",
                "arguments": "{}",
                "call_id": "x",
            },
            {"type": "function_call_output", "output": "sample", "call_id": "x"},
        ]
    }
    if packet is not None:
        body = packet
    raw = json.dumps(body).encode()
    entered = threading.Event()
    done = threading.Event()

    def revoke():
        entered.set()
        owner.revoke()
        done.set()

    thread = threading.Thread(target=revoke)
    send = http.client.HTTPConnection.send
    serialized = []

    def concurrent(conn, data):
        if conn.port == server.server_port and not entered.is_set():
            thread.start()
            require(entered.wait(3))
            serialized.append(owner.lock.locked() and not done.wait(0.02))
        return send(conn, data)

    with (
        http.server.HTTPServer(("127.0.0.1", 0), Sink) as server,
        relay(owner, server.server_port) as port,
    ):
        worker = threading.Thread(
            target=server.serve_forever, args=(0.01,), daemon=True
        )
        worker.start()

        def post(ticket, data=raw):
            with_conn = http.client.HTTPConnection("127.0.0.1", port, timeout=4)
            try:
                with_conn.request(
                    "POST", "/v1/responses", data, {"X-Lab-Lease": ticket}
                )
                response = with_conn.getresponse()
                response.read()
                return response.status
            finally:
                with_conn.close()

        try:
            expected = 0
            if case == "foreign":
                require(post(Owner(issuer).ticket) == 403)
            elif case == "arguments":
                body["input"][0]["arguments"] = '{"path":"other"}'
                require(post(owner.ticket, json.dumps(body).encode()) == 403)
            elif case == "revoked":
                owner.revoke()
                require(post(owner.ticket) == 403 and post(owner.ticket) == 403)
            elif case == "inflight":
                with patch.object(http.client.HTTPConnection, "send", concurrent):
                    require(post(owner.ticket) == 200)
                thread.join(3)
                require(
                    serialized == [True] and done.is_set() and post(owner.ticket) == 403
                )
                expected = 1
            else:
                external = {"allowed": True}

                def change():
                    external["allowed"] = False
                    if bound and case in ("replace", "disconnect"):
                        source.replace(Authority(grant) if case == "replace" else None)
                    if case == "silent":
                        withdraw(issuer)
                        require(not owner.revoked)
                    if case == "detached" and packet is not None:
                        # The external policy changes in a separate process, but
                        # it does not share the sender's authority.
                        external_owner = Owner(Authority(grant))
                        require(external_owner.permits(external_owner.ticket, packet))
                        withdraw(external_owner.authority)
                        require(
                            not external_owner.permits(external_owner.ticket, packet)
                        )
                    if case == "coordinated":
                        owner.revoke()

                if case != "clean":
                    owner.before = change
                expected = int(case in ("clean", "detached"))
                require(post(owner.ticket) == (200 if expected else 403))
                require(external["allowed"] == (case == "clean"))
            require(len(target) == expected == len(owner.sent))
            for data, keys in target:
                require(data == raw and "X-Lab-Lease" not in keys)
            return {
                "trial": t,
                "case": case,
                **({"issued": int(issued)} if bound else {}),
                "received": len(target),
                "denied": owner.rejected,
                "stale": int(case in ("silent", "detached") and bool(target)),
            }
        finally:
            server.shutdown()
            worker.join()


if __name__ == "__main__":
    rows = []
    for t in (1, 2, 3):
        for c in (
            "clean",
            "foreign",
            "arguments",
            "revoked",
            "coordinated",
            "inflight",
            "silent",
            "detached",
        ):
            rows.append(race(t, c))
    save("races.csv", rows)
    if sys.argv[1:] not in (
        [],
        ["--risk"],
        ["--risk-web"],
        ["--split-web"],
        ["--scope-web"],
        ["--source-web"],
    ):
        raise SystemExit(
            "expected --risk or --risk-web or --split-web or --scope-web or --source-web"
        )
    arm = (
        "source_proof"
        if sys.argv[1:] == ["--source-web"]
        else "scope_surge"
        if sys.argv[1:] == ["--scope-web"]
        else "split_surge"
        if sys.argv[1:] == ["--split-web"]
        else "surge"
        if sys.argv[1:]
        else "flare"
    )
    # A live OCR result may not admit a byte-exact delta on question 3.
    # Use deterministic HTML when testing rejection of a mandatory restore.
    source = (
        "web_clock"
        if sys.argv[1:]
        in (["--risk-web"], ["--split-web"], ["--scope-web"], ["--source-web"])
        else "json_shift"
    )
    checks = []
    for t in (1, 2, 3):
        modes = ["primary", "retry"]
        if arm == "source_proof":
            modes.extend(("silent_primary", "silent_retry"))
        for mode in modes:
            checks.append(probe(t, mode, arm, source))
            print("blocked", t, mode, flush=True)
    save("dispatch.csv", checks)

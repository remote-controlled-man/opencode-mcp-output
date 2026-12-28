"""Local stream probe. No external connection, credentials or model."""

import json
import socket
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .adaptive_table import require, save
from .continuation import LIMIT, Receiver, Window
from .delivery import Authority, BoundOwner, GrantSource
from .demand import wire
from .inline_capture import CASES, fixture

MODES = ("clean", "lost", "foreign", "replace", "disconnect", "revoke", "detached")


def line(stream):
    raw = stream.readline()
    if not raw.endswith(b"\n"):
        raise EOFError
    return raw[:-1].decode()


def peer(sock, mode):
    with sock.makefile("rb") as stream:
        reader = Receiver(line(stream))
        sock.sendall((reader.ack() + "\n").encode())
        tags = [
            x["call_id"]
            for x in reader.packet["input"]
            if x["type"] == "function_call_output" and x["call_id"] in reader.remaining
        ]
        for step, tag in enumerate(tags[:LIMIT], 1):
            frame = "other" if mode == "foreign" and step == 2 else reader.ident
            request = wire({"frame": frame, "step": step, "get": tag})
            sock.sendall((request + "\n").encode())
            if step == 2 and mode == "lost":
                sock.sendall(
                    (wire({"frame": frame, "status": "restart"}) + "\n").encode()
                )
                received = reader.originals.copy()
                del reader
                return received, json.loads(line(stream))
            try:
                message = line(stream)
            except EOFError:
                break
            ack = reader.accept(message)
            sock.sendall((ack + "\n").encode())
        return reader.originals, None


def probe(raw, packet, ids, grant, mode):
    require(mode in MODES and len(ids) >= 2)
    issuer = Authority([grant])
    pinned = Authority([grant]) if mode == "detached" else issuer
    source = GrantSource(pinned)
    owner = BoundOwner(pinned, source)
    w = Window(owner, raw, ids)
    ticket = owner.lease()
    blocked = sent = 0
    with ThreadPoolExecutor(max_workers=1) as pool:
        host, client = socket.socketpair()
        with host, client, host.makefile("rb") as stream:
            host.settimeout(5)
            client.settimeout(5)

            def send(text):
                nonlocal sent
                data = (text + "\n").encode()
                host.sendall(data)
                sent += len(data)

            remote = pool.submit(peer, client, mode)
            w.start(ticket, packet, send)
            for step in range(min(len(ids), LIMIT) + 1):
                require(json.loads(line(stream)) == {"frame": w.ident, "ack": step})
                if step == min(len(ids), LIMIT):
                    break
                request = line(stream)
                if step == 1:
                    if mode in ("revoke", "detached"):
                        issuer.revoke()
                    if mode in ("replace", "disconnect"):
                        source.replace(
                            Authority([grant]) if mode == "replace" else None
                        )
                    if mode == "lost":
                        require(
                            line(stream)
                            == wire({"frame": w.ident, "status": "restart"})
                        )
                        w.restart(ticket, send)
                        break
                try:
                    w.append(ticket, request, send)
                except PermissionError:
                    blocked = 1
                    if mode != "foreign":
                        try:
                            w.restart(ticket, send)
                        except PermissionError:
                            pass
                        else:
                            raise AssertionError("unauthorized restart")
                    break
            host.shutdown(socket.SHUT_WR)
            received, restored = remote.result(timeout=5)
            owner.revoke()
    if mode == "lost":
        require(restored == raw)
    else:
        originals = {
            x["call_id"]: x["output"]
            for x in raw["input"]
            if x["type"] == "function_call_output"
        }
        require(all(v == originals[k] for k, v in received.items()))
    denied = mode in ("foreign", "replace", "disconnect", "revoke")
    require(blocked == int(denied))
    require(len(received) == (1 if denied or mode == "lost" else min(LIMIT, len(ids))))
    return {
        "mode": mode,
        "received": len(received),
        "blocked": blocked,
        "fallback": int(restored is not None),
        "stale": len(received) - 1 if mode == "detached" else 0,
        "sent_bytes": sent,
    }


def main():
    out = Path("audit")
    rows = []
    for case in CASES:
        for t in (1, 2, 3):
            raw, packet, ids = json.loads((out / f"{case}-{t}-stream.json").read_text())
            grant = fixture(Path(f"source_clear-{case}-{t}"), case == "web_long")
            for mode in MODES:
                rows.append(
                    dict(case=case, trial=t, **probe(raw, packet, ids, grant, mode))
                )
    save(out / "channel.csv", rows)


if __name__ == "__main__":
    main()

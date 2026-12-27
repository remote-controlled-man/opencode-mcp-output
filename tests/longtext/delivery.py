"""Local-only owner. One immutable grant per isolated OpenCode invocation."""

import http.client
import http.server
import multiprocessing
import secrets
import threading
from contextlib import contextmanager
from time import perf_counter_ns

from tests.driver import parse


class Authority:
    """One grant lifetime shared with its issuer. Regrant requires a new instance."""

    def __init__(self, grants):
        ctx = multiprocessing.get_context("spawn")
        self.grants = frozenset((g["name"], g["args"]) for g in grants)
        self._lock = ctx.Lock()
        self._valid = ctx.RawValue("b", 1)

    def revoke(self):
        with self._lock:
            self._valid.value = 0

    @contextmanager
    def hold(self):
        if not self._lock.acquire(timeout=1):
            raise PermissionError("authority unavailable")
        try:
            if self._valid.value != 1:
                raise PermissionError("expired grant")
            yield
        finally:
            self._lock.release()


class Owner:
    def __init__(self, authority):
        if not isinstance(authority, Authority):
            raise PermissionError("live authority required")
        self.authority = authority
        self.grants = authority.grants
        self.ticket = secrets.token_hex(24)
        self.lock = threading.Lock()
        self.revoked = False
        self.sent = []
        self.rejected = 0
        self.aux = []
        self.before = None

    def revoke(self):
        with self.lock:
            self.revoked = True

    def _hold(self):
        return self.authority.hold()

    def permits(self, ticket, body):
        try:
            with self.lock, self._hold():
                return self._valid_packet(ticket, body)
        except PermissionError:
            return False

    def _valid_packet(self, ticket, body):
        if (
            not isinstance(ticket, str)
            or ticket != self.ticket
            or self.revoked
            or not self.grants
        ):
            return False
        items = body.get("input") if isinstance(body, dict) else None
        if not isinstance(items, list):
            return False
        seen = set()
        pending = None
        for part in items:
            if not isinstance(part, dict):
                return False
            kind = part.get("type")
            cid = part.get("call_id")
            if pending:
                if (
                    kind != "function_call_output"
                    or cid != pending
                    or not isinstance(part.get("output"), str)
                ):
                    return False
                pending = None
            elif kind == "function_call":
                if not isinstance(cid, str) or not cid or cid in seen:
                    return False
                name, args = part.get("name"), part.get("arguments")
                if (
                    not isinstance(name, str)
                    or not isinstance(args, str)
                    or (name, args) not in self.grants
                ):
                    return False
                seen.add(cid)
                pending = cid
            elif kind != "message":
                return False
        return pending is None

    def write(self, ticket, body, send):
        with self.lock, self._hold():
            if not self._valid_packet(ticket, body):
                raise PermissionError("revoked or outside the local grant")
            send()


class GrantSource:
    """Sender-local binding. Replacement waits for writes and retires old grants."""

    def __init__(self, issuer=None):
        self._lock = threading.Lock()
        self._issuer = issuer

    def replace(self, issuer):
        with self._lock:
            if self._issuer is issuer:
                return
            if self._issuer is not None:
                self._issuer.revoke()
            self._issuer = issuer

    @contextmanager
    def hold(self, pinned):
        if not self._lock.acquire(timeout=1):
            raise PermissionError("binding unavailable")
        try:
            if self._issuer is not pinned:
                raise PermissionError("authority unavailable or replaced")
            with pinned.hold():
                yield
        finally:
            self._lock.release()


class BoundOwner(Owner):
    """Only a trusted host supplies the grant source, never the packet."""

    def __init__(self, authority, source=None):
        super().__init__(authority)
        self._source = source

    def _hold(self):
        if not isinstance(self._source, GrantSource):
            raise PermissionError("no authoritative binding")
        return self._source.hold(self.authority)

    def lease(self):
        if not self.permits(self.ticket, {"input": []}):
            raise PermissionError("sharing unavailable")
        return self.ticket


@contextmanager
def relay(owner, target_port):
    """Client -> owner -> independent loopback receiver. Never forward headers or redirect."""

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            self.connection.settimeout(5)
            if self.path != "/v1/responses" or self.headers.get("Transfer-Encoding"):
                self.send_error(400)
                return
            ticket = self.headers.get("X-Lab-Lease")
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 8388608:
                    raise ValueError
                raw = self.rfile.read(size)
                if len(raw) != size:
                    raise ValueError
                begin = perf_counter_ns()
                packet = parse(raw.decode())
            except (ValueError, TimeoutError):
                self.send_error(400)
                return
            upstream = http.client.HTTPConnection("127.0.0.1", target_port, timeout=5)
            try:
                if owner.before:
                    owner.before()
                owner.write(
                    ticket,
                    packet,
                    lambda: upstream.request(
                        "POST",
                        "/v1/responses",
                        raw,
                        {"Content-Type": "application/json"},
                    ),
                )
                elapsed = perf_counter_ns() - begin
                owner.sent.append((packet, size, elapsed))
                response = upstream.getresponse()
                data = response.read()
            except PermissionError:
                kind = self.headers.get("X-Lab-Aux")
                if (
                    ticket is None
                    and kind
                    and isinstance(packet, dict)
                    and "tools" not in packet
                ):
                    owner.aux.append((kind, size, packet))
                else:
                    owner.rejected += 1
                self.send_error(403)
                return
            except (OSError, http.client.HTTPException):
                self.send_error(502)
                return
            finally:
                upstream.close()
            self.send_response(response.status)
            self.send_header("Content-Type", response.getheader("Content-Type"))
            self.send_header("Content-Length", str(len(data)))
            control = response.getheader("X-Lab-Restore")
            if control:
                self.send_header("X-Lab-Restore", control)
            self.end_headers()
            self.wfile.write(data)

    with http.server.HTTPServer(("127.0.0.1", 0), Handler) as server:
        worker = threading.Thread(
            target=server.serve_forever, args=(0.02,), daemon=True
        )
        worker.start()
        try:
            yield server.server_port
        finally:
            owner.revoke()
            server.shutdown()
            worker.join()

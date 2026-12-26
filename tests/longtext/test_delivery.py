import threading
import unittest

from .delivery import Authority, Owner


class DeliveryTests(unittest.TestCase):
    def test_revoked_or_foreign_ticket_never_writes(self):
        owner = Owner(Authority([{"name": "read", "args": "{}"}]))
        self.assertTrue(owner.permits(owner.ticket, {"input": []}))
        other = Owner(Authority([{"name": "read", "args": "{}"}]))
        self.assertFalse(owner.permits(other.ticket, {"input": []}))
        writes = []
        owner.revoke()
        with self.assertRaises(PermissionError):
            owner.write(owner.ticket, {"input": []}, lambda: writes.append(1))
        self.assertEqual(writes, [])

    def test_history_is_bound_to_the_allowed_tool_and_arguments(self):
        owner = Owner(Authority([{"name": "read", "args": "{}"}]))
        call = {
            "type": "function_call",
            "call_id": "x",
            "name": "read",
            "arguments": "{}",
        }
        reply = {"type": "function_call_output", "call_id": "x", "output": "abc"}
        for data in [
            [reply],
            [dict(call, arguments='{"path":"B"}'), reply],
            [dict(call, name="foreign"), reply],
            [call, dict(reply, call_id="y")],
            [call, reply, call, reply],
        ]:
            self.assertFalse(owner.permits(owner.ticket, {"input": data}))
        self.assertTrue(owner.permits(owner.ticket, {"input": [call, reply]}))

    def test_revoke_waits_for_an_inflight_write_then_rejects_the_next(self):
        owner = Owner(Authority([{"name": "read", "args": "{}"}]))
        entered = threading.Event()
        done = threading.Event()

        def revoke():
            entered.set()
            owner.revoke()
            done.set()

        thread = threading.Thread(target=revoke)

        def write():
            thread.start()
            self.assertTrue(entered.wait(3))
            self.assertFalse(done.wait(0.02))

        owner.write(owner.ticket, {"input": []}, write)
        thread.join(3)
        self.assertTrue(done.is_set())
        self.assertFalse(owner.permits(owner.ticket, {"input": []}))

    def test_listener_requires_bound_grant(self):
        import http.client

        from .delivery import relay

        owner = Owner(Authority([{"name": "read", "args": "{}"}]))
        with relay(owner, 1) as port:
            c = http.client.HTTPConnection("127.0.0.1", port, timeout=4)
            c.request("POST", "/v1/responses", b'{"input":[]}')
            self.assertEqual(c.getresponse().status, 403)
            c.close()

    def test_independent_authority_revokes_all_issued_tickets(self):
        grants = [{"name": "read", "args": "{}"}]
        issuer = Authority(grants)
        older, newer = Owner(issuer), Owner(issuer)
        sent = []
        older.write(older.ticket, {"input": []}, lambda: sent.append(1))
        issuer.revoke()
        for instance in (older, newer, Owner(issuer)):
            with self.assertRaises(PermissionError):
                instance.write(instance.ticket, {"input": []}, lambda: sent.append(2))
        fresh = Owner(Authority(grants))
        with self.assertRaises(PermissionError):
            fresh.write(older.ticket, {"input": []}, lambda: sent.append(3))
        self.assertEqual(sent, [1])

    def test_silent_issuer_change_stops_the_relay_without_ticket_notification(self):
        from .owner_probe import race

        result = race(1, "silent")
        self.assertEqual(
            (result["received"], result["denied"], result["stale"]), (0, 1, 0)
        )

    def test_an_unbound_or_busy_authority_cannot_send(self):
        with self.assertRaises(PermissionError):
            Owner(None)
        grant = Authority([{"name": "read", "args": "{}"}])
        owner = Owner(grant)
        with grant.hold(), self.assertRaises(PermissionError):
            owner.write(
                owner.ticket, {"input": []}, lambda: self.fail("unguarded send")
            )

    def test_cross_process_revocation_waits_for_write_and_isolates_sessions(self):
        import multiprocessing

        ctx = multiprocessing.get_context("spawn")
        grants = [{"name": "read", "args": "{}"}]
        issuer = Authority(grants)
        owner, other = Owner(issuer), Owner(Authority(grants))
        started, done = ctx.Event(), ctx.Event()
        task = ctx.Process(target=external_change, args=(issuer, started, done))
        sent = []

        def writing():
            task.start()
            self.assertTrue(started.wait(5))
            self.assertFalse(done.wait(0.05))
            sent.append(1)

        owner.write(owner.ticket, {"input": []}, writing)
        task.join(5)
        self.assertEqual(task.exitcode, 0)
        task.close()
        self.assertTrue(done.is_set())
        with self.assertRaises(PermissionError):
            owner.write(owner.ticket, {"input": []}, lambda: sent.append(2))
        other.write(other.ticket, {"input": []}, lambda: sent.append(3))
        self.assertEqual(sent, [1, 3])

    def test_bound_and_detached_revocation_against_a_cleared_task(self):
        from .owner_probe import race

        grant = {"name": "read", "args": "{}"}
        task = {
            "input": [
                {"type": "message", "role": "user", "content": "fields@2 = -"},
                {
                    "type": "message",
                    "role": "user",
                    "content": "history=none\nCurrent ID.",
                },
            ]
        }
        for mode, received in [("clean", 1), ("silent", 0), ("detached", 1)]:
            row = race(1, mode, packet=task, permission=grant)
            self.assertEqual(row["received"], received)


def external_change(issuer, started, done):
    started.set()
    issuer.revoke()
    done.set()

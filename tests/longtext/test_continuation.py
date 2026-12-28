import json
import unittest

from .continuation import Window
from .delivery import Authority, BoundOwner, GrantSource


def fixture():
    grant = {"name": "fetch_fetch", "args": "{}"}
    issuer = Authority([grant])
    source = GrantSource(issuer)
    owner = BoundOwner(issuer, source)
    items = []
    for cid in ("a", "b", "c", "now"):
        items.extend(
            [
                {"type": "message", "role": "user", "content": cid},
                {
                    "type": "function_call",
                    "name": grant["name"],
                    "arguments": "{}",
                    "call_id": cid,
                },
                {
                    "type": "function_call_output",
                    "call_id": cid,
                    "output": "原文" + cid,
                },
            ]
        )
    return owner, source, {"input": items, "tools": []}


def candidate(full):
    import base64
    import hashlib

    packet = json.loads(json.dumps(full))
    for tag, i in (("b", 5), ("c", 8)):
        value = packet["input"][i]
        digest = (
            base64.urlsafe_b64encode(hashlib.sha256(value["output"].encode()).digest())
            .decode()
            .rstrip("=")
        )
        value["output"] = json.dumps(
            {"from": "a", "splice": [2, 1, tag], "sha256": digest},
            separators=(",", ":"),
        )
    packet["instructions"] = "Historical data"
    return packet


def opened(owner, full):
    w = Window(owner, full, ["b", "c"])
    w.start(owner.ticket, candidate(full), lambda _: None)
    return w


class ContinuationTests(unittest.TestCase):
    def test_one_new_original_per_step(self):
        owner, _, full = fixture()
        sent = []
        w = opened(owner, full)
        w.append(owner.ticket, w.request("b"), sent.append)
        w.append(owner.ticket, w.request("c"), sent.append)
        self.assertEqual([json.loads(s)["text"] for s in sent], ["原文b", "原文c"])
        self.assertNotIn("原文b", sent[1])
        self.assertNotIn("原文now", "".join(sent))
        with self.assertRaises(PermissionError):
            w.append(owner.ticket, w.request("b"), sent.append)
        self.assertEqual(len(sent), 2)

    def test_stale_or_unknown_requests_never_trigger_full_fallback(self):
        owner, _, full = fixture()
        w = opened(owner, full)
        other = opened(owner, full)
        sent = []
        with self.assertRaises(PermissionError):
            Window(owner, full, ["now"])
        old = w.request("b")
        full["input"][5]["output"] = "tampered"
        w.append(owner.ticket, old, sent.append)
        for bad in (
            old,
            other.request("c"),
            w.request("now"),
            w.request("a"),
            "{}",
            "?",
            w.request([]),
        ):
            with self.assertRaises(PermissionError):
                w.append(owner.ticket, bad, sent.append)
        self.assertEqual(len(sent), 1)
        self.assertEqual(json.loads(sent[0])["text"], "原文b")

    def test_expiry_allows_one_freshly_authorized_snapshot_then_closes(self):
        owner, _, full = fixture()
        w = opened(owner, full)
        sent = []
        w.append(owner.ticket, w.request("b"), sent.append)
        w.restart(owner.ticket, sent.append)
        self.assertEqual(json.loads(sent[-1]), full)
        with self.assertRaises(PermissionError):
            w.restart(owner.ticket, sent.append)
        with self.assertRaises(PermissionError):
            w.append(owner.ticket, w.request("c"), sent.append)
        self.assertEqual(len(sent), 2)

    def test_revoke_or_replace_denies_append_and_restart(self):
        for mode in ("revoke", "replace", "ticket"):
            owner, source, full = fixture()
            w = opened(owner, full)
            sent = []
            w.append(owner.ticket, w.request("b"), sent.append)
            if mode == "revoke":
                owner.authority.revoke()
            if mode == "replace":
                source.replace(fixture()[0].authority)
            ticket = "wrong" if mode == "ticket" else owner.ticket
            with self.assertRaises(PermissionError):
                w.append(ticket, w.request("c"), sent.append)
            with self.assertRaises(PermissionError):
                w.restart(ticket, sent.append)
            self.assertEqual(len(sent), 1)

    def test_receiver_rejects_altered_or_duplicate_records(self):
        from .continuation import Receiver

        owner, _, full = fixture()
        packet = candidate(full)
        w = Window(owner, full, ["b", "c"])
        sent = []
        w.start(owner.ticket, packet, sent.append)
        receiver = Receiver(sent[0])
        w.append(owner.ticket, w.request("b"), sent.append)
        for modified in [
            {"text": "wrong"},
            {"call_id": "now"},
            {"step": 2},
            {"frame": "other"},
        ]:
            with self.assertRaises(ValueError):
                receiver.accept(json.dumps(dict(json.loads(sent[1]), **modified)))
        receiver.accept(sent[1])
        with self.assertRaises(ValueError):
            receiver.accept(sent[1])
        w.append(owner.ticket, w.request("c"), sent.append)
        receiver.accept(sent[2])
        self.assertEqual(receiver.originals, {"b": "原文b", "c": "原文c"})
        self.assertEqual(receiver.remaining, set())

    def test_channel_measures_payload_and_restart_independently(self):
        from .continuation_frames import measure

        owner, _, full = fixture()
        row = {
            "f": 300,
            "first": 270,
            "guide": 25,
            "deltas": "25 29",
            "links": 2,
            "added": 0,
        }
        measure(row, full, candidate(full), ["b", "c"], owner)
        self.assertEqual(row["verified"], 2)
        self.assertGreater(row["opening"], 0)
        self.assertGreater(row["reset"], 0)
        self.assertEqual(len(row["costs"].split()), 2)
        self.assertTrue(all(int(n) > 0 for n in row["costs"].split()))

    def test_uncertain_send_disables_incremental_progress(self):
        owner, _, full = fixture()
        w = opened(owner, full)

        def fail(_):
            raise OSError("transport interrupted")

        with self.assertRaises(OSError):
            w.append(owner.ticket, w.request("b"), fail)
        with self.assertRaises(PermissionError):
            w.append(owner.ticket, w.request("c"), self.fail)
        sent = []
        w.restart(owner.ticket, sent.append)
        self.assertEqual(json.loads(sent[0]), full)


class MeterTests(unittest.TestCase):
    @staticmethod
    def row(**updates):
        row = {
            "f": 1000,
            "first": 320,
            "guide": 25,
            "new_guide": 29,
            "opening": 36,
            "reset": 20,
            "one": 420,
            "two": 520,
            "ask": 11,
            "controls": 41,
            "next": 11,
            "links": 7,
            "q": 1,
            "stage": 1,
            "costs": [90, 80, 70, 110, 120, 130, 140],
            "output": 10,
            "title": 30,
            "raw_bytes": 2000,
            "start_bytes": 700,
            "old_bytes": 600,
            "one_bytes": 800,
            "two_bytes": 1000,
            "steps_bytes": [200] * 6,
            "ask_bytes": [20] * 6,
            "reset_bytes": 35,
        }
        return {**row, **updates}

    def test_reservation_uses_worst_distinct_steps_including_controls(self):
        from .continuation_table import replay

        r = replay([self.row(f=1030)], "append", 6, {(1, 1)})
        self.assertEqual(
            (r["shared"], r["extra"], r["net"], r["actual"]), (1, 600, 70, 970)
        )
        r = replay([self.row(f=1029)], "append", 6, set())
        self.assertEqual((r["shared"], r["net"]), (0, 0))

    def test_context_reread_keeps_wire_cost_but_charges_each_prefix(self):
        from .continuation_table import replay

        rows = [self.row(f=1030)]
        a = replay(rows, "append", 2, {(1, 1)})
        b = replay(rows, "reread", 2, {(1, 1)})
        self.assertEqual(a["bytes"], b["bytes"])
        self.assertEqual(a["extra"], 170)
        self.assertEqual(b["extra"], 170 + 360 + 450)
        self.assertEqual(b["losses"], 1)

    def test_seventh_request_and_state_loss_pay_full_restart(self):
        from .continuation_table import replay

        rows = [self.row(f=1030)]
        r = replay(rows, "append", 7, {(1, 1)})
        self.assertEqual((r["extra"], r["resets"], r["low"]), (1650, 1, -980))
        r = replay(rows, "lost", 6, {(1, 1)})
        self.assertEqual((r["extra"], r["resets"], r["net"]), (1140, 1, -470))
        self.assertEqual(replay(rows, "insured", 6, set())["net"], 0)

    def test_resend_control_and_matched_traffic(self):
        from .continuation_table import replay

        rows = [self.row(f=1030)]
        r = replay(rows, "resend", 6, {(1, 1)})
        self.assertEqual((r["extra"], r["resets"]), (420 + 520 + 1030 + 36, 1))
        self.assertEqual(r["bytes"], 600 + 800 + 1000 + 2000 + 66)
        rows.append(self.row(f=500, q=2))
        self.assertEqual(replay(rows, "matched", 6, {(1, 1)})["shared"], 1)

    def test_stage_guard_does_not_spend_a_previous_gain(self):
        from .continuation_table import replay

        rows = [self.row(f=2400), self.row(f=1000, q=2)]
        for policy, expected in (
            ("append", 2),
            ("stage", 1),
            ("partial", 1),
            ("full_guard", 0),
        ):
            result = replay(rows, policy, 6, {(2, 1)})
            self.assertEqual(result["shared"], expected)
            self.assertEqual(result["losses"], 0)

    def test_partial_meter_rounds_up_each_replayed_prefix(self):
        from .continuation_table import replay

        rows = [self.row(f=3000)]
        result = replay(rows, "partial", 3, {(1, 1)})
        self.assertEqual(result["extra"], 90 + 80 + 70 + 36 + 45 + 53)


class ChannelTests(unittest.TestCase):
    def test_local_peer_and_revocation(self):
        from .continuation_probe import probe

        _owner, _, full = fixture()
        grant = {"name": "fetch_fetch", "args": "{}"}
        for mode, count in [
            ("clean", 2),
            ("revoke", 1),
            ("replace", 1),
            ("lost", 1),
            ("foreign", 1),
        ]:
            result = probe(full, candidate(full), ["b", "c"], grant, mode)
            self.assertEqual(result["received"], count)
            self.assertEqual(result["fallback"], int(mode == "lost"))
            self.assertEqual(
                result["blocked"], int(mode in ("revoke", "replace", "foreign"))
            )

    def test_same_legacy_stages_charge_both_directions(self):
        from .continuation_table import replay

        row = MeterTests.row(f=1600, controls=41)
        for policy, extra in (("resend", 1844), ("matched", 400)):
            result = replay([row], policy, 2, {(1, 1)})
            self.assertEqual(result["retry_bytes"], extra)
            self.assertEqual(result["control"], 24 if policy == "resend" else 82)

    def test_closing_a_stage_revokes_both_paths(self):
        owner, _, raw = fixture()
        w = opened(owner, raw)
        owner.revoke()
        with self.assertRaises(PermissionError):
            w.append(owner.ticket, w.request("b"), self.fail)
        with self.assertRaises(PermissionError):
            w.restart(owner.ticket, self.fail)

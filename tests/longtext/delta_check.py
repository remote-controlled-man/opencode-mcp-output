"""Independent verifier for test-only OpenCode history deltas."""

import base64
import hashlib
import json
import math
from time import perf_counter_ns

from .adaptive_table import require


def decode(original, patch):
    require(isinstance(original, str) and isinstance(patch, dict))
    if "splice" in patch:
        require(set(patch) == {"from", "sha256", "splice"})
        start, count, text = patch["splice"]
        require(type(start) is int and type(count) is int and isinstance(text, str))
        require(0 <= start <= len(original) and 0 <= count <= len(original) - start)
        result = original[:start] + text + original[start + count :]
    else:
        from .native_share import reconstruct

        require(set(patch) - {"rows"} == {"from", "sha256", "key_order", "box"})
        obj = json.loads(original)
        lines = obj["lines"]
        if "rows" in patch:
            from copy import deepcopy

            rows = patch["rows"]
            require(isinstance(rows, list) and 0 < len(rows) <= 256)
            require(len(patch["box"]) == 4 and bool(lines))
            result_lines = []
            for ref in rows:
                if isinstance(ref, str):
                    result_lines.append(dict(deepcopy(lines[0]), text=ref))
                else:
                    require(type(ref) is int and 0 <= ref < len(lines))
                    result_lines.append(deepcopy(lines[ref]))
            obj["lines"] = lines = result_lines
            obj["line_count"] = len(lines)
            obj["full_text"] = "\n".join(row["text"] for row in lines)
        for key, values in patch["box"].items():
            require(key in ("width", "height", "min_x", "min_y"))
            series = values if isinstance(values, list) else [values] * len(lines)
            for line, x in zip(lines, series, strict=True):
                require(
                    type(x) in (int, float) and math.isfinite(x) and key in line["bbox"]
                )
                line["bbox"][key] = x
        result = reconstruct(
            json.dumps(obj),
            {
                "same_json_from": patch["from"],
                "indent": 2,
                "key_order": patch["key_order"],
            },
        )
    digest = (
        base64.urlsafe_b64encode(hashlib.sha256(result.encode()).digest())
        .decode()
        .rstrip("=")
    )
    require(patch["sha256"] == digest)
    return result


def anchor(bases, tag, identity):
    require(tag in bases and bases[tag][:2] == identity)
    return bases[tag][2]


def unpack(bases, tag, identity, value, times):
    """Receive one authorized historical result, with only the current wire frame.

    The synthetic tools reserve these compact envelopes. Arbitrary MCP servers
    would need an unambiguous host-owned discriminator before deployment.
    """
    from .native_share import reconstruct

    start = perf_counter_ns()
    if value.startswith(('{"from":', '{"identical_text_from":', '{"same_json_from":')):
        patch = json.loads(value)
        if "from" in patch:
            original = anchor(bases, patch["from"], identity)
            result = decode(original, patch)
            kind = "box" if "box" in patch else "splice"
            times.append((kind, perf_counter_ns() - start))
            return result, kind
        if "identical_text_from" in patch:
            require(set(patch) == {"identical_text_from"})
            return anchor(bases, patch["identical_text_from"], identity), "alias"
        return reconstruct(
            anchor(bases, patch["same_json_from"], identity), patch
        ), "alias"
    require(tag not in bases)
    bases[tag] = (*identity, value)
    return value, "original"


def inspect(raw, pair, sent, times):
    """Oracle values are checked against recovered bytes and never used to decode."""
    ids = pair["ids"]
    old = pair["legacy"]
    require(len(ids) == len(set(ids)))
    require(
        {**sent, "input": old["input"], "instructions": old.get("instructions")}
        == {**old, "instructions": old.get("instructions")}
    )
    require(not old.get("instructions") and bool(sent.get("instructions")) == bool(ids))
    cutoff = max(i for i, x in enumerate(sent["input"]) if x.get("role") == "user")
    bases = {}
    changed = []
    removed = aliases = eligible = 0
    for i, (oracle, guarded, current) in enumerate(
        zip(raw["input"], old["input"], sent["input"], strict=True)
    ):
        if current.get("type") != "function_call_output":
            require(current == guarded == oracle)
            continue
        call = sent["input"][i - 1]
        identity = (call["name"], call["arguments"])
        tag = current["call_id"]
        require(
            tag == call["call_id"] and {**current, "output": oracle["output"]} == oracle
        )
        value = current["output"]
        if "Snapshot unavailable" in (value, guarded["output"]):
            require(current == guarded and tag not in ids)
            removed += 1
            continue
        target = oracle["output"]
        if i >= cutoff:
            require(current == oracle and tag not in ids)
            continue
        eligible += 1
        result, kind = unpack(bases, tag, identity, value, times)
        if kind == "alias":
            aliases += 1
        elif kind != "original":
            changed.append(tag)
        require(result.encode() == target.encode())
    require(changed == ids)
    return len(ids), aliases, removed, eligible

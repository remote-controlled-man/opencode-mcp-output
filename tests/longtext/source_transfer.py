"""Archived sessions used a single fixed resource and ordinary options."""

import sys

from .adaptive_table import read, require, save
from .scope_transfer import evidence as scan
from .source_table import simulate
from .split_table import simulate as split


def evidence(blocks):
    return scan(blocks, extended=True)


def transfer(src, dest):
    rows = read(src)
    require(len(rows) == 960 and all(r["detail"] == "0" for r in rows))
    sessions = [rows[k : k + 16] for k in range(0, len(rows), 16)]
    flags = evidence([[r["prompt"] for r in rs] for rs in sessions])
    results = []
    for rs, signal in zip(sessions, flags, strict=True):
        require(len({(r["arm"], r["trial"], r["case"]) for r in rs}) == 1)
        for q, (r, (simple, held, fmt, rule)) in enumerate(
            zip(rs, signal, strict=True), 1
        ):
            require(int(r["q"]) == q)
            for i in ("1", "2"):
                for key, val in (
                    ("taskOK", simple),
                    ("simple", simple),
                    ("standing", held),
                    ("format", fmt),
                    ("contract", rule),
                    ("argsOK", i == "2" or q > 1),
                ):
                    r[key + i] = int(val)
                r["source" + i] = "stable" if i == "1" and q >= 4 else "unknown"
        old = simulate(rs, "scope")
        original = split(rs, "split") if rs[0]["arm"].startswith("split_") else old
        for r, baseline, before, after in zip(
            rs, original, old, simulate(rs, "source"), strict=True
        ):
            require(
                baseline["pair"] == r["pair"]
                and baseline["net"] == int(r["full"]) - int(r["actual"])
            )
            out = {
                key: r[key]
                for key in (
                    "arm",
                    "case",
                    "trial",
                    "q",
                    "group",
                    "full",
                    "format1",
                    "contract1",
                )
            }
            for label, decision in (
                ("original", baseline),
                ("scope", before),
                ("source", after),
            ):
                for k in ("pair", "net", "replays", "extra"):
                    out[label + "_" + k] = decision[k]
            results.append(out)
    save(dest, results)


if __name__ == "__main__":
    transfer(sys.argv[1], sys.argv[2])

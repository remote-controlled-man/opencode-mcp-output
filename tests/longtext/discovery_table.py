"""Rebuild the tool discovery tables from local counts without any model or MCP client."""

import csv
from pathlib import Path

DEFAULT = Path(__file__).resolve().parents[2] / "evidence/discovery.csv"


def totals(rows):
    base = indexed = extra = 0
    for r in rows:
        calls, inputs, outputs = (int(r[k]) for k in ("loads", "load_input", "load_output"))
        if calls < 0 or inputs < calls or outputs < calls or (not calls and (inputs or outputs)):
            raise ValueError("Missing or unexpected loader tokens")
        base += int(r["full_input"]) + int(r["common_output"])
        indexed += int(r["indexed_input"]) + int(r["common_output"])
        extra += inputs + outputs + int(r["history_delta"])
    return base, indexed, extra, indexed + extra


def validate(rows):
    expected = set()
    for n in ("1", "2", "3"):
        order = ["read-zh", "pdf-depot"] if n == "2" else ["pdf-depot", "read-zh"]
        for mode, targets in [("switch", order * 2), ("refresh", ["pdf-depot"] * 2)]:
            for i, name in enumerate(targets):
                stages = ["discover"] if mode == "switch" else []
                if name == "pdf-depot":
                    stages.append("read")
                for stage in stages + ["answer"]:
                    expected.add((n, mode, str(i+1), name, "new" if i >= len(targets)//2 else "old", stage))
    matched = {}
    for row in rows:
        key = tuple(row[k] for k in ("round", "mode", "turn", "source", "version", "stage"))
        spec = (row["encoder"], row["scope"], row["wrong"])
        options = matched.setdefault(key, {})
        if spec in options:
            raise ValueError("Duplicate measurement")
        options[spec] = (row["full_input"], row["common_output"])
        cold = row["stage"] == "discover" and row["version"] == "old"
        if int(row["loads"]) != (1 + int(row["wrong"]) if cold else 0):
            raise ValueError("Unexpected load count")
    if set(matched) != expected:
        raise ValueError("Missing or unexpected step")
    for key, options in matched.items():
        mistakes = ("0", "1") if key[1] == "switch" else ("0",)
        for enc in ("o200k_base", "cl100k_base"):
            control = options.get((enc, "mcp", "0"))
            if not control or any(options.get((enc, scope, miss)) != control
                                  for scope in ("mcp", "functions") for miss in mistakes):
                raise ValueError("Unpaired baselines")
        if len(options) != 4 * len(mistakes):
            raise ValueError("Unexpected strategy")
    totals(rows)


def report(rows):
    validate(rows)
    print("# Local discovery counts\n")
    print("[Design and limitations](discovery.md) · [Counts](../evidence/discovery.csv)\n")
    print("Each row compares identical scripted work. Indexed includes the selected schemas and common "
          "outputs. Extra includes loader inputs and outputs plus repeated load history.\n")
    for enc in ("o200k_base", "cl100k_base"):
        if enc == "cl100k_base":
            print()
        print(f"## {enc}\n")
        print("| Scope | Slice | Base steps | Loads | Full | Indexed | Extra | Net tokens | Saved |")
        print("| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
        for scope in ("mcp", "functions"):
            selected = [r for r in rows if r["encoder"] == enc and r["scope"] == scope]
            main = [r for r in selected if r["wrong"] == "0"]
            switch = [r for r in main if r["mode"] == "switch"]
            first = [r for r in switch if r["version"] == "old"]
            groups = [("All", main), ("Switch", switch), ("Pinned", [r for r in main if r["mode"] == "refresh"]),
                      ("First PDF", [r for r in first if r["source"] == "pdf-depot"]),
                      ("First text", [r for r in first if r["source"] == "read-zh"]),
                      ("Revisit", [r for r in switch if r["version"] == "new"]),
                      ("Switch with corrections", [r for r in selected if r["wrong"] == "1"])]
            groups.extend((f"Round {n}", [r for r in main if r["round"] == n]) for n in ("1", "2", "3"))
            for label, group in groups:
                base, indexed, extra, net = totals(group)
                loads = sum(int(r["loads"]) for r in group)
                print(f"| {scope} | {label} | {len(group)} | {loads} | {base:,} | {indexed:,} | "
                      f"{extra:,} | {net:,} | {1-net/base:.2%} |")


if __name__ == "__main__":
    with DEFAULT.open() as source:
        report(list(csv.DictReader(source)))

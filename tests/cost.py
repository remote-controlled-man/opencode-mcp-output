"""Count text tokens in the paired, synthetic Responses tool outputs."""

import json
from pathlib import Path

from .dedup import digest, expected
from .driver import parse


def leaves(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, (list, dict)):
        for item in (value.values() if isinstance(value, dict) else value):
            yield from leaves(item)


def measure(fields, count):
    repeated = set()
    for text in fields:
        try:
            data = parse(text)
        except json.JSONDecodeError:
            continue
        if isinstance(data, (dict, list)):
            repeated.update(leaves(data))
    sizes = [(text, count(text)) for text in fields]
    return sum(size for _, size in sizes), sum(size for text, size in sizes if text in repeated)


def blocks(output):
    if isinstance(output, str):
        return [output], []
    text = [p["text"] for p in output if p["type"] == "input_text"]
    images = [p["image_url"] for p in output if p["type"] == "input_image"]
    if len(text) + len(images) != len(output):
        raise ValueError("Unexpected block")
    return text, images


def compare(rows, count):
    groups = {}
    for row in rows:
        key = row["case"], row["mode"]
        pair = groups.setdefault(key, {})
        enabled = row["plugin"]
        if type(enabled) is not bool or enabled in pair or row["status"] != "observed" or row["client_exit"] != 0:
            raise ValueError(f"Invalid observation for {key}")
        if row["call"]["call_id"] != row["output"]["call_id"]:
            raise ValueError(f"Unmatched output for {key}")
        pair[enabled] = row
    results = []
    for key, pair in sorted(groups.items()):
        if len(pair) != 2:
            raise ValueError(f"Missing observation for {key}")
        context, sizes = [], []
        for enabled in (False, True):
            row = pair[enabled]
            text, images = blocks(row["output"]["output"])
            replies = sorted(json.dumps(r, sort_keys=True) for r in row["replies"])
            context.append((row["client"], row["model"], row["call"], replies, images))
            sizes.append(measure(text, count))
        if context[0] != context[1]:
            raise ValueError(f"Unpaired inputs, replies or images for {key}")
        (before, old_repeats), (after, new_repeats) = sizes
        results.append((*key, before, after, after - before, new_repeats - old_repeats))
    return results


def savings(rows, records, count):
    """Reconstruct the verified output without storing duplicate PNGs."""
    observations = {(r["case"], r["mode"]): r for r in records}
    if len(observations) != len(records):
        raise ValueError("Repeated deduplication record")
    results = []
    for row in rows:
        if not row["plugin"]:
            continue
        key = row["case"], row["mode"]
        record = observations.pop(key, None)
        before = row["output"]["output"]
        replies = sorted(row["replies"], key=digest)
        removed, after = expected(before, replies)
        if (not record or removed != record["removed"] or digest(replies) != record["replies_sha256"]
                or digest(before) != record["before_sha256"] or digest(after) != record["after_sha256"]):
            raise ValueError(f"Unmatched deduplication trial for {key}")
        old, new = (sum(map(count, blocks(output)[0])) for output in (before, after))
        results.append((*key, old, new, old - new))
    if observations:
        raise ValueError("Missing baseline observations")
    return sorted(results)


if __name__ == "__main__":
    import tiktoken

    root = Path(__file__).resolve().parents[1] / "evidence"
    data = parse((root / "real-tools.json").read_text(encoding="utf-8"))
    records = parse((root / "deduplication.json").read_text(encoding="utf-8"))
    for index, name in enumerate(("o200k_base", "cl100k_base")):
        if index:
            print()
        enc = tiktoken.get_encoding(name)
        print(f"## {name}\n")
        print("### Default plugin vs no plugin\n")
        print("| Case | Route | Off | On | Added | Repeated |")
        print("| --- | --- | ---: | ---: | ---: | ---: |")
        for row in compare(data, lambda text: len(enc.encode_ordinary(text))):
            print("| " + " | ".join(map(str, row)) + " |")
        print("\n### Deduplication vs default plugin\n")
        print("| Case | Route | Default | Deduplicated | Saved | Reduction |")
        print("| --- | --- | ---: | ---: | ---: | ---: |")
        results = savings(data, records, lambda text: len(enc.encode_ordinary(text)))
        totals = [sum(column) for column in list(zip(*results))[2:]]
        for case, mode, old, new, saved in [*results, ("Total", "all", *totals)]:
            print(f"| {case} | {mode} | {old} | {new} | {saved} | {saved / old:.1%} |")

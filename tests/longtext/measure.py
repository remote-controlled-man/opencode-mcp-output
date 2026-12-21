"""Verify all observations and compute per-block token counts offline."""

import json
import subprocess

import tiktoken

from tests.driver import parse

from .records import read_records

ENC = ("o200k_base", "cl100k_base")
CONFIGS = ("off", "default", "dedup")
CASES = [
    tool + "-" + lang
    for tool in ("fetch", "web", "word", "read", "ocr_text", "ocr_image")
    for lang in ("en", "zh")
] + ["pdf-en", "extract-en"]


def check(value, msg):
    if not value:
        raise ValueError(msg)


def fields(output):
    if isinstance(output, str):
        return [output]
    check(all(b["type"] == "input_text" for b in output), "Unexpected content type")
    return [p["text"] for p in output]


def normalized(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False)


def assess(samples, key):
    name, mode = key.split(".")
    runs = [samples.pop(key + "." + config + ".json") for config in CONFIGS]
    b = runs[1]
    frozen = name.startswith("ocr_image-")
    for r, config in zip(runs, CONFIGS):
        check((r["case"], r["mode"], r["config"]) == (name, mode, config), key + " metadata")
        for field in ("args", "schema", "tool"):
            check(r[field] == b[field], key + " unpaired " + field)
        reply = r["reply"]
        check(not reply.get("isError") and len(reply["content"]) == 1, key + " status")
        check(reply["content"][0]["type"] == "text", key + " shape")
        text = reply["content"][0]["text"]
        check(len(text) > 256 and "713" in text and "924" in text, key + " endpoints")
        if frozen:
            q = reply["structuredContent"]
            check(normalized(q) == normalized(b["reply"]["structuredContent"]), key + " OCR structure")
            check(normalized(parse(text)) == normalized(q), key + " OCR mirror")
            check(
                len(q["lines"]) == q["line_count"]
                and q["full_text"] == "\n".join(line["text"] for line in q["lines"]),
                key + " OCR lines",
            )
            check(normalized(parse(r["output"])) == normalized(q), key + " OCR transport")
        else:
            check(r["reply"] == b["reply"], key + " unpaired server reply")
    live = [r["output"] for r in runs]
    out = live
    raw = b["reply"]["content"][0]["text"]
    data = b["reply"].get("structuredContent")
    if frozen:
        out = [samples.pop(key + ".frozen-" + cfg + ".json") for cfg in CONFIGS]
        check(all(x == b["output"] for x in out), key + " unstable replay")
        mechanism = "object mirror"
    elif data is not None:
        check(
            bool(b["schema"]) and len(data) == 1 and list(data.values()) == [raw], key + " repeated text"
        )
        check(len(fields(out[1])) == 2 and fields(out[1])[0] == raw, key + " default caption")
        check(
            fields(out[1])[1:] == fields(out[2]) and parse(fields(out[2])[0]) == data,
            key + " typed value",
        )
        check(out[0] == (raw if mode == "direct" else out[2]), key + " stock route")
        mechanism = "string copied"
    else:
        check(not b["schema"] and out[0] == out[1] == out[2], key + " no schema")
        if name == "extract-en":
            check(parse(out[1]) == parse(raw), key + " PDF content")
            mechanism = "JSON text only"
        else:
            check(out[1] == raw, key + " fetch text")
            mechanism = "plain text only"
    return (
        {
            "case": name,
            "tool": b["tool"],
            "mode": mode,
            "shape": mechanism,
            "chars": len(raw),
            "frozen": frozen,
        },
        out,
        live,
    )


def internal():
    trials = read_records("internal")
    keys = ("ocr-en", "ocr-zh", "pdf-one", "pdf-three", "pdf-limited", "pdf-short")
    for name in keys:
        for mode in ("direct", "code"):
            item = trials.pop(f"{name}.{mode}.json")
            check(item["live"] == item["compact"], "Replay differs")
            obj = parse(item["baseline"])
            check(normalized(obj) == normalized(parse(item["reply"]["content"][0]["text"])), name)
            if name.startswith("ocr"):
                check(normalized(obj) == normalized(item["reply"]["structuredContent"]), name)
            if name in ("pdf-short", "pdf-limited"):
                check(
                    obj["warning"]
                    and sum(len(p["text"]) for p in obj["pages"]) == item["args"]["max_chars"],
                    name,
                )
            changed = name != "pdf-short"
            check(changed == ("$mcpOutput" in parse(item["live"])), name)
            yield name, mode, item["baseline"], item["live"], changed
    check(not trials, "Unknown internal records")


def table(title, headers, rows):
    print(f"\n### {title}\n")
    print("| " + " | ".join(headers) + " |")
    print("| --- | --- |" + " ---: |" * (len(headers) - 2))
    for row in rows + [("Total", "all", *(sum(col) for col in list(zip(*rows))[2:]))]:
        print("| " + " | ".join(map(str, row)) + " |")


if __name__ == "__main__":
    samples = read_records("nonchart")
    external = [assess(samples, name + "." + mode) for name in CASES for mode in ("direct", "code")]
    check(not samples, "Unknown nonchart records")
    study = list(internal())
    # Measure compact serialization with the same runtime as the decoder.
    script = "const rows=JSON.parse(require('fs').readFileSync(0,'utf8'));console.log(JSON.stringify(rows.map(s=>JSON.stringify(JSON.parse(s)))))"
    normalized_text = json.loads(
        subprocess.check_output(
            ["node", "-e", script], text=True, input=json.dumps([r[2] for r in study])
        )
    )
    print("# Long-text token counts\n")
    print(
        "See [external duplicates](nonchart.md) and [reversible full text](internal.md) for definitions.\n"
    )
    for index, encoding in enumerate(ENC):
        if index:
            print()
        enc = tiktoken.get_encoding(encoding)

        def count(text, enc=enc):
            return len(enc.encode_ordinary(text))

        print(f"## {encoding}")
        rows = []
        for meta, out, live in external:
            off, base, after = [sum(map(count, fields(result))) for result in out]
            check((base > after) == (meta["shape"] == "string copied") and base >= after, meta["case"])
            rows.append((meta["case"], meta["mode"], off, base, after, base - after))
        table("External duplicates", ["Case", "Route", "Off", "Default", "Deduplicated", "Saved"], rows)
        rows = []
        for (name, mode, base, view, changed), flat in zip(study, normalized_text, strict=True):
            before, after = count(base), count(view)
            packed = count(flat) if changed else before
            rows.append(
                (
                    name,
                    mode,
                    before,
                    packed,
                    after,
                    before - after,
                    packed - after,
                    after + (packed if changed else 0),
                )
            )
        table(
            "Reversible full text",
            [
                "Case",
                "Route",
                "Before",
                "Minify only",
                "View",
                "Saved",
                "Beyond minifying",
                "View + resend",
            ],
            rows,
        )

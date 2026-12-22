"""Replay the two directory failures and exercise repairs on real local sources. No API."""

from tests import driver
from .demand import wire
from .feedback import digest
from .feedback_run import prepare
from .measure import check
from .picks import same_inline
from .picks_run import simulate, trial
from .records import read_records


def probe(name, paths, read=None):
    def reply(data):
        result = simulate(data)
        choice = data["tool_choice"]
        if isinstance(choice, dict) and choice.get("name") == "open_source":
            args = {"_mcpOutput": [{"path": p} for p in paths]} if paths else {}
            result["output"][0]["arguments"] = wire(args)
        elif choice != "none" and read:
            ref = driver.parse(data["input"][-1]["output"])["ref"]
            result["output"][0]["arguments"] = wire({"ref": ref, "path": [{"path": p} for p in read]})
        return result
    return trial(name, "guarded", reply)


def main():
    driver.check_version()
    prepare()
    sources = read_records("feedback")
    cases = [
        ("word-en", []), ("read-zh", []), ("ocr-zh", []), ("pdf-limited", []),
        ("ocr-en", ["/lines/-1/text"]), ("pdf-three", ["/pages/1/text"]),
        ("pdf-open", ["/pages/0/text"]), ("pdf-late", ["/pages/46/text"]),
        ("ocr-zh", ["/lines/-1/text"]), ("pdf-limited", ["/extractedPages"]),
    ]
    for name, paths in cases:
        query = ["/height", "/lineCount", "/lines/-1/text", "/missing"] if name == "ocr-zh" and paths else None
        row = probe(name, paths, query)
        doc = sources[name + ".eager"]["source"]
        check(row["sourceHash"] == digest(doc), "Changed live source")
        view = driver.parse(row["initial"])
        if not paths:
            eager = sources[name + ".eager"]["initial"]
            check(same_inline(row["initial"], eager) and len(row["steps"]) == 2, "Expected complete result")
        else:
            if not query:
                check(row["steps"][1]["read"] == {"ref": view["ref"], "path": [{"path": ""}]} and
                      driver.parse(row["steps"][1]["result"]) == [doc], "Full batch read mismatch")
            meta = view["metadata"]
            if name.startswith("ocr"):
                check(view["preview"][0]["value"] == doc["lines"][-1]["text"] and
                      meta["height"] == doc["height"] and meta["line_count"] == len(doc["lines"]), "OCR mismatch")
            else:
                check(meta["total_pages"] == doc["total_pages"], "Wrong total")
                if name == "pdf-limited":
                    check(view["warning"] == doc["warning"] and
                          view["preview"][0]["value"] == doc["extracted_pages"], "Truncation mismatch")
                else:
                    index = int(paths[0].split("/")[2])
                    check(view["preview"][0]["value"] == doc["pages"][index]["text"], "Page mismatch")
        if query:
            result = driver.parse(row["steps"][1]["result"])
            check(result["$mcpOutput"] == "partial" and
                  [item["value"] for item in result["items"][:3]] ==
                  [doc["height"], doc["line_count"], doc["lines"][-1]["text"]] and
                  result["items"][3] == {"error": "JSON Pointer not found"}, "Partial read mismatch")
        print(name, paths or "inline", "ok", flush=True)


if __name__ == "__main__":
    main()

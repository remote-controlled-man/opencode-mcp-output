"""Compare live OpenCode inputs on paired synthetic sources with no provider requests."""

from copy import deepcopy

from tests import driver
from .demand import READER
from .feedback import PAGES, TASKS, digest
from .feedback_run import prepare
from .measure import check
from .picks import same_inline
from .picks_run import simulate, trial
from .records import read_records


def capture(name, plan):
    requests = []

    def local(data):
        requests.append({k: v for k, v in data.items() if k != "prompt_cache_key"})
        return simulate(data)

    row = trial(name, plan, local)
    return row, requests


def same_request(inline, sent):
    # Vision can reorder keys across executions, changing the reversible checksum.
    left, right = deepcopy(inline), deepcopy(sent)

    def output(body):
        reply, = [p for p in body["input"] if p.get("call_id") == driver.CALL_ID and
                  p.get("type", "").endswith("_call_output")]
        return reply.pop("output")

    a, b = output(left), output(right)
    return left == right and same_inline(a, b)


def main():
    driver.check_version()
    prepare()
    sources = read_records("feedback")
    for name in TASKS:
        doc = sources[name + ".eager"]["source"]
        inline, base = capture(name, "eager")
        auto, sent = capture(name, "auto")
        check(inline["sourceHash"] == auto["sourceHash"] == digest(doc), "Changed source")
        check(len(base) == 2 and base[0] == sent[0], "Changed source request for " + name)
        if name in PAGES:
            view = driver.parse(auto["initial"])
            index = 0 if name == "pdf-open" else 46
            check(len(sent) == 3 and view["$mcpOutput"] == READER and
                  view["metadata"]["total_pages"] == len(doc["pages"]) and
                  view["preview"] == [{"path": f"/pages/{index}", "value": doc["pages"][index]}],
                  "Wrong page or metadata")
            check(driver.parse(auto["steps"][1]["result"]) == [doc], "Full read mismatch")
            print(name, "source identical, page and full read verified", flush=True)
        else:
            check(len(sent) == 2 and same_request(base[1], sent[1]), "Changed ordinary requests for " + name)
            match = "identical" if base == sent else "equivalent JSON"
            print(name, "both requests", match, flush=True)


if __name__ == "__main__":
    main()

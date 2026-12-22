"""Local-only wrong-page control. No provider, hidden retries or model scoring."""

from tests import driver
from .cache_run import summarize
from .choice import correct
from .demand import wire
from .feedback import digest, TASKS
from .feedback_run import prepare
from .first import answer, usage, verify_view
from .first_run import Session, execute
from .measure import check
from .picks_run import invocation
from .records import read_records

NAME = "pdf-late"
INDEX = {"correct": 46, "wrong": 0, "missing": 48}


class Probe(Session):
    def exchange(self, replies):
        if self.plan != "wrong":
            return super().exchange(replies)
        view = driver.parse(replies[0])
        if len(replies) == 1:
            return {"ref": view["ref"], "path": "/pages/46/text"}
        return wire(answer(self.name, [view["preview"][0]["value"], driver.parse(replies[1])]))


def validate(case, replies, doc):
    if case != "wrong":
        directory = verify_view(NAME, "first", replies, doc)
        check(directory == (case == "correct"), "Unexpected control route")
        return
    expected = [{"path": "/total_pages", "value": 48}, {"path": "/pages/0/text", "value": doc["pages"][0]["text"]}]
    check(len(replies) == 2 and driver.parse(replies[0])["preview"] == expected and
          driver.parse(replies[1]) == doc["pages"][46]["text"], "Wrong page control failed")


def main():
    driver.check_version()
    prepare()
    original = read_records("feedback")[NAME + ".eager"]["source"]
    for case, index in INDEX.items():
        args, settings = invocation(NAME, "first")
        args["_mcpOutput"] = [{"path": "/total_pages"}, {"path": f"/pages/{index}/text"}]
        run = Probe(NAME, case)
        _, source_hash, _ = execute(NAME, args, settings, run)
        check(digest(original) == source_hash and correct(run.answer, TASKS[NAME]["gold"]), "Source or answer mismatch")
        capture = summarize(run.frames)
        validate(case, [c["output"] for c in capture["calls"][1::2]], original)
        inputs, output, _, turns = usage({"capture": capture, "answer": run.answer})
        print(case, turns, inputs, output, inputs + output, flush=True)


if __name__ == "__main__":
    main()

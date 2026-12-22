"""Run the native local refresh policy. The provider never schedules a source."""

from .decisions_run import NOTICES, simulate
from .measure import check
from .native import schedule, LIMIT, BUDGET
from .versions_run import FileTurn, main, todo as pending


class NativeTurn(FileTurn):
    native = True

    def __call__(self, body):
        if not self.steps:
            items = body["input"]
            sources = [p["call_id"] for p in items if "output" in p and
                       p.get("call_id","").startswith("call_mcp_refresh_")]
            check(sources,"First request lacks a local source")
            self.source_id = sources[-1]
            user = next(p for p in reversed(items) if p.get("role")=="user")
            content = user["content"]
            text = content if isinstance(content,str) else "".join(p.get("text","") for p in content)
            self.snapshot = items[-1] is user
            expected = "same" if self.snapshot else "none"
            check(text.startswith(self.question) and NOTICES.get(text[len(self.question):])==expected,
                  "Unexpected native notice")
            self.hint = expected
            self.reader = any(t["name"]=="mcp_output_read" for t in body["tools"])
        return super().__call__(body)


def todo(output, ledger, resume):
    return pending(output, ledger, resume, order=schedule)


if __name__=="__main__":
    main(turn=NativeTurn,offline=simulate,jobs_for=todo,limit=LIMIT,budget=BUDGET,description=__doc__)

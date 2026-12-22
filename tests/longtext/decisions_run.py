"""Study 16. The first model response selects the route, including on follow-ups."""

from tests import driver
from .measure import check
from .decisions import schedule, LIMIT, BUDGET
from .versions_run import FileTurn, todo as pending, main
from .history_run import scripted
from .demand import wire


def todo(output, ledger, resume):
    return pending(output,ledger,resume,order=schedule)

NOTICES = {
    "": "none",
    "\nVerified unchanged. Use the latest file result and read missing fields without reopening.": "same",
    "\nReopen the configured file before answering.": "reopen",
}


class DecisionTurn(FileTurn):
    def __init__(self, alias, arm, index, group, respond, past, answers):
        super().__init__(alias,arm,index,group,respond,past,answers)
        self.arm = arm

    def allow_choice(self, previous):
        return self.arm != "refresh"

    def select_source(self, body):
        # Called before the driver schedules any source. Study 16 logs the suffix without enforcing it.
        user = body["input"][-1]
        check(user.get("role")=="user" and not self.steps, "Expected the first user frame")
        content = user["content"]
        text = content if isinstance(content,str) else "".join(p.get("text","") for p in content)
        check(text.startswith(self.question) and text[len(self.question):] in NOTICES, "Unexpected question")
        self.hint = NOTICES[text[len(self.question):]]
        current = self.source_id
        previous = [p["call_id"] for p in self.past if "output" in p and p["call_id"].startswith(driver.CALL_ID)]
        self.autonomous = self.allow_choice(previous)
        if self.autonomous and previous:
            self.snapshot = True
            self.source_id = previous[-1]
        self.pending = super().__call__(body)
        if self.steps[0]["action"]=="source":
            self.snapshot = False
            self.source_id = current
            return
        if not previous:
            self.snapshot = True
            self.source_id = None
            return driver.NO_SOURCE
        return self.source_id

    def __call__(self, body):
        # Relay this response exactly once. Subsequent requests follow the normal reader loop.
        if hasattr(self,"pending"):
            result = self.pending
            del self.pending
            return result
        return super().__call__(body)


def simulate(data):
    """Local route smoke test. Paid trials pass the provider response directly."""
    choice = data["tool_choice"]
    if isinstance(choice,dict) and choice.get("type")=="allowed_tools":
        names = [t["name"] for t in choice["tools"]]
        if "open_source" in names and "Verified unchanged." not in wire(data["input"][-1]):
            choice = {"type":"function","name":"open_source"}
        else:
            choice = "none"
    return scripted(dict(data,tool_choice=choice))


if __name__ == "__main__":
    main(turn=DecisionTurn, offline=simulate, jobs_for=todo, limit=LIMIT, budget=BUDGET, description=__doc__)

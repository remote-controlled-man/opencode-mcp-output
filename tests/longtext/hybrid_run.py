"""Study 17. Gate the first action on the pinned file check in a controlled caller."""

from .decisions_run import DecisionTurn, simulate
from .versions_run import main, todo as pending
from .hybrid import schedule, LIMIT, BUDGET


def todo(output, ledger, resume):
    return pending(output,ledger,resume,order=schedule)


class HybridTurn(DecisionTurn):
    def allow_choice(self, previous):
        # The caller owns the exact question. Only the plugin may append a notice.
        # Turn checks the visible history before sending any model request.
        allowed = (self.hint=="same" and bool(previous) if self.arm=="hybrid"
                   else super().allow_choice(previous))
        self.forced = not allowed
        return allowed


if __name__ == "__main__":
    main(turn=HybridTurn, offline=simulate, jobs_for=todo, limit=LIMIT, budget=BUDGET, description=__doc__)

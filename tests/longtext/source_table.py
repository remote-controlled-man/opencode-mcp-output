"""Compare stage choices with the same high-confidence, retry and cost gates."""

import sys
from pathlib import Path

from .adaptive_table import require
from .confidence_table import collect
from .confidence_table import export as tables
from .confidence_table import groups as sessions
from .scope_table import simulate as previous
from .source_cases import ARMS, LANG, task
from .split_table import simulate as split

POLICIES = (
    "source",
    "scope",
    "both",
    "post",
    "explicit",
    "noformat",
    "nocarry",
    "strict",
    "oracle",
)


def groups():
    yield from sessions(ARMS)


def simulate(rows, policy):
    require(policy in POLICIES)
    if policy in ("scope", "strict", "oracle"):
        return previous(rows, policy)
    selected = []
    for row in rows:
        current = row.copy()
        for stage in ("1", "2"):
            target = row["source" + stage]
            require(target in ("mismatch", "named", "stable", "unknown"))
            ok = (
                int(row["argsOK" + stage])
                and not int(row["standing" + stage])
                and (policy == "nocarry" or not int(row["contract" + stage]))
                and (
                    int(row["simple" + stage])
                    or policy != "noformat"
                    and int(row["format" + stage])
                )
                and target != "mismatch"
            )
            if stage == "1":
                ok = (
                    ok
                    and policy != "post"
                    and (
                        policy == "both"
                        or target == "named"
                        or (target == "stable" and policy != "explicit")
                    )
                )
            if not ok:
                current["level" + stage] = "low"
        selected.append(current)
    return split(selected, "split")


def export(dest):
    tables(
        dest,
        arms=ARMS,
        lang=LANG,
        expected=task,
        variants=POLICIES,
        run=simulate,
        live="source",
    )


if __name__ == "__main__":
    dest = Path(".")
    if len(sys.argv) > 1:
        require(len(sys.argv) == 3 and sys.argv[1] == "--collect")
        dest = Path(sys.argv[2])
        dest.mkdir(exist_ok=True, parents=True)
        collect(dest, sessions=groups, task=task)
    export(dest)

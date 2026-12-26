"""Ablate one evidence source at a time on identical measured frames."""

import sys
from pathlib import Path

from .adaptive_table import require
from .confidence_table import collect
from .confidence_table import export as tables
from .confidence_table import groups as sessions
from .scope_cases import ARMS, LANG, task
from .split_table import simulate as replay

POLICIES = ("scope", "split", "args", "text", "task", "strict", "oracle")


def groups():
    yield from sessions(ARMS)


def simulate(rows, policy):
    require(policy in POLICIES)
    if policy in ("split", "strict", "oracle"):
        return replay(rows, policy)
    selected = []
    for row in rows:
        current = row.copy()
        for stage in ("1", "2"):
            if (
                policy in ("task", "text", "scope")
                and not int(row["taskOK" + stage])
                or policy in ("task", "scope")
                and int(row["standing" + stage])
                or policy in ("args", "scope")
                and not int(row["argsOK" + stage])
            ):
                current["level" + stage] = "low"
        selected.append(current)
    return replay(selected, "split")


def export(dest):
    tables(
        dest,
        arms=ARMS,
        lang=LANG,
        expected=task,
        variants=POLICIES,
        run=simulate,
        live="scope",
    )


if __name__ == "__main__":
    dest = Path(".")
    if len(sys.argv) > 1:
        require(len(sys.argv) == 3 and sys.argv[1] == "--collect")
        dest = Path(sys.argv[2])
        dest.mkdir(exist_ok=True, parents=True)
        collect(dest, sessions=groups, task=task)
    export(dest)

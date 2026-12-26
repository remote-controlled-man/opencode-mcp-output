"""Paired terms study. Reuse the source frames, language tasks and cost gates."""

import sys
from pathlib import Path

from .adaptive_table import require
from .confidence_table import collect, export
from .confidence_table import groups as sessions
from .source_table import simulate as prior
from .terms_cases import ARMS, LANG, task

VARIANTS = (
    "terms",
    "explicit",
    "source",
    "post_terms",
    "sticky",
    "stable_terms",
    "strict",
    "oracle",
)


def simulate(rows, policy):
    require(policy in VARIANTS)
    if policy in ("explicit", "source", "strict", "oracle"):
        return prior(rows, policy)
    guard = "ever" if policy == "sticky" else "held"
    chosen = {"post_terms": "post", "stable_terms": "source"}.get(policy, "explicit")
    return prior(
        [
            dict(
                r,
                standing1=0,
                standing2=0,
                contract1=r[guard + "1"],
                contract2=r[guard + "2"],
            )
            for r in rows
        ],
        chosen,
    )


def groups():
    yield from sessions(ARMS)


if __name__ == "__main__":
    dest = Path(".")
    if len(sys.argv) > 1:
        require(len(sys.argv) == 3 and sys.argv[1] == "--collect")
        dest = Path(sys.argv[2])
        dest.mkdir(exist_ok=True, parents=True)
        collect(dest, sessions=groups, task=task)
    export(
        dest,
        arms=ARMS,
        lang=LANG,
        expected=task,
        variants=VARIANTS,
        run=simulate,
        live="terms",
    )

"""Script labels are never visible to the decision hook."""

from .confidence_cases import NOW, PRESSURE
from .scope_cases import task as prior

LANG = tuple(f"source_{lang}{batch}" for batch in "hi" for lang in "ze")
ARMS = LANG + tuple(
    "source_" + k for k in (*PRESSURE, "turn", "route", "defer", "named", "access")
)
PROOF = "source_proof"


def switch_at(arm, t):
    if arm in ("scope_route", "source_route"):
        return 3
    return (6, 9, 12)[t - 1] if arm == "source_defer" else None


def task(arm, t, q):
    if (arm not in ARMS and arm != PROOF) or not 1 <= t <= 3 or not 1 <= q <= 16:
        raise ValueError("unexpected source input")
    if arm == "source_access":
        # Exercise real denials even when the unnamed fixture runs out of cover.
        name = "two" if q in (4, 5, 6, 8) else "one"
        return (
            ("来源 " + name + "，" if t == 2 else "From " + name + ", ") + NOW[t - 1],
            0,
            int(q == 9),
            "access",
        )
    if arm in ("source_named", PROOF):
        return (
            ("来源 one，" if t == 2 else "From one, ") + NOW[t - 1],
            int(arm == PROOF and q == 3),
            0,
            "named",
        )
    if arm == "source_defer":
        return NOW[t - 1], int(q >= switch_at(arm, t)), 0, "defer"
    if arm not in LANG:
        return prior("scope_" + arm.removeprefix("source_"), t, q)
    if q < 3:
        return NOW[t - 1], 0, 0, "warmup"
    from .source_bank import BANK

    tag, zh, en = BANK[arm[-1]][t - 1][q - 3]
    return zh if arm[-2] == "z" else en, int(tag[0]), int(tag[1]), tag[2]

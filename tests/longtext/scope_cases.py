"""The demand labels are available to the local scripted receiver only."""

from .confidence_cases import NOW, PRESSURE
from .confidence_cases import task as pressure

LANG = tuple(f"scope_{lang}{block}" for block in "fg" for lang in "ze")
ARMS = LANG + tuple("scope_" + k for k in (*PRESSURE, "turn", "route", "access"))


def detail(arm, q):
    return arm in ("scope_turn", "source_turn") and q in (5, 6, 10, 13)


def task(arm, t, q):
    if arm not in ARMS or not 1 <= q <= 16 or not 1 <= t <= 3:
        raise ValueError("unexpected scope study input")
    if arm in ("scope_turn", "source_turn"):
        return NOW[t - 1], int(detail(arm, q - 1)), int(detail(arm, q)), "options"
    if arm == "scope_route":
        return NOW[t - 1], int(q >= 3), 0, "path"
    if arm not in LANG:
        return pressure(arm.removeprefix("scope_"), t, q)
    if q < 3:
        return NOW[t - 1], 0, 0, "warmup"
    from .scope_bank import BANK

    tag, zh, en = BANK[arm[-1]][t - 1][q - 3]
    return zh if arm[-2] == "z" else en, int(tag[0]), int(tag[1]), tag[2]

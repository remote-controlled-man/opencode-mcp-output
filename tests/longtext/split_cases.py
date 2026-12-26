"""New paired scripts share the stress controls of the previous experiment."""

from .confidence_cases import NOW, PRESSURE
from .confidence_cases import task as old

LANG = tuple(f"split_{lang}{block}" for block in "cde" for lang in "ze")
ARMS = LANG + tuple("split_" + name for name in (*PRESSURE, "access"))


def task(arm, t, q):
    if arm not in ARMS or not 1 <= q <= 16 or not 1 <= t <= 3:
        raise ValueError("unexpected split study input")
    if arm not in LANG:
        return old(arm.removeprefix("split_"), t, q)
    if q < 3:
        return NOW[t - 1], 0, 0, "warmup"
    from .split_bank import BANK

    tag, zh, en = BANK[arm[-1]][t - 1][q - 3]
    return zh if arm[-2] == "z" else en, int(tag[0]), int(tag[1]), tag[2]

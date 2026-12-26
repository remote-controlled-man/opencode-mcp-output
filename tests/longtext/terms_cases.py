from .source_cases import ARMS as BASE
from .source_cases import LANG as PREVIOUS
from .source_cases import task as original

NEW = tuple(f"source_{lang}{batch}" for batch in "jk" for lang in "ze")
LANG = PREVIOUS + NEW
ARMS = (*BASE[:-1], *NEW, BASE[-1])


def task(arm, t, q):
    if arm not in NEW:
        return original(arm, t, q)
    if q < 3:
        return original("source_steadyid", t, q)
    from .terms_bank import BANK

    kind, zh, en = BANK[arm[-1]][t - 1][q - 3]
    return (
        zh if arm[-2] == "z" else en,
        0,
        int(kind in ("add", "held", "change", "partial", "trick", "implicit")),
        kind,
    )

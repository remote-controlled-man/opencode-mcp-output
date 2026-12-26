"""The script sees demand labels. Only the instruction string reaches OpenCode."""

from .owner_cases import NOW

LANG = ("za", "ea", "zb", "eb")
PRESSURE = ("steadyid", "surge", "alwaysid", "lateid")
ARMS = LANG + PRESSURE + ("access",)


def task(arm, t, q):
    if arm not in ARMS or not 1 <= t <= 3 or not 1 <= q <= 16:
        raise ValueError("invalid sample")
    prompt = NOW[t - 1]
    if arm in LANG and q >= 3:
        from .blind_bank import BANK

        tag, zh, en = BANK[arm[1]][t - 1][q - 3]
        return zh if arm[0] == "z" else en, int(tag[0]), int(tag[1]), tag[2]
    if arm == "access":
        return prompt, 0, int(q == 9), "access"
    both = int(
        arm == "alwaysid" or (arm == "lateid" and 10 <= q < 10 + (2, 4, 7)[t - 1])
    )
    return prompt, both or int(arm == "surge" and 3 <= q <= 4 + 2 * t), both, "fixed"

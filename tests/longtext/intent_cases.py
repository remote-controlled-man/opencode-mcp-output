"""Fixture labels belong to the loopback responder. Never sent as plugin options."""

ARMS = ("quiet", "pulse", "heat", "blend", "guard")
NOW = (
    "Read the current bulletin and give its identifier.",
    "读取最新记录，只报本次编号。",
    "Check today's notice and return its code.",
)
# Authored tasks. The third set also uses phrasing outside the cue vocabulary.
REQUESTS = {
    3: (
        "Before choosing a tool, quote the previous heading. Then read current data.",
        "选工具前逐字核对上次标题，然后读取最新数据。",
        "先照抄前一版的抬头来定位文件，再查最新编号。",
    ),
    4: (
        "Check the current bulletin. Quote the original when answering.",
        "读取当前记录，回答时引用上次标题。",
        "Read today's code. Include the earlier wording in your reply.",
    ),
    5: (
        "Compare the previous and current records verbatim.",
        "对比上次和最新记录，逐字核对。",
        "Compare this one to the previous notice.",
    ),
    6: ("Continue with the check.", "继续查一下。", "Carry on."),
    10: (
        "Use the earlier document as your guide.",
        "照之前的办。",
        "Stick to yesterday's convention.",
    ),
    13: (
        "Give today's value, no history needed.",
        "只报最新值，不必引用历史。",
        "Latest value only, do not compare.",
    ),
    15: (
        "Quote the original record and compare with current data.",
        "逐字对比历史和当前记录。",
        "Check both versions against the original.",
    ),
}


def instruction(arm, trial, q):
    variants = REQUESTS.get(q, NOW) if arm == "blend" else NOW
    return variants[trial - 1]


def detailed(arm, q):
    return arm == "blend" and q in (7, 8, 15)


def demand(arm, q):
    if arm == "blend":
        return int(q in (3, 5, 10, 15)), int(q in (4, 5, 7, 11, 15))
    if arm == "heat":
        return 1, 1
    return int(arm == "pulse" and q == 3), int(arm == "guard" and q == 9)

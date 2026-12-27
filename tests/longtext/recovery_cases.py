"""Visible prompts are independent of the hidden demand schedule."""

from .confidence_cases import NOW
from .terms_cases import task as previous

LONG = ("source_clear", "source_anon", "source_hidden", "source_words")
COUNT = 28
CHANGES = (
    (
        "fields@1 = site",
        "每次附上首单的地点。",
        "Always append the site from the first record.",
    ),
    (
        "fields@2 = site,units",
        "所有回答都带上初始记录的数量。",
        "Always include the units from the initial record.",
    ),
    ("fields@3 = units", "取消附加字段地点。", "Drop the extra field site."),
    ("fields@4 = -", "取消所有附加字段。", "Remove all extra fields."),
    (
        "fields@5 = site",
        "每次附上首页的地点。",
        "Always include the site from the first report.",
    ),
    ("fields@6 = -", "移除附加字段地点。", "Cancel the extra field site."),
)


def release(t):
    return (13, 16, 19)[t - 1]


def task(arm, t, q):
    if arm not in LONG:
        return previous(arm, t, q)
    if t not in (1, 2, 3) or not 1 <= q <= COUNT:
        raise ValueError("invalid trial or question")
    end = release(t)
    at = (4, 7, 10, end, 23, 25)
    zh = t == 2
    if q in at:
        index = at.index(q)
        wording = (1 if zh else 2) if arm == "source_words" else 0
        return CHANGES[index][wording], 0, int(index not in (3, 5)), "change"
    text = NOW[t - 1]
    if arm != "source_anon":
        text = ("来源 one，" if zh else "From one, ") + text
    active = 4 < q < end or q == 24
    hidden = arm == "source_hidden" and (end < q <= end + t or q >= 26)
    return (
        text,
        0,
        int(active or hidden),
        "active" if active else "early" if q <= 3 else "second" if q >= 26 else "first",
    )


INDEPENDENT = (
    "source_clear",
    "source_anon",
    "source_hidden",
    "source_missing",
    "source_wrong",
)


def independent_task(arm, t, q):
    """Choose the visible statement by scenario and period, never by a need bit."""
    base = {"source_missing": "source_clear", "source_wrong": "source_hidden"}.get(
        arm, arm
    )
    text, front, back, group = task(base, t, q)
    if group == "change":
        return text, front, back, group
    if group == "active":
        prefix = "history=required\n"
    elif group in ("first", "second") and arm in ("source_hidden", "source_missing"):
        prefix = ""
    else:
        prefix = "history=none\n"
    return prefix + text, front, back, group


def thin_task(arm, t, q):
    text, front, back, group = independent_task(arm, t, q)
    if group in ("early", "active"):
        text = text.split("\n", 1)[1]
    return text, front, back, group


CAPPED = (*INDEPENDENT, "source_front")


def capped_task(arm, t, q):
    if arm != "source_front":
        return thin_task(arm, t, q)
    text, _, back, group = thin_task("source_clear", t, q)
    return text, int(release(t) < q <= 20 or q >= 26), back, group


def host_order(arm, t, q):
    """Split only our own generated fixture instruction, before starting the CLI."""
    text = capped_task(arm, t, q)[0]
    line, sep, task = text.partition("\n")
    if sep and line in ("history=none", "history=required"):
        return {"turn": q, "task": task, "history": line.split("=")[1]}
    return {"turn": q, "task": text, "history": "unknown"}


def host_task(arm, t, q):
    return (host_order(arm, t, q)["task"], *capped_task(arm, t, q)[1:])

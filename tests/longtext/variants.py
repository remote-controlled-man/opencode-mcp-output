"""Authored, changing local HTML and image fixtures. No external documents."""

from html import escape

CASES = (
    "web_revision",
    "web_clock",
    "web_cycle",
    "web_hidden",
    "text_layout",
    "json_layout",
    "text_revision",
    "json_revision",
    "text_live",
    "json_live",
)
DELTA_CASES = (
    *CASES,
    "web_unicode",
    "web_whole",
    "web_middle",
    "json_shift",
    "web_notice",
    "web_long",
    "json_long",
    "json_wide",
    "json_spaced",
)
LONG_IMAGES = ("json_long", "json_wide", "json_spaced")
SHIFTED = ("json_shift", *LONG_IMAGES)
LONG_TOPICS = (
    (
        "Museum rotations",
        "hall",
        "crate",
        "loan",
        "match the outgoing labels with the exhibit inventory",
    ),
    (
        "Swim school",
        "pool",
        "locker",
        "lesson",
        "compare the attendance cards against the printed roster",
    ),
    (
        "Rail workshop",
        "shed",
        "tool",
        "repair",
        "compare the service ticket with the inspection report",
    ),
)
TOPICS = [
    (
        "Coastal transit",
        "pier",
        "ferry",
        "departure",
        "count the boarding passes and compare the manifest with the log",
    ),
    (
        "Regional library",
        "branch",
        "book cart",
        "return",
        "file each signed receipt and verify the number of books accepted",
    ),
    (
        "Mountain nursery",
        "garden",
        "seed tray",
        "delivery",
        "inspect the new leaves and compare tag numbers with the delivery notes",
    ),
]


def version(q):
    return 835 if 5 <= q <= 8 else 713


def sample(case, trial, q):
    long = case in ("web_long", *LONG_IMAGES)
    title, place, unit, topic, detail = (LONG_TOPICS if long else TOPICS)[trial - 1]
    name = case.split("_")[1]
    code = 713 if case in SHIFTED else version(q)
    parts = [f"Field notes {code}. {title} report."]
    if name in ("clock", "live") or case == "web_long":
        parts.append(f"Bulletin {300 + q}. Current shift update.")
    elif name == "notice":
        # One long change followed by identical readings, then a new edition.
        batch = 10 if q == 1 else 20 if q < 5 else 30 if q < 9 else 40
        parts.append(
            "Inventory "
            + ", ".join(
                f"B{batch}-{i:04d}-R{(i * batch + 17) % 997:03d}" for i in range(80)
            )
        )
    elif name == "cycle":
        parts.append(f"Bulletin {300 + q % 2}. Current shift update.")
    elif name == "hidden":
        parts.append(f"<!-- render {q} -->")
    n = (9, 12, 15)[trial - 1]
    if long:
        n = ((18, 21, 24) if case == "web_long" else (16, 18, 20))[trial - 1]
    if name == "whole":
        parts.append(f"Bulletin {300 + q}.")
        title, place, unit, topic, detail = TOPICS[(trial + q) % 3]
    for i in range(1, n + 1):
        if i == n // 2 and name in ("unicode", "middle"):
            parts.append(
                ("🧭 码头潮位记录 " if name == "unicode" else "Midday log ")
                + f"Bulletin {300 + q}."
            )
        if name == "whole":
            parts.append(
                f"At {place} {q * 100 + i}, new {unit} report {q}. Please {detail}. Updated record {q + i}."
            )
            continue
        place_id = chr(64 + i)
        if long and i > 1:
            day = ("Tuesday", "Thursday", "Monday")[i % 3]
            parts.append(
                f"{day} at {place} {place_id}. Check {i * 7 + 12} items on the {unit} list before noon. "
                f"Please {detail}. File the {topic} record under batch {700 + 11 * i}."
            )
            continue
        parts.append(
            f"At {place} {place_id}, the {topic} record lists {i * 3 + 21} units. Please {detail}. "
            f"Keep the {unit} register for Friday."
        )
    parts.append("Archive note 924. Keep the original records.")
    return "\n".join(parts)


def make(root, case, trial, q):
    text = sample(case, trial, q)
    if case.startswith("web_"):
        body = "".join(
            line if line.startswith("<!--") else f"<p>{escape(line)}</p>"
            for line in text.splitlines()
        )
        (root / "one.html").write_text(
            '<!doctype html><html><head><meta charset="utf-8"><title>Daily log</title></head><body><article>'
            + body
            + "</article></body></html>"
        )
        return "fetch"
    import fitz

    offset = 2 * q if (case.endswith("_layout") or case in SHIFTED) else 0
    with fitz.open() as pdf:
        width, height, right = 680, 920, 640
        if case in LONG_IMAGES:
            right = 640 if case == "json_long" else 980
            width, height = right + 80, 1100
            if right + offset >= width:
                raise ValueError("Shifted text would clip")
        if case == "json_spaced":
            lines = text.splitlines()
            text = "\n".join([lines[0], "", *lines[1:-1], "", lines[-1]])
        page = pdf.new_page(width=width, height=height)
        unused = page.insert_textbox(
            (30 + offset, 35 + offset, right + offset, height - 30),
            text,
            fontsize=11,
            lineheight=1.45,
        )
        if unused < 0:
            raise ValueError("Image overflow")
        page.get_pixmap(matrix=fitz.Matrix(2.5, 2.5)).save(root / "one.png")
    return "ocr_text" if case.startswith("text_") else "ocr_order"


def verify(case, q, data):
    import re

    text = data["full_text"] if case.startswith("json_") else data
    if (
        re.findall(r"Field notes (\d+)", text)
        != [str(713 if case in SHIFTED else version(q))]
        or "924" not in text
    ):
        raise ValueError("Stale or absent version")
    if (
        case == "web_notice"
        and f"B{10 if q == 1 else 20 if q < 5 else 30 if q < 9 else 40}-0000-R017"
        not in text
    ):
        raise ValueError("Wrong inventory")
    if case == "web_long" or case.endswith(
        ("_clock", "_live", "_cycle", "_unicode", "_whole", "_middle")
    ):
        serial = 300 + (q % 2 if case.endswith("_cycle") else q)
        if re.findall(r"Bulletin (\d+)", text) != [str(serial)]:
            raise ValueError("Missing bulletin")

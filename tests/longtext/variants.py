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
    title, place, unit, topic, detail = TOPICS[trial - 1]
    name = case.split("_")[1]
    code = 713 if name == "shift" else version(q)
    parts = [f"Field notes {code}. {title} report."]
    if name in ("clock", "live"):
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

    offset = 2 * q if case.endswith(("_layout", "_shift")) else 0
    with fitz.open() as pdf:
        page = pdf.new_page(width=680, height=920)
        unused = page.insert_textbox(
            (30 + offset, 35 + offset, 640 + offset, 890),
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
        != [str(713 if case == "json_shift" else version(q))]
        or "924" not in text
    ):
        raise ValueError("Stale or absent version")
    if (
        case == "web_notice"
        and f"B{10 if q == 1 else 20 if q < 5 else 30 if q < 9 else 40}-0000-R017"
        not in text
    ):
        raise ValueError("Wrong inventory")
    if case.endswith(("_clock", "_live", "_cycle", "_unicode", "_whole", "_middle")):
        serial = 300 + (q % 2 if case.endswith("_cycle") else q)
        if re.findall(r"Bulletin (\d+)", text) != [str(serial)]:
            raise ValueError("Missing bulletin")

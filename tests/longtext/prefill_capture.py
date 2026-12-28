"""New changing documents for the named-source study. The capture uses scripted actions."""

import sys
from pathlib import Path
from unittest.mock import patch

from . import variants
from .adaptive_table import save
from .recovery_cases import COUNT

TOPICS = {
    "web_long": (
        ("Orchard wholesale", "apple crates", "packing slips"),
        ("Solar inspection", "panel mounts", "wiring charts"),
        ("Bakery dispatch", "bread racks", "route sheets"),
    ),
    "json_long": (
        ("Print studio", "proof copies", "ink samples"),
        ("Ceramic kiln", "glaze batches", "firing logs"),
        ("City archives", "map drawers", "accession cards"),
    ),
    "json_spaced": (
        ("Marine survey", "water samples", "depth readings"),
        ("Theatre rental", "stage lights", "lighting plans"),
        ("Ice rink", "skate pairs", "sizing forms"),
    ),
}


def sample(case, trial, q):
    title, goods, labels = TOPICS[case][trial - 1]
    web = case == "web_long"
    lines = [
        f"Field notes {variants.version(q) if web else 713}. Edition {400 + q}.",
        f"{title} daily manifest.",
    ]
    if web:
        lines.append(f"Bulletin {300 + q}.")
    for i in range(1, (17 if web else 14) + 2 * trial):
        lines.append(
            f"Bay {chr(64 + i)} holds {i * trial + 19} units of {goods}. Check the {labels} against order {1250 + i * 13}. "
            f"Sign the counterfoil and retain the receipt for {i + 3} days. Record any shortage before dispatch."
        )
    lines.append("Archive note 924. Retain the signed copy.")
    return "\n".join(lines)


if __name__ == "__main__":
    from .native_share import run

    case, number = sys.argv[1:]
    root = Path(f"source_clear-{case}-{number}")
    with patch.object(variants, "sample", sample):
        save(root / "share.csv", list(run(root, case, int(number), COUNT, delta=True)))

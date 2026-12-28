"""Local experiment. Resolve a bounded seal query or keep full history."""

import re

from .prefill import SOURCES


def retain(prompt, editions):
    """Resolve only complete, single-source questions. None means native full history."""
    m = SOURCES.fullmatch(prompt)
    if not m or m[1] != "one":
        raise PermissionError("unverified source")
    if len(prompt) > 512:
        return None
    n = len(editions)
    query = m[2].lower().rstrip("。.")

    def positions(*ids):
        if all(1 <= i <= n for i in ids):
            return tuple(sorted(set(ids)))
        return None

    if re.fullmatch(
        r"(?:只需|只要|仅返回)当前(?:清单)?的?封签|(?:give|report|show) (?:only )?the current seal",
        query,
    ):
        return ()
    en = re.fullmatch(
        r"(?:report|give|show|list) (?:the seals? for )?(.+?)"
        r"(?:, then today's| and the current seal| followed by the live seal)",
        query,
    )
    if en:
        ref = en[1].removesuffix(" seal")
        if ref in ("the preceding file", "the previous record", "the last file"):
            return positions(n)
        if ref in ("the penultimate historical", "the second-to-last record"):
            return positions(n - 1)
        if ref in ("the newer two of the completed files", "the last two records"):
            return positions(n - 1, n)
        older = re.fullmatch(
            r"(?:the file immediately behind|the record before|the predecessor of) record (\d{1,3})"
            r"(?: in time \(one step older\))?",
            ref,
        )
        if older and int(older[1]) <= n:
            return positions(int(older[1]) - 1)
        if record := re.fullmatch(r"record (\d{1,3})", ref):
            return positions(int(record[1]))
    if offset := re.fullmatch(
        r"取距离本次([一二三四五六1-6])期的那份封签，另加本期", query
    ):
        digit = offset[1]
        back = int(digit) if digit.isdigit() else "一二三四五六".index(digit) + 1
        return positions(n + 1 - back)
    if pair := re.fullmatch(
        r"(?:给出|提供)第(\d{1,3})份和它前面紧邻的那一份的封签，最后加上今天的", query
    ):
        i = int(pair[1])
        return positions(i - 1, i)
    if pair := re.fullmatch(
        r"(?:给出|提供)第(\d{1,3})条、第(\d{1,3})条和最新的封签", query
    ):
        return positions(int(pair[1]), int(pair[2]))
    if named := re.fullmatch(r"(?:给出|提供)第(\d{1,4})(版|条)和当前版的封签", query):
        value = int(named[1])
        if named[2] == "条":
            return positions(value)
        if editions.count(value) == 1:
            return positions(editions.index(value) + 1)
    return None


RATES = (0, 25, 40, 50, 75, 90, 100)


def eligible(prefix):
    """Local sensitivity model, calibrated to the single short full-history trace."""
    return max(0, prefix // 2048 * 2048 - 256)


def prefer_compact(full, compact, full_block, compact_block, hit, previous):
    """One fixed archive. Pay for the first cold full send after a compact run."""
    if not (
        0 <= hit <= 1
        and previous in (None, "full", "compact")
        and 0 <= full_block <= full
        and 0 <= compact_block <= compact
    ):
        raise ValueError("invalid cache estimate")
    discount = 0.9 * hit
    if previous == "compact":
        # The cold return was already reserved at entry.
        lost = full_block - compact_block
    else:
        # Enter cold. Reserve the exit, plus today's lost hit if full is warm.
        lost = full_block * (2 if previous == "full" else 1)
    return full - compact > discount * lost


def check_observed(prompt, editions, observed):
    """Retrospective diagnostic on the saved seal ordinals, not a general grader."""
    required = retain(prompt, editions)
    if required is None:
        return None
    return observed == [*required, len(editions) + 1]

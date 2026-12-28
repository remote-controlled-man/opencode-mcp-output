"""Named-source planner for the isolated fixture. No tool results or future labels."""

import re

SOURCES = re.compile(r"(?:From |来源\s*)([\w-]+)[,，]\s*(.+)")
ABSOLUTE = re.compile(
    r"(?:\b(?:records?|entries|entry|snapshots?|turns?|versions?|reports?)\s*#?|第|#)"
    r"(\d{1,4}(?:(?:\s*(?:,|、|&|and|和|及)\s*#?)\d{1,4})*)"
    r"(?:\s*(?:-|–|至|到|through|to)\s*第?(\d{1,4}))?"
)
RELATIVE = re.compile(r"(?:\b(?:previous|last|prior)\b|最近|近|前)\s*(\d{1,4})")


FIRST = re.compile(
    r"\b(?:first|initial|opening) (?:report|entry|record|snapshot)\b|首条|第一条|最初的记录"
)
PREVIOUS = re.compile(
    r"\b(?:previous|last|prior) (?:report|entry|record|snapshot)\b|上(?:一)?条|上次|上份"
)
# Unresolved qualifiers are only a signal for retaining authorized text.
RISK = re.compile(
    r"\b(?:old|earlier|prior|before|original|previously|usual|same|then|baseline|history|historical|again|those|changed|change|compare|difference|versus|correction|pinned|approved|reference|back|since|last|previous|ago|initial|first|former|latter|second|penultimate|records?|entries|snapshot|versions?)\b"
    r"|以前|当时|上回|那|之前|先前|原来|老的|旧|上周|比较|对照|上次|差异|沿用|照常|基准|历史|记录|变更|最近|原文|审核|同样|第|前|倒数|上一"
)


def select(prompt, source, completed, *, cautious=False):
    """Return historical ordinals, or None to supply all remaining originals."""
    match = SOURCES.fullmatch(prompt)
    if not match or match[1] != source:
        raise PermissionError("source outside this fixture")
    if len(prompt) > 512:
        return None
    task = match[2].lower()
    wanted = set()
    for m in ABSOLUTE.finditer(task):
        indices = list(map(int, re.findall(r"\d+", m[1])))
        wanted.update(indices)
        if m[2]:
            if int(m[2]) < indices[-1] or int(m[2]) > completed:
                return None
            wanted.update(range(indices[-1], int(m[2]) + 1))
    for m in RELATIVE.finditer(task):
        if not 1 <= int(m[1]) <= completed:
            return None
        wanted.update(range(completed - int(m[1]) + 1, completed + 1))
    if FIRST.search(task):
        wanted.add(1)
    if PREVIOUS.search(task):
        wanted.add(completed)
    if len(wanted) > 6 or any(i < 1 or i > completed for i in wanted):
        return None
    if cautious:
        for pattern in (ABSOLUTE, RELATIVE, FIRST, PREVIOUS):
            task = pattern.sub(" ", task)
        if RISK.search(task):
            return None
    return tuple(sorted(wanted))

"""Second pass, developed on bank A. Only authorized, previously observed editions."""

import re

from .prefill import RISK, select

EDITION = re.compile(
    r"(?:\b(?:edition|version)(?: no\.?)?|版本号?为?|版次|第)\s*#?(\d{1,4})(?:\s*版)?"
)
CHECK = re.compile(r"checkpoint|sign[ -]?off|signed.off|approval|验收|审核|批准|基准")
PREDECESSOR = re.compile(r"predecessor|one before it|前一份|前一条|前一版")
SUCCESSOR = re.compile(r"successor|one after it|后一份|后一条|下一条|下一版")
PENULTIMATE = re.compile(
    r"penultimate|second.to.last|two (?:turns|steps) (?:ago|back)|倒数第?[二2]|上上|再往前"
)
PAIR = re.compile(
    r"(?:both|two) (?:most recent|preceding|previous|prior|last|complete editions immediately before)|(?:previous|last|past) two|(?:最近|近|前|相邻的)[两二]"
)
PREV = re.compile(
    r"(?:just|immediately) before (?:this|today)|(?:previous|prior|last) (?:file|reading|one|copy|manifest|reply|result)|上回|上一(?:次|份|版)|上期|上个"
)
NUMBER = re.compile(
    r"(?:\b(?:request|snapshot|file|reading|item|result|run|copy|report|receipt)s?(?: number)?|编号|序号)\s*#?(\d+)(?:\s*(?:and|与|和|、)\s*(\d+))?"
)


CUE = re.compile(
    r"append|attach|include|alongside|accompany|supply|older|preced|prior|former|recent|both|entire|verbatim|full|back|before|copy|archive|原|附|份|前|次|那|对照|上|同|当时|档|最新的两|一并|并排|两|补"
)


def lookup(prompt, texts, editions, *, backup=False):
    n = len(texts)
    if n != len(editions):
        raise PermissionError("unverified history")
    task = prompt.lower()
    found = select(re.sub(r"第\s*\d{1,4}\s*版", "版本", prompt), "one", n)
    if found is None:
        return None
    ids = set(found)
    for m in NUMBER.finditer(task):
        ids.update(int(x) for x in m.groups() if x)
    for m in EDITION.finditer(task):
        if m[0].startswith("第") and not m[0].endswith("版"):
            continue
        value = int(m[1])
        if editions.count(value) != 1:
            return None
        ids.add(editions.index(value) + 1)
    if CHECK.search(task) and n >= 2:
        pins = [i for i, t in enumerate(texts, 1) if "定为验收基准" in t]
        if len(pins) != 1:
            return None
        ids.update(pins)
    if SUCCESSOR.search(task):
        ids.update([x + 1 for x in ids])
    if PREDECESSOR.search(task):
        ids.update([x - 1 for x in ids])
    if PENULTIMATE.search(task):
        ids.add(n - 1)
    if PAIR.search(task):
        ids.update([n - 1, n])
    if PREV.search(task):
        ids.add(n)
    if backup and n >= 2 and (CUE.search(task) or RISK.search(task)):
        ids.update([n - 1, n])
        ids.update(i for i, t in enumerate(texts, 1) if "定为验收基准" in t)
    if len(ids) > 6 or any(i < 1 or i > n for i in ids):
        return None
    return tuple(sorted(ids))


# Bank C only. Distinguish a position in a field from a position in history.
FIELD = re.compile(
    r"(?:first|last|previous) (?:two|three|\d+) (?:digits|letters|characters|words)|[前后]\d+位",
    re.IGNORECASE,
)
ADJACENT = re.compile(
    r"紧随|紧跟|其后|后面的一|下一份|immediately after|right after|next (?:one|record|entry)|following (?:one|snapshot|record)"
)
EARLIER = re.compile(
    r"紧邻其前|紧靠它之前|之前的那一|immediately before (?:it|that)|preceding (?:that|it)"
)
RECENT = re.compile(
    r"上一个|上一笔|上轮|上一轮|前一次|前一回|上一期|最近一次|最近一份|\b(?:last|previous|prior|preceding|preceding full|most recent completed)\b"
)
PLURAL = re.compile(
    r"(?:两|二|2)(?:次|回|条|轮|期|份|版|笔)|(?:two|both|2) (?:prior|last|previous|most recent|preceding|latest)|(?:last|previous|prior|past) (?:2|two)"
)
UNRESOLVED = re.compile(
    r"之前的|先前|过去的|前面|刚才|那几|前两|最近|earlier|previously|recent|previous|preceding"
)


def selective(prompt, texts, editions):
    task = FIELD.sub("field", prompt)
    base = lookup(task, texts, editions)
    if base is None:
        return None
    n = len(texts)
    text = task.lower()
    ids = set(base)
    if ADJACENT.search(text):
        ids.update(i + 1 for i in base if i < n)
    if EARLIER.search(text):
        ids.update(i - 1 for i in base if i > 1)
    if n and RECENT.search(text):
        ids.add(n)
    if n >= 2 and (PLURAL.search(text) or (not ids and UNRESOLVED.search(text))):
        ids.update([n - 1, n])
    return tuple(sorted(ids)) if len(ids) <= 6 else None

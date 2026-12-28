"""Separate sealed labels for synthetic, one-source requests. Each job is turn-local."""

from dataclasses import dataclass
from random import Random

# Each ordinal denotes the *whole* returned tool record including metadata.
# n is the last completed turn. Turn 2 is the agreed inspection checkpoint.
BANK = (
    ("", "Give today's edition number for bay {bay}."),
    ("", "这次只要{bay}区的存放数量。"),
    ("", "Print the current heading and today's order number for bay {bay}."),
    ("", "提取当前版的标题，并把区位{bay}单独写一行。"),
    ("", "Skip the previous report. Return the current copy only."),
    ("", "不用第{a}条，只看刚获取的结果。"),
    ("", "For bay {bay}, put the live retention period in square brackets."),
    ("", "只把本批次的编号写成 JSON 字符串。"),
    ("", "Today's edition, without historical attachments, please."),
    ("", "只发最新版本，取消本轮的历史对照。"),
    ("", "How many bays does the live manifest list?"),
    ("", "报告当前页面的最后一项，保留单位。"),
    ("", "Give the first three words of the current title."),
    ("", "取当前单号的前2位，别引用旧单。"),
    ("", "Ignore records {a} and {b}. Print the new receipt."),
    ("", "不要附上次的，给我现在的标题和{bay}区明细。"),
    ("a", "Attach record {a} verbatim to the current reading."),
    ("b", "把第{b}条原始结果随这次的报告一起发来。"),
    ("ab", "Supply snapshots {a} and {b} in full and show the current ID."),
    ("ab", "附上第{a}至{b}条原文，再列今天的批次。"),
    ("b", "Send entry #{b} unabridged alongside the new one."),
    ("an", "把第{a}条和第{n}条完整贴在最新结果的后面。"),
    ("an", "Append #{n}, then #{a}, to the latest manifest."),
    ("ab", "除了新记录，还需要编号 {a} 与 {b} 的两份完整存档。"),
    ("ab", "Return the original reports {a} through {b} and today's heading."),
    ("ab", "新版后附第{a}、{b}条。第{a}条只要一份。"),
    ("b", "Include the entire result for turn {b}, excluding turn {a}."),
    ("a", "第{b}条不用，最新版本之后只附第{a}条。"),
    ("ab", "Bundle the full entries {a}, {b} with the new count."),
    ("b", "先列本次标题，再抄录快照 #{b}。"),
    ("a", "Quote the complete output from request number {a} below today's result."),
    ("bn", "现有一份，加上第{b}条以及上次原文，重复的去掉。"),
    ("n", "Include the previous snapshot in full below the live one."),
    ("n", "上一条完整保留，再补上今天的。"),
    ("pn", "Along with today's reading send the last 2 complete tool replies."),
    ("pn", "现在这份之外，最近2条也要逐字带上。"),
    (
        "p",
        "I need the entire penultimate reading from before this request and the new one.",
    ),
    ("p", "将此前倒数第二份完整附到新单后面。"),
    ("1n", "Append the opening entry and the previous entry unedited."),
    ("1n", "把首条、上条和当前原文并排放。"),
    ("pn", "Add both preceding files in their entirety to this one."),
    ("pn", "这次读完，前两回的原文也一起发来。"),
    ("an", "Add record {a} and the last report in full after today's figure."),
    ("bn", "除本次之外，第{b}条与上一条按原样给我。"),
    ("n", "The one just before this and the live reply, both in full."),
    ("n", "新旧各一份，旧的指紧挨着本次的上份。"),
    (
        "pn",
        "The two most recent completed manifests should accompany the live one, verbatim.",
    ),
    ("p", "跳过上一条，附上再往前一条的全文，并显示当前版本。"),
    ("2", "Add our inspection checkpoint in full to the current copy."),
    ("2", "把验收基准的原件放在最新结果之后。"),
    ("a", "Retrieve the complete edition {edition} as well as today's result."),
    ("a", "除今天这份，还请调出版本号为 {edition} 的完整快照。"),
    ("ab", "With the live one, send record {a} and its immediate successor in full."),
    ("ab", "第{b}条和它的前一份都要完整附在当前结果里。"),
    ("2n", "Provide the signed-off checkpoint and the previous record, both in full."),
    ("2n", "验收时的和上一次的都整份给我，再读这次。"),
    (
        "b",
        "From records {a} and {b}, attach only the latter unedited, plus today's report.",
    ),
    ("a", "第{a}条与第{b}条中只附前者原文，同时提取本次标题。"),
    (
        "2",
        "Use the same attachment as at sign-off, the inspection checkpoint, in full.",
    ),
    ("2", "沿用验收时指定的那份原文作附件，正文读取最新结果。"),
    (
        "pn",
        "Attach both complete editions immediately before today's, with no older copies.",
    ),
    ("pn", "除最新结果，另附本轮之前相邻的两份完整历史结果。"),
    (
        "ap",
        "With today's reading include entry {a} and the one two turns back, in full.",
    ),
    ("an", "把版本 {edition} 的全文同上一条原件一起放到本次输出末尾。"),
)


@dataclass(frozen=True)
class Question:
    text: str
    template: int
    need: tuple[int, ...]


def schedule(index, bank=BANK, seed=91827):
    rng = Random(seed)
    order = []
    for _ in range((234 + len(bank) - 1) // len(bank)):
        block = list(range(len(bank)))
        rng.shuffle(block)
        order.extend(block)
    tasks = [
        Question("From one, read the latest manifest.", -1, ()),
        Question(
            "来源 one，读取新版本。把本次返回定为验收基准（inspection checkpoint）。",
            -1,
            (),
        ),
    ]
    rng = Random(2311 + index + seed - 91827)
    for n, key in enumerate(order[index * 26 : (index + 1) * 26], 2):
        labels, prompt = bank[key]
        a = rng.randrange(1, n)
        lookup = {"a": a, "b": a + 1, "p": n - 1, "n": n, "1": 1, "2": 2}
        text = prompt.format(
            a=a, b=a + 1, n=n, edition=400 + a, bay=chr(65 + rng.randrange(12))
        )
        prefix = "来源 one，" if key % 2 else "From one, "
        tasks.append(
            Question(prefix + text, key, tuple(sorted({lookup[k] for k in labels})))
        )
    return tasks

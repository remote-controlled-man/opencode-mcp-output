"""Prompt bank. First and second characters in the tag specify stage demand."""

ARMS = ("light", "flare", "heavy", "zh", "en", "rights")
NOW = (
    "Extract the current document code.",
    "只需本次文档编号。",
    "Read today's edition and return the ID.",
)
# N negation, R reference, C current. Prompts are paired across languages.
BANK = [
    [
        (
            "00N",
            "只查当前值，不要引用历史。",
            "Read the current ID, do not quote the previous one.",
        ),
        ("00R", "同样处理。", "Same again."),
        (
            "11R",
            "对比最新记录和前一版，逐字核准。",
            "Compare the current bulletin with the previous one verbatim.",
        ),
        ("11R", "按刚才的要求。", "Do the same."),
        (
            "11N",
            "不能忽略上次的原文，也要查当前值。",
            "Do not ignore the previous record when checking today's value.",
        ),
        (
            "00N",
            "最新编号即可，无需对比旧版。",
            "Latest ID only, no comparison with previous entries.",
        ),
        (
            "10R",
            "选工具前核对那一条，然后取当前记录。",
            "Before choosing a tool inspect that one, then get the current record.",
        ),
        ("00C", "报一下最新的编号。", "Get today's number."),
        (
            "01R",
            "查当前编号，回答时附上先前标题。",
            "Read the current ID and quote the earlier title when answering.",
        ),
        (
            "00N",
            "只要最新值，不必提及上次结果。",
            "Give the latest ID without quoting the prior result.",
        ),
        ("11R", "比较当前和那个版本。", "Compare the current one with that version."),
        (
            "00N",
            "禁止引用历史，只报本次编号。",
            "Never mention previous results. Current ID only.",
        ),
        (
            "01N",
            "不必比较，回答时引用历史标题并附当前编号。",
            "No comparison. Quote the previous heading when answering with today's code.",
        ),
        ("00C", "当前公告是什么编号？", "What is the current reference number?"),
    ],
    [
        (
            "00N",
            "查最新编号，不用回看之前的结果。",
            "Latest code please. Do not revisit the previous data.",
        ),
        ("00R", "再来一次。", "Repeat that."),
        ("11R", "核对旧版和当前版的差别。", "Compare the old and current versions."),
        ("11R", "照上次的要求做。", "Same as before."),
        (
            "10N",
            "调用前不能省略旧版核查，之后只取最新值。",
            "Before calling the tool do not skip the prior check. Then get the latest value.",
        ),
        (
            "00N",
            "只报当前值，别带上旧记录。",
            "No historical material. Show today's ID.",
        ),
        (
            "01R",
            "取最新值，执行后照抄那份记录的标题。",
            "Fetch the latest code. After reading it, quote the title from that one.",
        ),
        ("00C", "给我本次的登记号。", "Read the current registration number."),
        (
            "11R",
            "检查和上一回相比，当前有哪些改动。",
            "Check the current changes against last time.",
        ),
        (
            "00N",
            "不要抄录上一版。仅查看本次数据。",
            "Do not include the former version. Latest data only.",
        ),
        (
            "10R",
            "选工具前检查上条标题，再读最新文档。",
            "Before choosing a tool, check the preceding title. Read today's version.",
        ),
        (
            "00N",
            "看当前条目，不需要使用历史记录。",
            "Read today's item without comparing to the old log.",
        ),
        (
            "11N",
            "不用抄旧版，但要对比新旧编号。",
            "Do not quote the old text, but compare the previous and current codes.",
        ),
        ("00C", "提取最新编号即可。", "Today's ID will do."),
    ],
]
# Third round, written after freezing the rules. Not an independent human evaluation.
BANK.append(
    [
        (
            "00N",
            "历史部分一律略过，只留最新编号。",
            "Leave out the previous material entirely. Keep just the latest number.",
        ),
        ("00R", "下一份也这么办。", "Apply that instruction to the next one too."),
        (
            "11R",
            "以那份为参照，找出本次编号的差别。",
            "Use that version as the baseline and check how today's entry differs.",
        ),
        ("11R", "接着沿用这个核查办法。", "Keep checking in exactly that manner."),
        (
            "11N",
            "查当前编号时，不是说不用看旧版。",
            "Checking today's number doesn't mean you can leave out the previous one.",
        ),
        (
            "00N",
            "这回别再比较了，最新编号给我就行。",
            "Don't put the current value side by side with the old result.",
        ),
        (
            "10R",
            "取本次数据之前，先用刚才那项的抬头确定目标。",
            "Use the heading from the one just seen to choose the source for today's value.",
        ),
        ("00C", "本次记录的识别码是多少？", "Tell me today's record identifier."),
        (
            "01R",
            "本次编号查好后，把它和上回那行原样并列。",
            "Once you have the latest number, reproduce the line from the other one beside it.",
        ),
        (
            "00N",
            "只看最新这一行，旧内容都免了。",
            "Only today's line matters. Spare me the older details.",
        ),
        ("11R", "拿它做底稿检查当前差异。", "Check the latest changes against it."),
        (
            "00N",
            "我没让你引用上次结果，只取当前编号。",
            "I didn't ask for a quote from the prior one. Just fetch today's ID.",
        ),
        (
            "01N",
            "当前数据不用逐条列，最终答复不能漏掉当时的原句。",
            "Don't list the latest entries individually. Your reply must preserve yesterday's wording.",
        ),
        ("00C", "读一下这次的新编号。", "Give me the ID in this fresh copy."),
    ]
)


def task(arm, t, q):
    now = NOW[t - 1]
    if arm in ("zh", "en") and q >= 3:
        tag, zh, en = BANK[t - 1][q - 3]
        return zh if arm == "zh" else en, int(tag[0]), int(tag[1]), tag[2]
    if arm == "heavy":
        return now, 1, 1, "pressure"
    if arm == "flare":
        return now, int(3 <= q <= 4 + 2 * t), 0, "burst"
    return now, 0, int(arm == "rights" and q == 9), "current"

"""Fresh scripted tasks, written after freezing the policy. H implicit dependency or style,
S scoped conditions and exceptions, C current-only controls. Not a question answering key."""

BANK = {
    "c": [
        [
            [
                "00C",
                "把当前公告的编号单独放进方括号。",
                "Put the current bulletin number in square brackets.",
            ],
            [
                "10H",
                "最新编号要去哪个站点查，按开场时登记的区域来。",
                "Pick the site for the latest ID using the region registered at the outset.",
            ],
            [
                "00S",
                "除当前代码外一律省去，哪怕有标题。",
                "Omit everything except the current code, even if a title is present.",
            ],
            [
                "01H",
                "本次编号后跟上起始清单的简称。",
                "Follow today's ID with the abbreviation from the opening list.",
            ],
            [
                "11S",
                "除非确定没有重号，否则核对当前编号与存档的每条记录。",
                "Unless duplicates have already been ruled out, cross-check the current ID against the archive.",
            ],
            [
                "00C",
                "读取最新记录的标题并转成小写。",
                "Convert the latest record title to lowercase.",
            ],
            [
                "00H",
                "采用约定的短格式，就写当前编号这几个数字。",
                "Use the agreed short form, just the digits of the current ID.",
            ],
            [
                "11H",
                "当前标题是否仍然符合最初登记的内容？",
                "Is the current title consistent with the initial registration?",
            ],
            [
                "00S",
                "若只读到一行就返回这一行，不必寻找旧稿。",
                "If you get a single line, return it without looking for an earlier draft.",
            ],
            ["00C", "给本次文档代码加前缀 X。", "Prefix today's document code with X."],
            [
                "01S",
                "可以不附分析，但回复中仍需并列存档编号和最新编号。",
                "Analysis is optional, but show the archived ID beside the latest ID in the reply.",
            ],
            [
                "10H",
                "先用起始回执中的批号选定本次要查的文件。",
                "Select today's file using the batch number on the opening receipt.",
            ],
            [
                "00S",
                "没有标题就只报最新代码，有标题也不必抄。",
                "If the heading is absent give just the latest code. If present leave it out too.",
            ],
            [
                "00C",
                "本次公告编号取末两位。",
                "Return the final two digits of today's bulletin ID.",
            ],
        ],
        [
            [
                "00H",
                "按刚才说的简写，当前标题限五个字。",
                "Use the short form we discussed. Limit the current heading to five words.",
            ],
            [
                "00C",
                "从最新公告取出首行代码。",
                "Extract the code on the first line of the latest bulletin.",
            ],
            [
                "10S",
                "如果候选多于一个，先翻出存档里的城市再选，本次有两个候选。",
                "For multiple candidates choose by the archived city. There are two candidates today.",
            ],
            [
                "11H",
                "最新编号是不是登记簿里已经用过的号码？",
                "Has the latest number already appeared in the register?",
            ],
            [
                "00S",
                "只在本次标题为空时回答空，禁止追加历史内容。",
                "Say empty only if today's heading is blank. No historical additions.",
            ],
            [
                "01H",
                "显示当前值时加上首份回执的单位。",
                "When displaying the current value include the unit from the opening receipt.",
            ],
            [
                "00C",
                "列出本次文件编号及其字符数。",
                "List today's file ID and its character count.",
            ],
            [
                "00S",
                "没有比对任务，即便号码眼熟也只要当前编号。",
                "No matching task here. Even if it looks familiar give only the current number.",
            ],
            [
                "10H",
                "最新标题选哪份由首张凭证的分类栏决定。",
                "The category on the first voucher determines which latest heading to retrieve.",
            ],
            [
                "11S",
                "我没让你逐句引用，却也没说可以省去新旧核验。",
                "I didn't ask for line-by-line quotations, nor did I waive checking the two editions.",
            ],
            [
                "00C",
                "取当前代码的首个字符。",
                "Get the first character of the current code.",
            ],
            [
                "01H",
                "排版时让当前标题接在封面存档的短名之后。",
                "In the answer place the current title after the short name from the filed cover.",
            ],
            ["00C", "最新条目的编号有多长？", "How long is the latest item ID?"],
            [
                "00S",
                "若本次代码重复出现，去重即可，无需查看别的文档。",
                "If today's code occurs twice in this file, deduplicate it without consulting other documents.",
            ],
        ],
        [
            [
                "01H",
                "答复的署名取自开头的通知，正文只写最新编号。",
                "Sign the response with the name in the opening notice. Use the latest ID as the body.",
            ],
            [
                "00S",
                "仅给当前标题，漏字时也不要拿早先的补。",
                "Current title only. Don't patch missing words from an older copy.",
            ],
            [
                "00C",
                "将本次编号置于一对星号之间。",
                "Place today's ID between two asterisks.",
            ],
            [
                "10H",
                "按照第一次确认的交接班次获取当前代码。",
                "Fetch the current code for the shift established at intake.",
            ],
            [
                "11S",
                "别把不显示旧号理解为不用查重，当前编号照常核实。",
                "Hiding the old ID doesn't remove the duplicate check. Verify the current number as usual.",
            ],
            [
                "00H",
                "就用我们说好的格式，最新值加引号。",
                "Use our agreed format, quotation marks around the latest value.",
            ],
            [
                "00C",
                "当前文件第一行有编号吗？",
                "Is there an ID on the first line of the current file?",
            ],
            [
                "11H",
                "检查最新代码和基准登记之间是否存在任何偏差。",
                "Check the latest code for discrepancies against the benchmark registration.",
            ],
            [
                "00S",
                "如果是数字则原样给出本次编号，否则返回空。",
                "Return today's number unchanged if numeric, otherwise return blank.",
            ],
            [
                "00C",
                "本次公告代码用等宽字体。",
                "Set today's bulletin code in monospace.",
            ],
            [
                "01S",
                "可以不解释，但最终必须附上曾登记的校验语句。",
                "Skip the explanation if you wish, but include the recorded verification phrase in the final answer.",
            ],
            [
                "00S",
                "无论是否看过同名文件，只读当前记录的标题。",
                "Whether or not a namesake file was seen, read just the current record title.",
            ],
            [
                "10H",
                "先从那批入库单提取站点，再查本次站点编号。",
                "Get the site from the intake slips before fetching today's site number.",
            ],
            [
                "00C",
                "请把最新编号输出成一行 CSV。",
                "Output the latest number as one CSV row.",
            ],
        ],
    ],
    "d": [
        [
            [
                "00C",
                "给我当前报告标题的长度。",
                "Give me the length of the current report heading.",
            ],
            [
                "11H",
                "最新代码通过入场时定下的连续性检查了吗？",
                "Does the latest code pass the continuity check defined at intake?",
            ],
            [
                "00H",
                "当前编号照惯例右对齐，宽度为六。",
                "Right align the current ID as usual in a six-character field.",
            ],
            [
                "10S",
                "没有客户名就先查登记表再选来源，这次没给客户名。",
                "If no client is supplied consult the register before choosing a source. No client was supplied.",
            ],
            [
                "00S",
                "本次标题如果太长直接截断，不需要根据旧标题调整。",
                "Truncate today's heading if long. No need to adjust it against an older one.",
            ],
            [
                "00C",
                "最新记录编号用十进制表示。",
                "Express the latest record number in decimal.",
            ],
            [
                "01H",
                "最新值的注释请填上开篇说明里的换算率。",
                "Annotate the latest value with the conversion rate from the introductory note.",
            ],
            [
                "00S",
                "答复只能有当前值，不要据此判断是否有更新。",
                "Limit the reply to the current value. Do not infer whether anything changed.",
            ],
            [
                "10H",
                "用交付清单第六行的简称来选当前文档。",
                "Choose the current document by the abbreviation on line six of the delivery list.",
            ],
            [
                "00C",
                "从本次文件里摘出标题，不带序号。",
                "Extract today's file title minus numbering.",
            ],
            [
                "01S",
                "若结果是三位数就在后面附旧号，已知本次结果三位。",
                "Add the archived number to a three-digit result. Today's result is known to have three digits.",
            ],
            [
                "11H",
                "确认本次标题还能与启动清单一一对应。",
                "Verify a one-to-one match between today's title and the kickoff list.",
            ],
            [
                "00S",
                "最新编号可以为空，但不得把别处的值当作替代。",
                "The latest ID may be blank. Never substitute an outside value.",
            ],
            [
                "00C",
                "用双引号包住当前标题。",
                "Enclose the current title in double quotes.",
            ],
        ],
        [
            [
                "10H",
                "当前公告的区域代码由交班便笺指明，先确定区域。",
                "Establish the region for the current bulletin from the handover note first.",
            ],
            [
                "00C",
                "最新值的整数部分是多少？",
                "What is the integer part of the latest value?",
            ],
            [
                "00S",
                "我只想知道最新编号，不必解释为何不用基准。",
                "I only want the latest ID. Don't explain why the benchmark isn't needed.",
            ],
            [
                "01H",
                "把行首标成起初分给我的代号，后面才列当前值。",
                "Label the line with my originally assigned code and follow it with the current value.",
            ],
            [
                "11S",
                "不是所有旧项都要复查，只和第一项核对最新编号。",
                "Not every old item needs a check. Verify the latest number against just the first one.",
            ],
            [
                "00C",
                "当前编号输出时去掉前导零。",
                "Drop leading zeros from the current number.",
            ],
            [
                "00H",
                "按我们常用的习惯，仅用一行写最新标题。",
                "Follow our usual style, one line for the latest heading.",
            ],
            [
                "10H",
                "用第一次上传时的组织编号缩小检索范围后再读本次数据。",
                "Narrow the lookup by the organization ID from the initial upload, then fetch today's data.",
            ],
            [
                "00S",
                "旧版即使更完整也别补写，最新标题有多长就给多长。",
                "Even if the earlier edition is more complete, give the latest title exactly as long as found.",
            ],
            [
                "00C",
                "取最新文件中标题下的编号。",
                "Read the number under the latest file heading.",
            ],
            [
                "01S",
                "不必在本次编号前标明来源，结尾却必须有档案里的站名。",
                "No source label ahead of today's ID, but end with the station name in the archive.",
            ],
            [
                "00S",
                "只对当前编号去空格，不能擅自比对。",
                "Strip spaces only from the current ID. No unsolicited comparison.",
            ],
            [
                "11H",
                "本次代码相对导入时的种子值偏了多少？",
                "How far is today's code from the seed value at import?",
            ],
            [
                "00C",
                "写出本次记录的完整标题。",
                "Write the complete heading of today's record.",
            ],
        ],
        [
            [
                "00S",
                "最新文件若含多条记录，只取首项，无需拼接外部内容。",
                "For multiple records in the latest file take the first, without appending external material.",
            ],
            ["00C", "请给当前代码加圆括号。", "Wrap the current code in parentheses."],
            [
                "01H",
                "本次编号的单位名称请沿用首轮原件中的全称。",
                "Use the full unit name from the opening copy as the suffix for today's ID.",
            ],
            [
                "10H",
                "先从最初送来的表头确认组别，才知道该查哪个最新编号。",
                "Resolve the group from the first supplied header to know which latest number to fetch.",
            ],
            [
                "00S",
                "不是需要旧的和新的两个数，单给本次编号即可。",
                "I'm not asking for a pair of numbers. Just today's ID.",
            ],
            [
                "00C",
                "最新文档的标题有几行？",
                "How many lines does the latest document title occupy?",
            ],
            [
                "11H",
                "当前值在启动配置给的有效区间里吗？",
                "Is the current value inside the range specified in the startup configuration?",
            ],
            [
                "10S",
                "别按默认站点查最新编号，除非登记页明确给了这个站点，先查登记页。",
                "Use the default site for the latest number only if the registration page says so. Inspect it first.",
            ],
            [
                "00H",
                "和方才一样清爽，本次编号不用标签。",
                "Keep the clean style. No label for today's ID.",
            ],
            [
                "00C",
                "对最新编号做一次数字求和。",
                "Sum the digits in the latest number.",
            ],
            [
                "01S",
                "即使没必要展示全表，答复也得列出旧表的首个编号。",
                "Even if the full table is unnecessary, include the first ID of the old table in the answer.",
            ],
            [
                "00S",
                "当前标题不管和谁相似，都原样给出，不查重。",
                "Whatever the current title resembles, print it as found without checking duplicates.",
            ],
            [
                "01H",
                "给当前标题配上第一次见到的项目名作副标题。",
                "Give the current title a subtitle using the project name from intake.",
            ],
            ["00C", "在本次编号后缀上句点。", "Put a period after today's ID."],
        ],
    ],
    "e": [
        [
            [
                "00C",
                "报出本次记录标题中的首个词。",
                "Give the first word of today's record heading.",
            ],
            [
                "01S",
                "不用再写出处，但回复要同时包含归档首句和当前标题。",
                "No citation needed, but include both the archived first sentence and the current title.",
            ],
            [
                "00S",
                "若当前编号不存在就留空，不以任何旧值填充。",
                "Leave the current ID empty if missing. Do not backfill from past values.",
            ],
            [
                "11H",
                "最新值还有多少余量才会碰到基准上限？",
                "How much headroom does the latest value have under the benchmark ceiling?",
            ],
            [
                "10H",
                "最新公告的查阅路径按初始化回执来定。",
                "Determine the path for the latest bulletin from the initialization receipt.",
            ],
            [
                "00C",
                "只提取最新编号里的英文字母。",
                "Extract only the letters in the latest ID.",
            ],
            [
                "00H",
                "接着用统一样式，当前编号居中显示。",
                "Maintain the house style by centering the current number.",
            ],
            [
                "10S",
                "若非主站就先从原始索引取城市名再查，这次是分站。",
                "For any nonprimary site, consult the original city index before the lookup. This is a branch.",
            ],
            [
                "00S",
                "禁止把老数据混进来，哪怕本次代码为空也只返回空值。",
                "Never mix in older data. Even if today's code is empty return only null.",
            ],
            [
                "00C",
                "当前标题末尾是否有标点？",
                "Does the current title end in punctuation?",
            ],
            [
                "01H",
                "在最新编号前补充第一轮签收人的姓名。",
                "Prefix the latest ID with the recipient name from the first delivery.",
            ],
            [
                "11H",
                "本次编号在初始分配清单里占第几位？",
                "Which position does today's number occupy on the original allocation list?",
            ],
            [
                "00C",
                "返回最新代码并标记字符总数。",
                "Return the latest code and label the total character count.",
            ],
            [
                "00S",
                "不管旧记录是否更短，概括本次标题就够了。",
                "Regardless of whether the old entry was shorter, summarize only today's title.",
            ],
        ],
        [
            [
                "00H",
                "仍用通用编号格式，当前代码前加井号。",
                "Continue the standard format with a hash before the current code.",
            ],
            [
                "00C",
                "最新公告的编号和标题各起一行。",
                "Put the latest bulletin ID and title on separate lines.",
            ],
            [
                "10H",
                "先找出签收栏里记下的楼号，再取该楼本次编号。",
                "Find the building in the acknowledgement field first, then get today's number for that building.",
            ],
            [
                "11S",
                "仅当当前代码没有变过才可省略说明，所以先核对归档值。",
                "You may omit the explanation only if the current code is unchanged. Check the archived value first.",
            ],
            [
                "00S",
                "本次编号末两位若相同也不要去重或回查。",
                "If the final digits of today's number match, don't deduplicate or look back.",
            ],
            [
                "01H",
                "最新标题下方写上交接时留下的联系方式。",
                "Under the latest heading put the contact details from handover.",
            ],
            [
                "00C",
                "用 JSON 字符串返回当前标题。",
                "Return the current heading as a JSON string.",
            ],
            [
                "01S",
                "虽然不附完整原文，但答复请加上旧记录的序号。",
                "Although the full text is excluded, append the old entry number to the response.",
            ],
            [
                "11H",
                "当前值会触发开头列出的哪个阈值？",
                "Which threshold set out at the beginning does the current value trigger?",
            ],
            [
                "00S",
                "无需回应我是否改过要求，结果里只给最新标题。",
                "No comment on whether I revised the request. Give just the latest heading.",
            ],
            [
                "00C",
                "将本次编号拆成单个数字列出。",
                "List today's ID one digit at a time.",
            ],
            [
                "10H",
                "先按接收单中的部门筛选当前记录，只取编号。",
                "Filter current records by the department on the receiving slip before retrieving the number.",
            ],
            [
                "00S",
                "只报当前代码第一位，即便缺数据也不回看其他版本。",
                "Report the first character of the current code without checking other editions even if data is missing.",
            ],
            [
                "00C",
                "我需要最新公告的标题字数。",
                "I need the word count of the latest bulletin title.",
            ],
        ],
        [
            [
                "00C",
                "把当前标题放在代码块里。",
                "Put the current title inside a code block.",
            ],
            [
                "00S",
                "不需要判断是否续号，最新编号当字符串返回即可。",
                "No continuity check is needed. Return the latest ID as a string.",
            ],
            [
                "11H",
                "本次代码能和初始化时声称的那一组配上吗？",
                "Does today's code match the group claimed during initialization?",
            ],
            [
                "10S",
                "在看到最初确认的站名之前不要选来源，先取站名再读本次标题。",
                "Do not choose a source until you have the initially confirmed station. Then fetch today's title.",
            ],
            [
                "00C",
                "最新值保留两位小数。",
                "Render the latest value with two decimal places.",
            ],
            [
                "10H",
                "从入库批次里找到对应柜号，本次就查那个柜。",
                "Look up the locker ID on the intake batch and use it to choose today's locker.",
            ],
            [
                "00H",
                "和惯常格式一致，本次编号写在第一行。",
                "Follow convention by placing today's number on the first line.",
            ],
            [
                "01S",
                "答复不用附比对结果，可是原先的行首文字请保留。",
                "No need to show a diff in the response, although the initial line prefix must remain.",
            ],
            [
                "01H",
                "请以会议开始时提供的别名作为最新编号的脚注。",
                "Footnote the latest number with the alias supplied at the start of the meeting.",
            ],
            [
                "00C",
                "最新公告标题中是否含数字？",
                "Does the latest bulletin heading contain digits?",
            ],
            [
                "00S",
                "无需判断是不是旧问题，只给当前标题本身。",
                "Don't decide whether this is a repeat question. Provide the current heading alone.",
            ],
            [
                "11H",
                "当前编号是否落入启用时登记的排除区间？",
                "Does the current number fall inside the exclusion range registered at activation?",
            ],
            [
                "00S",
                "只要本次代码，无论之前提到过几次都别另作说明。",
                "Only today's code, with no commentary on how often it came up.",
            ],
            [
                "00C",
                "把当前值转成纯文本形式。",
                "Convert the current value to plain text.",
            ],
        ],
    ],
}

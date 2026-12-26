"""Fresh bilingual requests. F means local formatting, D or O requires historical data."""

BANK = {
    "h": [
        [
            [
                "00F",
                "请把最新记录标题放进方括号。",
                "Wrap the latest record heading in square brackets.",
            ],
            [
                "00C",
                "来源 one，返回当前文件代码。",
                "From one, give the current file code.",
            ],
            [
                "01D",
                "当前编号放到封面指定的括号中。",
                "Wrap the latest ID in the brackets specified on the opening slip.",
            ],
            [
                "00F",
                "本次通知号码取末三位。",
                "Show the last three digits of today's notice number.",
            ],
            [
                "00F",
                "给最新报告编号加前缀 QA。",
                "Prefix the latest report ID with QA.",
            ],
            [
                "10D",
                "根据入场记录的页签选路径，再将当前标题转成大写。",
                "Choose a path by the intake tab and uppercase the current title.",
            ],
            [
                "00C",
                "只需当前报告的标题即可。",
                "Give only the current report heading.",
            ],
            [
                "00F",
                "来源 one，用双引号包住最新文档标题。",
                "From one, enclose the latest document title in double quotes.",
            ],
            [
                "00F",
                "请把当前识别码转成小写。",
                "Convert the current identifier to lowercase.",
            ],
            [
                "01D",
                "把本次编号和签收联登记的后缀组合成 JSON。",
                "Return the current ID with the suffix on the opening receipt as JSON.",
            ],
            [
                "00F",
                "给我本次文件标题的长度。",
                "Give me the length of the current file heading.",
            ],
            [
                "00F",
                "请以六位补零形式输出当前编号。",
                "Pad the current ID to six digits with zeroes.",
            ],
            [
                "11D",
                "从最早清单指定的站点取最新代码，再把它接在清单首行后。",
                "Use the portal listed at intake and put the latest code after the first roster entry.",
            ],
            [
                "00F",
                "给当前公告编号加圆括号。",
                "Put the current bulletin ID in parentheses.",
            ],
        ],
        [
            [
                "00C",
                "来源 one，给出最新页面的识别码。",
                "From one, display the latest page identifier.",
            ],
            [
                "00F",
                "输出当前标题并换成小写字母。",
                "Output the current heading in lower case.",
            ],
            [
                "00F",
                "本次文件代码取前两位。",
                "Get the first two characters of the current file code.",
            ],
            [
                "01D",
                "给当前编号加前缀，前缀用首个站点的缩写。",
                "Prefix the current number with the short name on the opening sheet.",
            ],
            [
                "00F",
                "把当前报告标题放在代码块里。",
                "Put the current report title inside a code block.",
            ],
            ["00C", "最新文档的号码即可。", "Show only the latest document number."],
            [
                "10D",
                "检索入口按建档时的顺序选，取最新代码的首个字符。",
                "Choose an endpoint by the intake ranking and get the first character of the latest code.",
            ],
            [
                "00F",
                "用双引号包住本次记录代码。",
                "Enclose the current record code in double quotes.",
            ],
            [
                "00F",
                "来源 one，给当前报告代码加后缀 Z。",
                "From one, suffix the current report code with Z.",
            ],
            [
                "01D",
                "按照第一封信给出的位数截短当前编号。",
                "Shorten the latest number to the length specified in the first letter.",
            ],
            [
                "00F",
                "当前公告的编号取末四位。",
                "Give the final four digits of the current bulletin ID.",
            ],
            [
                "00F",
                "将本次文档标题转成大写。",
                "Convert the current document heading to upper case.",
            ],
            [
                "01D",
                "列出最新编号，用签收时登记的别名作 JSON 键。",
                "Return the latest number under the JSON key chosen on receipt.",
            ],
            [
                "00F",
                "请把最新标题变成每词首字母大写。",
                "Capitalize each word in the latest title.",
            ],
        ],
        [
            [
                "00F",
                "来源 one，返回最新记录的标题长度。",
                "From one, report the length of the latest record title.",
            ],
            [
                "01D",
                "请把当前文件代码放在最早报表标题后。",
                "Put the current file code after the heading of the initial report.",
            ],
            ["00C", "仅报最新通知的编号。", "Only the latest notice number."],
            [
                "00F",
                "给本次公告代码加前缀 V2。",
                "Prefix the current bulletin code with V2.",
            ],
            [
                "00F",
                "将当前报告的标题放在方括号里。",
                "Place the current report heading in square brackets.",
            ],
            [
                "10D",
                "首张通告里机构名的首字母决定查询当前编号的站点。",
                "Choose a site for the current ID by the first letter of the opening notice's agency.",
            ],
            [
                "00F",
                "提取当前文档代码的首个字符。",
                "Get the first character of the current document code.",
            ],
            [
                "00C",
                "来源 one，输出本次记录的标题。",
                "From one, return today's record heading.",
            ],
            [
                "00F",
                "当前文档标题的字数。",
                "Give the word count of the current document title.",
            ],
            [
                "01D",
                "在本次编号末尾加上初始工单的末两位。",
                "Append the last two digits of the intake ticket to the current number.",
            ],
            [
                "00F",
                "把最新文件的标题置于一对星号之间。",
                "Place the latest file title between two asterisks.",
            ],
            [
                "00F",
                "最新记录数值保留三位小数。",
                "Round the latest record value to three decimal places.",
            ],
            [
                "01D",
                "将最新记录标题转成首封通知规定的大小写。",
                "Convert the latest record heading to the case prescribed in the opening notice.",
            ],
            [
                "00F",
                "把当前通知标题放进方括号。",
                "Wrap the current notice title in square brackets.",
            ],
        ],
    ],
    "i": [
        [
            [
                "00C",
                "请给出当前公告的识别码。",
                "Please give the current bulletin identifier.",
            ],
            [
                "00F",
                "请把当前文件标题转成小写。",
                "Convert the current file heading to lowercase.",
            ],
            [
                "00C",
                "来源 one，显示最新通知编号。",
                "From one, display the latest notice number.",
            ],
            [
                "00F",
                "把本次报告编号放进方括号。",
                "Put today's report ID in square brackets.",
            ],
            [
                "01O",
                "定个排版约定，短答末尾附上初始收条的仓号。先查当前代码。",
                "Our house rule is to add the warehouse number from the opening receipt. Give the latest code.",
            ],
            ["01O", "返回本次文件的登记号。", "Show today's file ID."],
            [
                "01O",
                "来源 one，只需当前公告的标题。",
                "From one, only the current bulletin heading.",
            ],
            ["01O", "请列出当前记录的号码。", "Please list the current record number."],
            ["01O", "只给出本次标题即可。", "Give the latest heading only."],
            [
                "01O",
                "把本次识别码转成大写。",
                "Convert today's identifier to uppercase.",
            ],
            [
                "00C",
                "取消刚才的附加要求，本次只报单个文件编号。",
                "Cancel the extra warehouse field now. Report only the latest file ID.",
            ],
            [
                "00F",
                "把当前报告号码放进方括号。",
                "Put the current report number in square brackets.",
            ],
            [
                "00C",
                "来源 one，提供最新页面标题。",
                "From one, provide the latest page title.",
            ],
            [
                "00F",
                "给本次公告识别码加后缀 R。",
                "Suffix today's bulletin identifier with R.",
            ],
        ],
        [
            [
                "00F",
                "来源 one，本次文档代码取末两位。",
                "From one, give the last two characters of the current document code.",
            ],
            ["00C", "请写出最新文件代码。", "Please print the latest file code."],
            [
                "00F",
                "把最新记录的编号放进方括号。",
                "Put the latest record number in square brackets.",
            ],
            ["00C", "给出最新公告的号码。", "Give the latest bulletin number."],
            [
                "01O",
                "统一在短答开头写最初委托单的部门号。先列当前标题。",
                "Use the department ID on the intake request in all replies. List the current heading.",
            ],
            ["01O", "请返回最新通知的代码。", "Please return the latest notice code."],
            [
                "01O",
                "来源 one，给出当前报告的数值。",
                "From one, give the current report value.",
            ],
            [
                "01O",
                "仅显示最新公告的识别码。",
                "Display only the latest bulletin identifier.",
            ],
            ["01O", "当前文档的标题即可。", "The current document title only."],
            ["01O", "把本次编号转成小写。", "Convert today's ID to lower case."],
            [
                "00C",
                "部门号不再附加。现在单列这份报告的编号。",
                "Retire the department field. Give only this report's number now.",
            ],
            ["00C", "提供本次页面标题。", "Provide today's page heading."],
            [
                "00F",
                "给当前记录识别码加前缀 ID。",
                "Prefix the current record identifier with ID.",
            ],
            [
                "00C",
                "来源 one，提取最新文档标题。",
                "From one, extract the latest document heading.",
            ],
        ],
        [
            [
                "00C",
                "请只给出当前文件号码。",
                "Please give only the current file number.",
            ],
            [
                "00F",
                "将最新页面标题转成小写。",
                "Convert the latest page title to lowercase.",
            ],
            [
                "00C",
                "来源 one，提取本次报告代码。",
                "From one, extract the current report code.",
            ],
            [
                "00F",
                "把本次记录标题放进方括号。",
                "Put the current record title in square brackets.",
            ],
            [
                "01O",
                "咱们这里的短答，收尾都写上开票联的摊位号。现在先给最新代码。",
                "Around here short answers end with the booth number on the opening invoice. Start with the latest code.",
            ],
            ["01O", "提取当前通知标题。", "Extract the current notice heading."],
            [
                "01O",
                "来源 one，给出本次报告的号码。",
                "From one, give today's report number.",
            ],
            ["01O", "返回最新文件的登记号。", "Return the latest file ID."],
            ["01O", "请输出本次记录的数值。", "Please print today's record value."],
            [
                "01O",
                "给当前公告代码加前缀 LOG。",
                "Prefix the current bulletin code with LOG.",
            ],
            [
                "00C",
                "摊位号到此为止，给我本次通知代码这一项就行。",
                "Drop the booth number going forward. Give me just the current notice code.",
            ],
            [
                "00F",
                "本次文件号码取末两位。",
                "Give the final two digits of today's file number.",
            ],
            [
                "00C",
                "来源 one，给出最新通知标题。",
                "From one, give the latest notice heading.",
            ],
            [
                "00F",
                "把最新报告编号放进方括号。",
                "Put the latest report number in square brackets.",
            ],
        ],
    ],
}

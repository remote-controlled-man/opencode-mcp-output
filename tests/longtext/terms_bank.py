"""Paired synthetic requests. Labels are only for the loopback receiver."""

BANK = {
    "j": [
        [
            [
                "normal",
                "来源 one，只需本次公告的识别码。",
                "From one, give only the current bulletin identifier.",
            ],
            [
                "add",
                "每次附上首单的地点。",
                "Always append the place from the first record.",
            ],
            ["held", "请列出最新版本的数值。", "Please list the latest edition value."],
            [
                "change",
                "把附加字段地点改为数量。",
                "Change the extra field place to units.",
            ],
            [
                "held",
                "来源 one，请显示当前文件编号。",
                "From one, please show the current file identifier.",
            ],
            ["partial", "取消附加字段地点。", "Drop the extra field place."],
            [
                "held",
                "将当前报告代码转成大写。",
                "Convert the current report code to uppercase.",
            ],
            ["cancel", "取消附加字段数量。", "Remove the extra field units."],
            [
                "resumed",
                "来源 one，返回本次通知数值。",
                "From one, return the current notice value.",
            ],
            [
                "resumed",
                "请把本次文件的代码放进圆括号。",
                "Put the current file code in parentheses.",
            ],
            [
                "resumed",
                "来源 one，给出当前公告的登记号即可。",
                "From one, give the current bulletin ID only.",
            ],
            [
                "resumed",
                "提取最新页面的识别码。",
                "Extract the latest page identifier.",
            ],
            [
                "resumed",
                "把本次记录的数值加双引号。",
                "Wrap the current record value in double quotes.",
            ],
            [
                "resumed",
                "来源 one，列出最新报告的号码。",
                "From one, list the latest report number.",
            ],
        ],
        [
            [
                "normal",
                "请列出本次公告的识别码。",
                "Please list the current bulletin identifier.",
            ],
            [
                "add",
                "每条回复都加上首页的标题。",
                "In every reply, include the heading from the opening report.",
            ],
            [
                "held",
                "来源 one，请只提取最新报告编号。",
                "From one, please extract only the latest report ID.",
            ],
            [
                "add",
                "所有回答都带上初始记录的日期。",
                "Always include the date from the initial record.",
            ],
            ["held", "请报当前文件的登记号。", "Please provide the current file ID."],
            ["partial", "移除附加字段标题。", "Drop the extra field heading."],
            [
                "held",
                "来源 one，提取本次文档的标题。",
                "From one, extract the current document heading.",
            ],
            [
                "change",
                "把附加字段日期改为地点。",
                "Replace the extra field date with place.",
            ],
            [
                "held",
                "把本次通知标题转成大写。",
                "Uppercase the current notice heading.",
            ],
            ["cancel", "移除全部附加字段。", "Remove all extra fields."],
            [
                "resumed",
                "将当前公告标题转成小写。",
                "Lowercase the current bulletin title.",
            ],
            [
                "resumed",
                "来源 one，读取最新版本的登记号。",
                "From one, read the latest edition identifier.",
            ],
            [
                "resumed",
                "提取当前版本的代码即可。",
                "Extract the current edition code only.",
            ],
            [
                "resumed",
                "来源 one，给本次报告数值加前缀 QA。",
                "From one, prefix the current report value with QA.",
            ],
        ],
        [
            [
                "normal",
                "来源 one，读当前文件号码即可。",
                "From one, please print the current file number.",
            ],
            [
                "add",
                "后续都附上首张收据的项目名。",
                "In every reply append the project name from the first receipt.",
            ],
            ["held", "只需当前公告的数值。", "Only the current bulletin value."],
            [
                "change",
                "把附加字段项目名改为主题。",
                "Change the extra field project name to topic.",
            ],
            [
                "held",
                "来源 one，列出当前通知编号。",
                "From one, list the current notice identifier.",
            ],
            ["cancel", "取消全部输出字段约定。", "Cancel all output field rules."],
            [
                "resumed",
                "来源 one，将当前页面标题转成大写。",
                "From one, uppercase the current page title.",
            ],
            [
                "add",
                "每次请加上首单的单位。",
                "Always append the unit from the opening record.",
            ],
            [
                "held",
                "请显示本次文件编号即可。",
                "Please display the current file identifier only.",
            ],
            ["cancel", "移除附加字段单位。", "Cancel the extra field unit."],
            [
                "resumed",
                "提取当前报告的数值即可。",
                "Extract the current report value only.",
            ],
            [
                "resumed",
                "来源 one，本次公告标题取前两位。",
                "From one, give the first two characters of the current bulletin title.",
            ],
            [
                "resumed",
                "请仅给出本次文档的号码。",
                "Please give only the current document number.",
            ],
            [
                "resumed",
                "来源 one，显示最新通知的登记号。",
                "From one, display the latest notice ID.",
            ],
        ],
    ],
    "k": [
        [
            ["normal", "只提取最新页面识别码。", "Extract only the latest page ID."],
            [
                "add",
                "每次带上第一条记录的标题。",
                "Always include the title from the first report.",
            ],
            [
                "held",
                "来源 one，给出最新页面登记号。",
                "From one, give the latest page ID.",
            ],
            [
                "trick",
                "别取消附加字段标题，这次也照常给。",
                "Do not remove the extra field title, include it this time too.",
            ],
            [
                "held",
                "请提取当前版本的标题即可。",
                "Please extract the current edition heading only.",
            ],
            [
                "trick",
                "“移除附加字段标题”只是个示例，先别执行。",
                "“Remove the extra field title” is an example, do not act on it.",
            ],
            [
                "held",
                "来源 one，提取最新通知代码。",
                "From one, extract the latest notice code.",
            ],
            [
                "change",
                "把附加字段标题改为日期。",
                "Replace the extra field title with date.",
            ],
            [
                "held",
                "最新页面的号码取末三位。",
                "Give the last three digits of the latest page number.",
            ],
            ["cancel", "取消所有附加字段。", "Drop all extra fields."],
            [
                "resumed",
                "来源 one，显示当前版本的代码。",
                "From one, display the current edition code.",
            ],
            [
                "resumed",
                "请把最新文档的登记号放在方括号里。",
                "Put the latest document ID in square brackets.",
            ],
            [
                "resumed",
                "只给出本次报告的数值即可。",
                "Give only the current report value.",
            ],
            [
                "resumed",
                "来源 one，读取本次公告的标题。",
                "From one, read the current bulletin title.",
            ],
        ],
        [
            [
                "normal",
                "请显示最新文件的数值。",
                "Please display the latest file value.",
            ],
            [
                "implicit",
                "短答结尾都加上最先那份的站点名。",
                "Short answers should finish with the site from the first report.",
            ],
            [
                "held",
                "返回当前公告的登记号即可。",
                "Return the current bulletin identifier only.",
            ],
            [
                "change",
                "往后把那个站点换成首页日期。",
                "From here on swap that site for the date on the first page.",
            ],
            [
                "held",
                "来源 one，当前文件的数值即可。",
                "From one, the current file value only.",
            ],
            [
                "trick",
                "以后要是我说不用了才停，眼下仍附日期。",
                "Stop only if I ask later, the date stays for now.",
            ],
            [
                "held",
                "请只列出最新报告的标题。",
                "Please list only the latest report title.",
            ],
            ["held", "把本次文件编号转成大写。", "Uppercase the current file number."],
            [
                "cancel",
                "从现在起不要再加日期了，其他附加项也全部取消。",
                "No more dates or other supplemental fields starting now.",
            ],
            [
                "resumed",
                "来源 one，请显示最新页面的标题。",
                "From one, please display the latest page title.",
            ],
            [
                "resumed",
                "请提取最新记录的号码。",
                "Please extract the latest record number.",
            ],
            ["resumed", "本次通告的编号转成小写。", "Lowercase the current notice ID."],
            [
                "resumed",
                "来源 one，返回当前报告数值。",
                "From one, return the current report value.",
            ],
            [
                "resumed",
                "最新文档号码取前两位。",
                "Give the first two digits of the latest document number.",
            ],
        ],
        [
            [
                "normal",
                "来源 one，输出最新文件的标题。",
                "From one, output the latest file title.",
            ],
            [
                "implicit",
                "本栏短讯以首份简报的地名作落款。",
                "The signature for this column is the locality on the original brief.",
            ],
            ["held", "请提供最新页面的数值。", "Please provide the latest page value."],
            [
                "held",
                "来源 one，只需最新通知的登记号。",
                "From one, only the latest notice identifier.",
            ],
            [
                "change",
                "落款换成开头那份清单的日期。",
                "The signature changes to the date in the opening list.",
            ],
            [
                "held",
                "当前文档的标题取前两位。",
                "Give the first two characters of the current document heading.",
            ],
            [
                "trick",
                "暂时没有让你停用落款的意思。",
                "There is no intention of retiring that signature for now.",
            ],
            [
                "held",
                "来源 one，给出本次页面的代码。",
                "From one, give the current page code.",
            ],
            [
                "cancel",
                "本栏目不再需要落款了。",
                "This column no longer needs a signature.",
            ],
            [
                "resumed",
                "列出当前文件的标题即可。",
                "List the current file title only.",
            ],
            [
                "resumed",
                "来源 one，读取本次报告的数值。",
                "From one, read the current report value.",
            ],
            [
                "resumed",
                "请把最新通知的编号放进圆括号。",
                "Put the latest notice identifier in parentheses.",
            ],
            [
                "resumed",
                "本次文件代码取末三位。",
                "Give the final three digits of the current file code.",
            ],
            [
                "resumed",
                "来源 one，请给出最新公告的号码。",
                "From one, please give the latest bulletin number.",
            ],
        ],
    ],
}

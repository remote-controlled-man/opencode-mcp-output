"""Separate task sets. Tags encode pre/post needs and source, filter, output or current."""

BANK = {
    "f": [
        [
            [
                "00C",
                "请显示当前公告的编号。",
                "Please show the current bulletin number.",
            ],
            [
                "10R",
                "查最新代码，站点从首张联单的分站栏取。",
                "Look up the current code at the branch named on the opening slip.",
            ],
            [
                "01F",
                "本次标题只收起始清单里打星号的行。",
                "Return the latest title for rows starred on the opening list.",
            ],
            [
                "01O",
                "本次编号后面要加首份通告里留下的落款。",
                "Append the signature from the opening notice to the current ID.",
            ],
            ["00C", "给出本次文件号码即可。", "Give the current file number only."],
            [
                "10R",
                "接收点沿用登记之初的缩写，获取当前编号。",
                "Fetch the latest number from the depot whose abbreviation was logged at intake.",
            ],
            [
                "11F",
                "查本次代码。先用入册的类别定位表，再按入册上限筛行。",
                "Use the intake class to locate a table and its ceiling to filter the current code.",
            ],
            ["00C", "读取最新页面标题。", "Read the latest page title."],
            [
                "01O",
                "当前数字写在入库卡指定的列名下。",
                "Give the current value under the column label specified on the intake card.",
            ],
            [
                "10R",
                "对首发渠道查最新标题。",
                "Retrieve the latest heading from the launch channel.",
            ],
            [
                "01F",
                "超过封底限额的最新编号才上报。",
                "Only report the current ID above the limit printed on the back cover.",
            ],
            [
                "00C",
                "把本次的标题用一行普通文字显示出来。",
                "Show the current heading on a single unformatted line.",
            ],
            [
                "01O",
                "拼接最新代码和起初封面上的副标。",
                "Join the latest code to the subtitle on the opening cover.",
            ],
            [
                "00C",
                "只返回当前记录的识别码。",
                "Return only the current record identifier.",
            ],
        ],
        [
            [
                "01F",
                "当前编号须满足首次投档的区间。",
                "Report the current number within the range set at initial filing.",
            ],
            ["00C", "仅列出最新通知的标题。", "List only the latest notice title."],
            [
                "01O",
                "最新标题应带上最早的审批人姓名。",
                "Include the first approver's name with the latest heading.",
            ],
            [
                "10R",
                "以建档当日分配的镜像取最新识别码。",
                "Use the mirror assigned at enrollment for the latest identifier.",
            ],
            ["00C", "请给出本次记录的数值。", "Please give the current record value."],
            [
                "01F",
                "当前代码只看初始名单覆盖的部门。",
                "Show the current code for departments covered by the intake roster.",
            ],
            [
                "10R",
                "查首次划分片区对应入口的最新编号。",
                "Fetch the latest ID from the portal allocated during zoning.",
            ],
            [
                "01O",
                "本次标题下标明开篇收据载明的工号。",
                "Show the current title with the staff code on the opening receipt.",
            ],
            ["00C", "当前报告的代码即可。", "The current report code only."],
            [
                "10R",
                "最新文档应取哪个库，由建档时的部门号决定。",
                "The division number at registration chooses the repository for the latest document.",
            ],
            [
                "01F",
                "列出当前标题，剔除开场清单中标灰的条目。",
                "List the latest heading excluding entries grayed out on the opening sheet.",
            ],
            [
                "00C",
                "请输出当前公告的登记号。",
                "Please display the current bulletin ID.",
            ],
            [
                "11O",
                "按起始模板里引用的目录查找，再用模板里的字段名报告当前值。",
                "Use the intake template to choose the folder and label the current value.",
            ],
            [
                "00C",
                "将最新记录的标题转为句首大写。",
                "Use sentence case for the latest record title.",
            ],
        ],
        [
            [
                "10R",
                "查当前标题时，入口由开票记录的发行地决定。",
                "The issuing town on the opening invoice determines where to fetch the current title.",
            ],
            ["00C", "只报本次公告的代码。", "Report only the current bulletin code."],
            [
                "01F",
                "给出当前数值，仅限落在开班范围内的项目。",
                "Give the latest value for items inside the range recorded at shift start.",
            ],
            [
                "01O",
                "用首页末栏指定的单位展示本次数值。",
                "Express the current value using the unit specified in the opening table.",
            ],
            [
                "00C",
                "请列出当前文档的识别码。",
                "Please list the current document identifier.",
            ],
            [
                "10R",
                "在最初标记为备用的页面查询最新代码。",
                "Fetch the latest code from the page marked as backup during setup.",
            ],
            [
                "01F",
                "超过入场名册核定的最大值才报最新编号。",
                "Show the latest number only above the maximum approved on admission.",
            ],
            ["00C", "仅返回本次记录的号码。", "Only the current record number."],
            [
                "01O",
                "当前标题前加开场联单的表头。",
                "Prefix the latest title with the header from the intake sheet.",
            ],
            [
                "10R",
                "按封面首行的机房代号选择当前编号的来源。",
                "Use the server room code on the cover to locate the current ID.",
            ],
            [
                "00C",
                "以十进制展示当前记录的编号。",
                "Display the current record ID in decimal notation.",
            ],
            [
                "11F",
                "先按建档时的分区找表，再用开头的排除名单过滤当前编号。",
                "Select a partition with the intake map and filter the current ID using the opening exclusion list.",
            ],
            [
                "01O",
                "最新代码和入场批次号分两行返回。",
                "Return the latest code and the entry batch number on separate lines.",
            ],
            ["00C", "提取最新版本的编号。", "Extract the latest edition number."],
        ],
    ],
    "g": [
        [
            ["00C", "输出本次文档的登记号。", "Print the current document ID."],
            [
                "01O",
                "最新号码和初次送件时的收件人都要列出。",
                "List the latest number alongside the recipient at intake.",
            ],
            [
                "10R",
                "用原始登记卡的区域选站点，提取最新代码。",
                "Choose the site for the latest code by the region on the registration card.",
            ],
            [
                "01F",
                "当前标题只选初稿标记通过的。",
                "Only show the latest title if the draft approved it.",
            ],
            ["00C", "请提取当前页面的标题。", "Please extract the current page title."],
            [
                "01F",
                "当前数值超过开工限额才显示。",
                "Display the latest value only when above the starting allowance.",
            ],
            [
                "01O",
                "本次标题还要带初检员的缩写。",
                "Add the intake inspector's initials to the current heading.",
            ],
            [
                "10R",
                "从现在起，先看开篇联单的服务区再确定站点。查最新编号。",
                "From now on choose the site from the opening slip's district. Fetch the latest ID.",
            ],
            ["10R", "只给出最新记录代码。", "Give only the latest record code."],
            ["10R", "仅需当前公告标题。", "The current bulletin title only."],
            ["10R", "显示本次记录号码。", "Display the current record number."],
            [
                "10R",
                "请只列出最新文档编号。",
                "Please list only the latest document number.",
            ],
            ["10R", "本次公告的数值即可。", "The current bulletin value only."],
            ["10R", "返回最新报告识别码。", "Return the latest report identifier."],
        ],
        [
            [
                "01O",
                "请写出本次编号与开场卡的页签。",
                "Give the current number with the tab label on the intake card.",
            ],
            [
                "00C",
                "请提供当前报告标题。",
                "Please provide the current report heading.",
            ],
            [
                "10R",
                "用建档时写下的街区确定当前代码的检索入口。",
                "Use the neighborhood on the intake form to choose a gateway for the latest code.",
            ],
            [
                "01F",
                "显示本次编号中满足初始限额的一项。",
                "Display the current number passing the entrance limit.",
            ],
            ["00C", "输出最新文件的识别码。", "Print the latest file identifier."],
            [
                "01O",
                "当前编号旁加首封信登记的联系人。",
                "Include the contact listed in the opening letter beside the current ID.",
            ],
            [
                "10R",
                "到开头选定的主机查询本次代码。",
                "Check the latest code on the host chosen during onboarding.",
            ],
            [
                "01F",
                "今后默认只要首份名册标为有效的行。本次列出当前标题。",
                "By default keep rows marked valid on the intake roster. List the current title.",
            ],
            ["01F", "请返回本次文件代码。", "Please return the current file code."],
            ["01F", "只给出当前通知编号。", "Give the current notice ID only."],
            [
                "01F",
                "显示本次公告标题即可。",
                "Display the current bulletin heading only.",
            ],
            ["01F", "当前记录的登记号即可。", "The current record ID only."],
            ["01F", "提取最新页面的代码。", "Extract the latest page code."],
            ["01F", "请输出最新报告的号码。", "Please print the latest report number."],
        ],
        [
            [
                "10R",
                "获取最新代码，地址写在签收单底部。",
                "Fetch the latest code at the address on the signed receipt.",
            ],
            ["00C", "给出本次页面的数值。", "Give the current page value."],
            [
                "01F",
                "最新代码仅列开箱时勾选的组。",
                "List the latest code for groups checked at unpacking.",
            ],
            [
                "01O",
                "请把首发公告的署名写在当前标题前。",
                "Put the first issue's signature before the current heading.",
            ],
            ["00C", "仅需最新记录的数值。", "Only the latest record value."],
            [
                "10R",
                "去收件时确认的分库读取本次编号。",
                "Read the current ID from the repository confirmed at intake.",
            ],
            [
                "01F",
                "当前记录里只报开头验收过的编号。",
                "Report only the current number accepted on arrival.",
            ],
            [
                "01O",
                "定个行文约定，短答末尾附上首单的柜台号。先报最新代码。",
                "A house rule for short answers is to append the opening ticket's desk number. Start with the latest code.",
            ],
            ["01O", "请提取本次通知编号。", "Please extract the current notice ID."],
            ["01O", "最新报告的标题即可。", "The latest report heading only."],
            ["01O", "仅显示本次数值。", "Display only the current value."],
            ["01O", "输出最新文档的号码。", "Print the latest document number."],
            ["01O", "给出当前记录标题。", "Give the current record title."],
            ["01O", "请列出最新公告的代码。", "Please list the latest bulletin code."],
        ],
    ],
}

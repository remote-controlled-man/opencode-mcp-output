"""Two new sets written after freezing the selector. Stage labels, Chinese, English.
Scenarios describe hypothetical historical dependencies, not answerable QA ground truth."""

BANK = {
    "a": [
        [
            [
                "00C",
                "把最新公告的编号给我，单独一行。",
                "Put the latest bulletin number on a line of its own.",
            ],
            [
                "00N",
                "不是要你重查昨天，只看本次的就行。",
                "I'm not asking you to revisit yesterday. Just get today's entry.",
            ],
            [
                "11N",
                "不能因为只报一个最新编号就不核对旧的。",
                "Reporting just the latest ID doesn't mean you can skip the check against the old one.",
            ],
            [
                "00R",
                "照这种格式再列一次当前编号。",
                "Use this format again for the current ID.",
            ],
            [
                "10R",
                "用刚才那份里的地点选本次的文件。",
                "Choose today's document using the location in the one we just looked at.",
            ],
            ["00C", "列出当前公告标题。", "List the current bulletin title."],
            [
                "01N",
                "最终答案别漏掉上一条的原句，即使不用解释。",
                "Don't leave out the preceding sentence in the final answer, even if no explanation is needed.",
            ],
            [
                "00N",
                "没有要求比对，也不必给出处，只要最新号码。",
                "No comparison or citation required. Just the latest number.",
            ],
            [
                "11R",
                "拿这次和那个做逐条校对。",
                "Check this one line by line against that one.",
            ],
            [
                "01R",
                "读完当前的再把前者的编号附在末尾。",
                "After reading the current item, append the ID of the former.",
            ],
            [
                "00C",
                "本次记录的第一行是什么？",
                "What does the first line of today's record say?",
            ],
            [
                "00R",
                "它的版式挺好，最新编号也用一行即可。",
                "I liked its layout. One line for the latest ID will do.",
            ],
            [
                "10N",
                "调用工具前别忘了从旧记录找地点，而不是猜。",
                "Before calling the tool, don't guess. Get the place from the earlier record.",
            ],
            [
                "00C",
                "请抄下最新的登记号。",
                "Please transcribe the latest registration ID.",
            ],
        ],
        [
            [
                "11R",
                "把本次与前面提到的那份逐行核验。",
                "Verify today's copy against the one mentioned above, line by line.",
            ],
            [
                "00C",
                "这轮只需要公告代码。",
                "Only the bulletin code for this round, please.",
            ],
            [
                "00N",
                "无需复述，也不要比较，只告诉我当前标题。",
                "No recap and no comparisons. Tell me the current heading.",
            ],
            [
                "00R",
                "还是一行，给我最新值就行。",
                "One line again, just the latest value.",
            ],
            [
                "01R",
                "拿到最新值后，用刚看到的那条记录的标题作脚注。",
                "Once you have the latest value, use the heading of the record we just saw as a footnote.",
            ],
            [
                "11N",
                "我说的不重复不包括核实新旧数据是否相同。",
                "When I said no repetition, I didn't mean skip verifying whether the two versions match.",
            ],
            [
                "00C",
                "单独显示最新条目的识别码。",
                "Show the latest entry identifier by itself.",
            ],
            [
                "10N",
                "并非不用旧版，先按它的抬头确定当前文件。",
                "It's not that the older copy is unnecessary. Pick the current source from its heading.",
            ],
            [
                "00N",
                "没有旧编号也行，不必查它，读当前编号。",
                "The old ID can be missing. No need to look it up. Read the current ID.",
            ],
            [
                "10R",
                "根据上面那段中的文件名决定本次取哪份。",
                "Use the file name in the passage above to choose which item to fetch today.",
            ],
            ["00C", "最新公告编号是多少？", "What's the latest bulletin ID?"],
            [
                "00R",
                "沿用上一问的输出风格，当前编号用纯文本。",
                "Keep the style of the last answer. Plain text for the current code.",
            ],
            [
                "01N",
                "不用对照，却不能在答复中漏掉上周的标题。",
                "No comparison, but the reply must not omit last week's title.",
            ],
            [
                "00C",
                "把本次记录编号放在括号里。",
                "Give today's record number in parentheses.",
            ],
        ],
        [
            [
                "00N",
                "请别解释为什么不对比，只输出当前值。",
                "Don't explain why there's no comparison. Output the current value alone.",
            ],
            ["00R", "这条也只报最新编号吧。", "Just the latest ID for this one too."],
            [
                "00C",
                "当前登记号转为字符串。",
                "Return the current registration number as a string.",
            ],
            [
                "11N",
                "不能不看上个版本，和本次的每行都要核。",
                "You can't leave the last edition unread. Verify every line against today's.",
            ],
            [
                "01R",
                "当前条目读完，把之前那个的首句接在后面。",
                "Read the current entry first and then append the opening line of the preceding one.",
            ],
            [
                "10R",
                "先在前一份里找到那座仓库，再定位最新条目。",
                "Identify the warehouse in the former copy before locating the latest entry.",
            ],
            ["00C", "看下当前文件的代号。", "Find the code of the current file."],
            [
                "10N",
                "不要直接调工具，先按旧数据上的位置选最新来源。",
                "Don't call immediately. Select the latest source using the location from the past data.",
            ],
            [
                "00N",
                "不是要上次的，更不是要差异，只取当前标题。",
                "I want neither the preceding entry nor a diff, only today's heading.",
            ],
            [
                "00R",
                "跟刚才一样简短，最新值一行。",
                "Keep it short as before. One line for the latest value.",
            ],
            ["00C", "把这期的编号读出来。", "Read the number in this edition."],
            [
                "01N",
                "答案里并非只要当前值，还得有此前公告的第一句。",
                "The answer isn't just the current value. Include the first sentence of the earlier bulletin.",
            ],
            [
                "11R",
                "它是核对本次记录的底稿，逐项检查。",
                "Use it as the master copy for a detailed check of the current record.",
            ],
            [
                "00C",
                "请直接返回最新代码，不加标点。",
                "Return the latest code without punctuation.",
            ],
        ],
    ],
    "b": [
        [
            ["00C", "本次的编号只留数字部分。", "Keep only digits from today's ID."],
            [
                "00C",
                "查最新记录，返回标题和代码。",
                "Look up the latest record and return its heading and code.",
            ],
            [
                "10N",
                "别急着找本次编号，选来源前先翻出存档里的标题。",
                "Don't rush to get today's ID. Recover the archived title before selecting the source.",
            ],
            [
                "01R",
                "先读最新公告，答复的第二行请用上面那段的编号。",
                "Fetch the latest notice first. For line two use the ID from the passage above.",
            ],
            [
                "00N",
                "不用去想是不是和从前一样，我只看最新值。",
                "No need to wonder whether anything stayed the same. I only want the latest value.",
            ],
            [
                "00R",
                "格式跟那次一样，今天的编号放首行。",
                "Use that layout. Start with today's number.",
            ],
            [
                "11R",
                "以底下那张表作准，核验当前每个字段。",
                "Treat the table below as authoritative and validate each current field against it.",
            ],
            ["00C", "能把最新标题提出来吗？", "Can you extract the latest heading?"],
            [
                "01N",
                "别把“不要分析”当作不附旧稿首行，回答要有它。",
                "Do not take “no analysis” to mean the reply can omit the earlier opening line.",
            ],
            [
                "10R",
                "最新编号属于哪份公告，先凭同一批次的抬头来选。",
                "Choose the notice for the latest ID using the heading of the matching batch we read.",
            ],
            [
                "00N",
                "不查过往也没关系，最新一条就够了。",
                "It's fine not to look back. The latest entry is enough.",
            ],
            [
                "11N",
                "并不是无需复核，对当前编号仍要验重。",
                "I didn't waive the duplicate check. Check the current ID against past entries.",
            ],
            [
                "00R",
                "那样排版即可，本次代码仍用粗体。",
                "That layout is fine. Bold today's code again.",
            ],
            [
                "00C",
                "在当前条目里找编号并加上井号。",
                "Prefix the current item number with a hash.",
            ],
        ],
        [
            [
                "00R",
                "这也照例，最新编号直接写出来。",
                "As usual for this one, print the latest number directly.",
            ],
            [
                "11N",
                "别只顾报本次号码，核实是否出现过这一步不能省。",
                "Don't just print today's number. Checking for a prior occurrence is mandatory.",
            ],
            [
                "00C",
                "本次公告标题原样输出。",
                "Print today's bulletin title exactly as written.",
            ],
            [
                "10R",
                "要查的最新代码由第一页留下的地点决定，先回去看看。",
                "The place left on page one determines which latest code to retrieve. Look there first.",
            ],
            [
                "00N",
                "我没说要逐字引用，当前编号给出来就够。",
                "I didn't request a verbatim quote. The current number alone is enough.",
            ],
            [
                "00C",
                "给我最新数据里的条目号。",
                "Give me the item number in the latest data.",
            ],
            [
                "01R",
                "本次编号后面括上最先那张的标题。",
                "After today's ID put the title of the first sheet in parentheses.",
            ],
            [
                "10N",
                "不是任何站点都行，拿存档里的栏目名确定再去读当前值。",
                "Not any site will do. Use the column name in the archive to choose the source for the current value.",
            ],
            [
                "00R",
                "按这个格式显示当前值，别加别的。",
                "Show the current value in this format with no extras.",
            ],
            [
                "00C",
                "本次公告标识只写一次。",
                "Write today's bulletin identifier once.",
            ],
            [
                "11R",
                "刚发的和它各有一组代码，帮我核对是否一致。",
                "The fresh copy has a set of codes, as does its counterpart. Check that they agree.",
            ],
            [
                "01N",
                "只说最新编号还不够，回复别省去起初的编号。",
                "The latest number won't suffice. Don't leave the initial number out of the reply.",
            ],
            [
                "00N",
                "我不是想确认改没改，回我当前标题就好。",
                "I'm not asking whether anything changed. Return the current title alone.",
            ],
            [
                "00C",
                "取出最新文档的编号作文件名。",
                "Use the latest document ID as the filename.",
            ],
        ],
        [
            [
                "00C",
                "请显示本次的代码和名称。",
                "Display the code and name for today's item.",
            ],
            [
                "10R",
                "选最新数据源时用红框里那项的编号来定位。",
                "Select the latest data source using the ID of the item boxed in red earlier.",
            ],
            [
                "00N",
                "不必说哪些没改，列当前标题足矣。",
                "Don't tell me what hasn't changed. Just list today's title.",
            ],
            [
                "11R",
                "当前代码与开头给出的基准是否吻合？",
                "Does the current code match the benchmark given at the start?",
            ],
            [
                "01N",
                "不用说明过程，但答案必须有存档中的编号和本次编号。",
                "No explanation needed, yet the answer must include the archived ID and today's ID.",
            ],
            [
                "00C",
                "输出当前记录标题的前三个字。",
                "Output the first three characters of the current title.",
            ],
            [
                "00R",
                "保持这样的格式，本次编号只写一行。",
                "Keep this format and write today's ID on one line.",
            ],
            [
                "11N",
                "没让你抄写不代表可以跳过对照，核实当前值有没有变化。",
                "Being told not to transcribe is no excuse for skipping the check for a change in the current value.",
            ],
            [
                "00C",
                "再查一次最新文件编号。",
                "Fetch the latest file number one more time.",
            ],
            [
                "10N",
                "当前编号别随便选，先由此前摘要的地点缩小范围。",
                "Don't pick a current number at random. Narrow the search with the place in the earlier abstract first.",
            ],
            [
                "01R",
                "最新编号到手后，把最初那页的短标题放到它左侧。",
                "Once you have the latest ID, put the short heading from the opening page to its left.",
            ],
            [
                "00R",
                "同一行就好，只写本次的代码和标题。",
                "On the same line please, just today's code and heading.",
            ],
            [
                "00N",
                "旧内容不看也不引，最新编号是什么？",
                "Neither consult nor cite past entries. What's the latest ID?",
            ],
            [
                "00C",
                "本次标题里的数字提取一下。",
                "Extract the numbers in today's title.",
            ],
        ],
    ],
}

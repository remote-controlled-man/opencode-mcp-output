"""Generate locally authored test documents. No pre-existing files or network content."""

from html import escape
from pathlib import Path
from textwrap import wrap

import pypdfium2 as pdfium
from docx import Document
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

ROOT = Path.cwd() / "fixtures"
ROOT.mkdir(exist_ok=True)
EN = [
    "Field notes 713. A new reading room at the ferry terminal opened in January. Visitors can borrow a book before boarding and return it to either shore. The library asked us to measure how often people used that option.",
    "We counted all returns during twelve morning shifts. Volunteers recorded the time printed on each receipt, the number of books in the bag and the colour of the collection box. No names or membership numbers were copied.",
    "The harbour desk received 184 books. The island desk received 137. Twenty nine books travelled on an earlier crossing than their borrowers. The difference was largest on Tuesday, when a second ferry ran just before noon.",
    "A box beside the coffee stand filled up on both wet mornings. The dry afternoons were quieter. We moved the sign one metre closer to the entrance and marked the new position on the floor plan before the next count.",
    "The volunteer at the upper gate counted seven bags twice. The notebook still contains the original entries. A separate correction sheet lists the affected times so another reader can reproduce the totals without guessing.",
    "Some residents left their books at the pier after the last boat. Those returns appear in the first count of the following day. The date on the receipt therefore describes when a bag was opened rather than when it arrived.",
    "The group used a paper form for the first week and a shared tablet for the second. Both formats allowed a free text note. Staff used that space to flag wet books and to request large print editions for the next delivery.",
    "On the final morning the island route was closed for repairs. We kept the observations for the harbour desk and marked the missing route as unavailable. Entering a zero would have lowered the average for a route that did not operate.",
    "To check the figures, a second reader compared each bag number with the printed receipts. Two labels had faded and one receipt was folded inside a map. The reader set these items aside until the route manager could inspect them.",
    "The next study will cover an evening service and a public holiday. It will record the number of open hours at each desk. That change should help explain why two stations with similar traffic sometimes report different totals.",
    "Archive note 924. Store the signed count sheet with the route calendar. Keep the correction sheet with the entries it describes. A missing observation must remain visible when the report is exported to a new format.",
]
ZH = [
    "观测记录 713。渡口阅览室开放后，读者可以在码头借书，在另一岸的服务台还书。我们用十二个上午记录了两个服务台收到的书袋数量、票据时间和归还地点。",
    "第一周使用纸质表格，第二周改用平板电脑。志愿者只登记书袋编号，不记录姓名和读者证号。空白行表示当时没有安排人员值班，不代表这段时间没人还书。",
    "下雨的两天，靠近咖啡店的还书箱最先装满。工作人员把指示牌向入口移动了一米，在平面图上标记新的位置。之后的记录保留了调整前后的分界时间。",
    "核对票据时发现七个书袋被重复登记。原始记录没有涂改，修订情况另附一页。复核的人可以按照时间和编号找到相关条目，再从总数中减去多记的部分。",
    "最后一天，岛上的航线因为检修暂停。港口的服务台照常营业。计算每小时归还量时需要分别核实两岸的开放时长，避免把停航误读成归还量下降。",
    "归档说明 924。下一次调查将覆盖晚班船和节假日，记录不同天气下的排队时间。请把原始表格、修订页和当月航班表放在一起，保留所有缺失值的标记。",
]
for key, paragraphs in [("en", EN), ("zh", ZH)]:
    article = "\n\n".join(paragraphs)
    (ROOT / f"{key}.txt").write_text(article, encoding="utf8")
    html = '<!doctype html><html><head><meta charset="utf-8"><title>Library 713</title></head><body><article>'
    html += "".join("<p>" + escape(p) + "</p>" for p in paragraphs) + "</article></body></html>"
    (ROOT / f"{key}.html").write_text(html, encoding="utf8")
    doc = Document()
    for p in paragraphs:
        doc.add_paragraph(p)
    doc.save(ROOT / f"{key}.docx")
    print(key, len(article))
pdf = Canvas(str(ROOT / "en.pdf"), pagesize=A4, invariant=1)
pdf.setFont("Helvetica", 10)
y = 807
for p in EN:
    for line in wrap(p, width=98):
        if pdf.stringWidth(line, "Helvetica", 10) > A4[0] - 66:
            raise ValueError("line overflow")
        pdf.drawString(33, y, line)
        y -= 15
    y -= 8
if y < 15:
    raise ValueError("page overflow")
pdf.save()
with pdfium.PdfDocument(ROOT / "en.pdf") as doc:
    doc[0].render(scale=3).to_pil().save(ROOT / "en.png")
from PIL import Image, ImageDraw, ImageFont

font = ImageFont.truetype("/System/Library/Fonts/STHeiti Medium.ttc", 36)
im = Image.new("RGB", (1700, 1500), "white")
brush = ImageDraw.Draw(im)
y = 50
for p in ZH:
    for line in (p[i : i + 40] for i in range(0, len(p), 40)):
        brush.text((45, y), line, font=font, fill="black")
        y += 55
    y += 20
assert y < im.height
im.save(ROOT / "zh.png")

"""
K01-03 教材 PDF 生成器
输出两个版本：
  1. B5 系统阅读版   —— 适合打印与深度阅读，单栏、较大留白
  2. 手机阅读版      —— A5 竖版窄栏、字号更大、行距更松，适合小屏滑动

从 Markdown 源文件解析，保证「一处内容、两种版式」而不是复制排版。
"""

from __future__ import annotations

import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import B5, A5
from reportlab.lib.styles import ParagraphStyle, StyleSheet1
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, Image, KeepTogether,
                               PageTemplate, Paragraph, Spacer, Table,
                               TableStyle, PageBreak, ListFlowable, ListItem)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SRC = ROOT / "textbooks" / "K01-03-gradient-descent.md"

# ---------------- 字体 ----------------
pdfmetrics.registerFont(TTFont("CN", "C:/Windows/Fonts/msyh.ttc", subfontIndex=0))
pdfmetrics.registerFont(TTFont("CN-B", "C:/Windows/Fonts/msyhbd.ttc", subfontIndex=0))
pdfmetrics.registerFontFamily("CN", normal="CN", bold="CN-B", italic="CN", boldItalic="CN-B")
MONO = "Courier"

# ---------------- 配色 ----------------
PAPER = colors.HexColor("#FAF8F5")
INK = colors.HexColor("#2B2B33")
BLUE = colors.HexColor("#1F3A5F")
TEAL = colors.HexColor("#4A8B87")
TEAL_L = colors.HexColor("#D7E6E3")
GREY = colors.HexColor("#7A7A84")
RULE = colors.HexColor("#DEDBD6")


def esc(t: str) -> str:
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return t


def inline(t: str) -> str:
    """Markdown 行内标记 → ReportLab 标签。先转义，再替换。"""
    t = esc(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"`(.+?)`", r'<font face="Courier" size="9" color="#1F3A5F">\1</font>', t)
    t = re.sub(r"\[(.+?)\]\((.+?)\)", r'<link href="\2" color="#4A8B87">\1</link>', t)
    t = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<i>\1</i>", t)
    return t


def build_styles(mobile: bool) -> StyleSheet1:
    ss = StyleSheet1()
    base = 10.5 if mobile else 9.6
    lead = base * 1.95
    h1 = 22 if mobile else 20
    h2 = 15 if mobile else 13.5
    h3 = 12.5 if mobile else 11.5

    ss.add(ParagraphStyle("body", fontName="CN", fontSize=base, leading=lead,
                          textColor=INK, alignment=TA_JUSTIFY,
                          spaceAfter=base * 0.55, firstLineIndent=0,
                          wordWrap="CJK"))
    ss.add(ParagraphStyle("h1", fontName="CN-B", fontSize=h1, leading=h1 * 1.35,
                          textColor=BLUE, spaceBefore=2, spaceAfter=h1 * 0.5,
                          wordWrap="CJK"))
    ss.add(ParagraphStyle("h2", fontName="CN-B", fontSize=h2, leading=h2 * 1.5,
                          textColor=BLUE, spaceBefore=h2 * 1.15,
                          spaceAfter=h2 * 0.5, wordWrap="CJK"))
    ss.add(ParagraphStyle("h3", fontName="CN-B", fontSize=h3, leading=h3 * 1.55,
                          textColor=TEAL, spaceBefore=h3 * 1.0,
                          spaceAfter=h3 * 0.4, wordWrap="CJK"))
    ss.add(ParagraphStyle("quote", fontName="CN", fontSize=base * 0.95,
                          leading=lead * 0.95, textColor=BLUE,
                          leftIndent=8, rightIndent=4, spaceBefore=4,
                          spaceAfter=base * 0.7, wordWrap="CJK"))
    ss.add(ParagraphStyle("code", fontName=MONO, fontSize=base * 0.86,
                          leading=base * 1.6, textColor=colors.HexColor("#24405E"),
                          leftIndent=8, spaceBefore=3, spaceAfter=landing(8),
                          backColor=colors.HexColor("#F4F2EE"), wordWrap="CJK",
                          borderPadding=(6, 6, 6, 6)))
    ss.add(ParagraphStyle("bullet", fontName="CN", fontSize=base,
                          leading=lead * 0.97, textColor=INK, leftIndent=12,
                          bulletIndent=2, spaceAfter=base * 0.3,
                          wordWrap="CJK", alignment=TA_LEFT))
    ss.add(ParagraphStyle("caption", fontName="CN", fontSize=base * 0.82,
                          leading=base * 1.4, textColor=GREY,
                          alignment=TA_CENTER, spaceBefore=3, spaceAfter=base,
                          wordWrap="CJK"))
    ss.add(ParagraphStyle("tcell", fontName="CN", fontSize=base * 0.82,
                          leading=base * 1.35, textColor=INK, wordWrap="CJK"))
    ss.add(ParagraphStyle("tcellb", fontName="CN-B", fontSize=base * 0.82,
                          leading=base * 1.35, textColor=BLUE, wordWrap="CJK"))
    ss.add(ParagraphStyle("cover_t", fontName="CN-B", fontSize=30 if mobile else 28,
                          leading=40, textColor=BLUE, spaceAfter=14, wordWrap="CJK"))
    ss.add(ParagraphStyle("cover_s", fontName="CN", fontSize=11,
                          leading=20, textColor=GREY, wordWrap="CJK"))
    ss.add(ParagraphStyle("toc", fontName="CN", fontSize=base * 0.95,
                          leading=base * 1.9, textColor=INK, wordWrap="CJK"))
    return ss


def landing(x):
    return x


# ---------------- 页面装饰 ----------------
def make_page_cb(mobile: bool, title_short: str):
    pw_ph = A5 if mobile else B5

    def cb(canvas, doc):
        canvas.saveState()
        w, h = pw_ph
        canvas.setFillColor(PAPER)
        canvas.rect(0, 0, w, h, stroke=0, fill=1)
        # 页眉细线 + 书名
        if doc.page > 1:
            canvas.setStrokeColor(RULE)
            canvas.setLineWidth(0.5)
            m = 14 * mm if mobile else 18 * mm
            canvas.line(m, h - m * 0.62, w - m, h - m * 0.62)
            canvas.setFont("CN", 7.5 if mobile else 8)
            canvas.setFillColor(GREY)
            canvas.drawString(m, h - m * 0.52, title_short)
            canvas.drawRightString(w - m, h - m * 0.52, "AI-Learning-Lab")
            # 页脚页码
            canvas.setFont("CN", 8)
            canvas.drawCentredString(w / 2, m * 0.5, str(doc.page))
        canvas.restoreState()

    return cb


# ---------------- Markdown 解析 ----------------
def parse_md(md: str):
    """返回 (title, meta_lines, blocks)。blocks: (kind, payload)"""
    lines = md.splitlines()
    title = ""
    meta = []
    blocks = []
    i = 0
    n = len(lines)

    # 标题
    while i < n and not lines[i].startswith("# "):
        i += 1
    if i < n:
        title = lines[i][2:].strip()
        i += 1

    # 元信息块（> 引用行）
    while i < n:
        ln = lines[i].strip()
        if ln.startswith(">"):
            meta.append(ln.lstrip("> ").strip())
            i += 1
        elif ln == "" or ln == "---":
            i += 1
        else:
            break

    buf_para = []
    buf_list = []
    buf_code = []
    buf_table = []
    in_code = False

    def flush():
        nonlocal buf_para, buf_list, buf_code, buf_table
        if buf_para:
            blocks.append(("p", " ".join(buf_para)))
            buf_para = []
        if buf_list:
            blocks.append(("ul", list(buf_list)))
            buf_list = []
        if buf_code:
            blocks.append(("code", "\n".join(buf_code)))
            buf_code = []
        if buf_table:
            blocks.append(("table", list(buf_table)))
            buf_table = []

    while i < n:
        raw = lines[i]
        ln = raw.rstrip()
        stripped = ln.strip()

        # 代码块
        if stripped.startswith("```"):
            if in_code:
                blocks.append(("code", "\n".join(buf_code)))
                buf_code = []
                in_code = False
            else:
                flush()
                in_code = True
            i += 1
            continue
        if in_code:
            buf_code.append(raw)
            i += 1
            continue

        # 表格
        if stripped.startswith("|") and stripped.endswith("|"):
            flush()
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                i += 1
                continue
            buf_table.append(cells)
            i += 1
            continue
        else:
            if buf_table:
                blocks.append(("table", list(buf_table)))
                buf_table = []

        # 图片
        m = re.match(r"!\[(.*?)\]\((.*?)\)", stripped)
        if m:
            flush()
            blocks.append(("img", (m.group(1), m.group(2))))
            i += 1
            continue

        # 标题
        m = re.match(r"^(#{2,4})\s+(.*)$", stripped)
        if m:
            flush()
            lvl = len(m.group(1))
            blocks.append((f"h{lvl}", m.group(2).strip()))
            i += 1
            continue

        # 分隔线
        if stripped == "---":
            flush()
            i += 1
            continue

        # 引用
        if stripped.startswith(">"):
            flush()
            q = [stripped.lstrip("> ").strip()]
            i += 1
            while i < n and lines[i].strip().startswith(">"):
                q.append(lines[i].strip().lstrip("> ").strip())
                i += 1
            blocks.append(("quote", " ".join([x for x in q if x])))
            continue

        # 列表
        m = re.match(r"^([-*]|\d+\.)\s+(.*)$", stripped)
        if m:
            if buf_para:
                blocks.append(("p", " ".join(buf_para)))
                buf_para = []
            buf_list.append(m.group(2).strip())
            i += 1
            continue

        # 空行
        if stripped == "":
            flush()
            i += 1
            continue

        # 普通段落
        if buf_list:
            blocks.append(("ul", list(buf_list)))
            buf_list = []
        buf_para.append(stripped)
        i += 1

    flush()
    return title, meta, blocks


# ---------------- 排版 ----------------
def make_table(rows, st, avail):
    ncol = max(len(r) for r in rows)
    rows = [r + [""] * (ncol - len(r)) for r in rows]
    data = []
    for ri, r in enumerate(rows):
        style = st["tcellb"] if ri == 0 else st["tcell"]
        data.append([Paragraph(inline(c), style) for c in r])
    if ncol == 2:
        widths = [avail * 0.38, avail * 0.62]
    elif ncol == 3:
        widths = [avail * 0.30, avail * 0.15, avail * 0.55]
    else:
        widths = [avail / ncol] * ncol
    t = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), TEAL_L),
        ("TEXTCOLOR", (0, 0), (-1, 0), BLUE),
        ("GRID", (0, 0), (-1, -1), 0.4, RULE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#FCFBF9")]),
    ]))
    return t


def build_pdf(mobile: bool, out: Path):
    pagesize = A5 if mobile else B5
    pw, ph = pagesize
    m = 13 * mm if mobile else 18 * mm
    st = build_styles(mobile)

    md = SRC.read_text(encoding="utf-8")
    title, meta, blocks = parse_md(md)

    doc = BaseDocTemplate(
        str(out), pagesize=pagesize,
        leftMargin=m, rightMargin=m, topMargin=m * 1.25, bottomMargin=m * 1.15,
        title=f"{title} — AI-Learning-Lab", author="AI-Learning-Lab",
        subject="AI 零基础系统课程 · M01/K01-03",
    )
    # 右侧留 5pt 缓冲：ReportLab 的 CJK 断行在行末字符恰好填满时，
    # 字形推进宽度可能略超版面（实测 B5 溢出 6.3pt / 手机版 9.4pt）。
    # 这是真实的版面缺陷，由 pypdfium2 逐字符坐标检测发现，故在此收窄正文宽度。
    SAFETY = 6
    avail = pw - 2 * m - SAFETY
    frame = Frame(m, m * 1.15, avail, ph - m * 2.4, id="normal",
                  leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([PageTemplate(id="main", frames=[frame],
                                       onPage=make_page_cb(mobile, title))])

    story = []

    # ------- 封面 -------
    story.append(Spacer(1, ph * 0.20))
    story.append(Paragraph("AI-Learning-Lab", st["cover_s"]))
    story.append(Spacer(1, 6))
    logo = Table([[""]], colWidths=[38], rowHeights=[4])
    logo.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), TEAL)]))
    story.append(logo)
    story.append(Spacer(1, 22))
    story.append(Paragraph(esc(title), st["cover_t"]))
    story.append(Spacer(1, 12))
    for line in meta:
        story.append(Paragraph(inline(line), st["cover_s"]))
    story.append(Spacer(1, ph * 0.12))
    story.append(Paragraph(
        "本教材所有实验数字来自本机真实运行。<br/>"
        "复现：experiments/exp-01-gradient-descent/run_experiment.py",
        st["caption"]))
    story.append(PageBreak())

    # ------- 目录 -------
    story.append(Paragraph("目录", st["h1"]))
    story.append(Spacer(1, 8))
    for kind, payload in blocks:
        if kind == "h2":
            story.append(Paragraph("　" + inline(payload), st["toc"]))
        elif kind == "h3":
            story.append(Paragraph("　　· " + inline(payload), st["caption"]))
    story.append(PageBreak())

    # ------- 正文 -------
    for kind, payload in blocks:
        if kind == "h2":
            story.append(Paragraph(inline(payload), st["h2"]))
        elif kind == "h3":
            story.append(Paragraph(inline(payload), st["h3"]))
        elif kind == "h4":
            story.append(Paragraph(inline(payload), st["h3"]))
        elif kind == "p":
            story.append(Paragraph(inline(payload), st["body"]))
        elif kind == "quote":
            q = Table([[Paragraph(inline(payload), st["quote"])]],
                      colWidths=[avail - 10])
            q.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F2F6F5")),
                ("LINEBEFORE", (0, 0), (0, -1), 2.2, TEAL),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]))
            story.append(q)
            story.append(Spacer(1, base_gap(mobile)))
        elif kind == "code":
            body = esc(payload).replace("\n", "<br/>").replace(" ", "&nbsp;")
            story.append(Paragraph(body, st["code"]))
            story.append(Spacer(1, base_gap(mobile)))
        elif kind == "ul":
            items = [ListItem(Paragraph(inline(x), st["bullet"]), leftIndent=14)
                     for x in payload]
            story.append(ListFlowable(items, bulletType="bullet",
                                      bulletFontName="CN", bulletFontSize=8,
                                      start="•", leftIndent=12))
            story.append(Spacer(1, base_gap(mobile) * 0.6))
        elif kind == "table":
            story.append(make_table(payload, st, avail))
            story.append(Spacer(1, base_gap(mobile)))
        elif kind == "img":
            alt, rel = payload
            # 教材中的图片路径是相对 textbooks/ 写的（如 ../diagrams/x.png），
            # 因此必须 resolve() 归一化 ".."，否则会拼出错误路径。
            p = (HERE / rel).resolve()
            if not p.exists():
                p = (ROOT / rel).resolve()
            if p.exists():
                from PIL import Image as PILImage
                with PILImage.open(p) as im:
                    iw, ih = im.size
                target_w = avail * (0.96 if mobile else 1.0)
                target_h = target_w * ih / iw
                max_h = ph * (0.42 if mobile else 0.46)
                if target_h > max_h:
                    target_h = max_h
                    target_w = target_h * iw / ih
                story.append(KeepTogether([
                    Image(str(p), width=target_w, height=target_h),
                    Paragraph(inline(alt), st["caption"]),
                ]))
                story.append(Spacer(1, base_gap(mobile) * 0.5))
            else:
                story.append(Paragraph(f"[缺图: {rel}]", st["caption"]))

    doc.build(story)
    return out


def base_gap(mobile: bool):
    return 9 if mobile else 8


if __name__ == "__main__":
    b5 = build_pdf(False, HERE / "K01-03-gradient-descent-B5.pdf")
    mb = build_pdf(True, HERE / "K01-03-gradient-descent-mobile.pdf")
    for p in (b5, mb):
        print(f"[ok] {p.name}  {p.stat().st_size/1024:.0f} KB")

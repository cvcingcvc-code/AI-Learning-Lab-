"""
统一课程教材构建器
==================
一个脚本，任意课程。输入课程元数据 + Markdown + 图解目录，输出：
  - {lesson}-B5.pdf        系统阅读版
  - {lesson}-mobile.pdf    手机版
  - {lesson}.pptx          可编辑课件  ← 由 lesson JSON 的 slides 段驱动
  - {lesson}.md            教材原文（不做处理，只复制引用）

设计取舍：
  内容只有一个来源（Markdown）。PPT 不复用 PDF 排版，而是从结构化的
  slides 定义生成，因为「讲课」和「阅读」是不同的信息密度。

用法：
  python scripts/build_lesson.py K01-02
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from lib_theme import (PAPER, INK, INK_SOFT, BLUE, TEAL, TEAL_L, TEAL_XL,
                       GREY, GREY_L, RULE, WARN, WHITE, FONT_CN, FONT_MONO,
                       FONT_CN_FILE, FONT_CN_BOLD_FILE, PDF_MARGIN_MM)

# ============================================================================
#  PDF
# ============================================================================
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import B5 as B5_PAGE, A5 as A5_PAGE
from reportlab.lib.styles import ParagraphStyle, StyleSheet1
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, Image, KeepTogether,
                               ListFlowable, ListItem, PageBreak,
                               PageTemplate, Paragraph, Spacer, Table, TableStyle)

_FONTS_READY = False

# CJK 字符宽度缓冲：实测 ReportLab 行末字符可能超出 0~9pt，收窄 Frame 规避
WIDTH_SAFETY = 6


def _ensure_fonts():
    global _FONTS_READY
    if _FONTS_READY:
        return
    pdfmetrics.registerFont(TTFont("CN", FONT_CN_FILE, subfontIndex=0))
    pdfmetrics.registerFont(TTFont("CN-B", FONT_CN_BOLD_FILE, subfontIndex=0))
    pdfmetrics.registerFontFamily("CN", normal="CN", bold="CN-B",
                                  italic="CN", boldItalic="CN-B")
    _FONTS_READY = True


def _c(h: str):
    return colors.HexColor(h)


def _esc(t: str) -> str:
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _inline(t: str) -> str:
    """Markdown 行内标记 → reportlab 支持的子集标签。

    顺序很关键（ERR-2026-12-12-09）：**先把 code span 抽成占位符**，再做强调替换。
    否则像 `diagrams/fig-k0102-*` 这类含 glob 通配符的路径，其 * 会与
    行首行尾的斜体 * 配成一对，生成孤立的 <i>，reportlab 直接抛
    Parse error: saw </i> instead of expected </font>，整份 PDF 构建失败。
    用占位符把 code 内容隔离后，强调规则只看得到真正的正文。
    """
    t = _esc(t)

    stash: list[str] = []

    def _hold(m):
        stash.append(m.group(1))
        return f"\x00{len(stash) - 1}\x00"

    t = re.sub(r"`(.+?)`", _hold, t)

    t = re.sub(r"\[(.+?)\]\((.+?)\)",
               r'<link href="\2" color="#4A8B87">\1</link>', t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    # 强调定界符必须是「左侧有边界」，否则 filename-*.pdf 会被当成斜体起头
    t = re.sub(r"(?:^|(?<=[\s（【「]))\*(?![\s*])([^*\n]+?)(?<![\s*])\*"
               r"(?=$|[\s）】」。，、；：！？])", r"<i>\1</i>", t)

    t = re.sub(r"\x00(\d+)\x00",
               lambda m: ('<font face="Courier" size="9" color="#1F3A5F">'
                          + stash[int(m.group(1))] + '</font>'), t)
    return t


def _styles(mobile: bool) -> StyleSheet1:
    ss = StyleSheet1()
    base = 10.5 if mobile else 9.6
    lead = base * 1.95
    h1 = 22 if mobile else 20
    h2 = 15 if mobile else 13.5
    h3 = 12.5 if mobile else 11.5

    ss.add(ParagraphStyle("body", fontName="CN", fontSize=base, leading=lead,
                          textColor=_c(INK), alignment=TA_JUSTIFY,
                          spaceAfter=base * 0.55, wordWrap="CJK"))
    ss.add(ParagraphStyle("h1", fontName="CN-B", fontSize=h1, leading=h1 * 1.35,
                          textColor=_c(BLUE), spaceBefore=2,
                          spaceAfter=h1 * 0.5, wordWrap="CJK"))
    ss.add(ParagraphStyle("h2", fontName="CN-B", fontSize=h2, leading=h2 * 1.5,
                          textColor=_c(BLUE), spaceBefore=h2 * 1.15,
                          spaceAfter=h2 * 0.5, wordWrap="CJK"))
    ss.add(ParagraphStyle("h3", fontName="CN-B", fontSize=h3, leading=h3 * 1.55,
                          textColor=_c(TEAL), spaceBefore=h3,
                          spaceAfter=h3 * 0.4, wordWrap="CJK"))
    ss.add(ParagraphStyle("quote", fontName="CN", fontSize=base * 0.95,
                          leading=lead * 0.95, textColor=_c(BLUE),
                          leftIndent=8, rightIndent=4, spaceBefore=4,
                          spaceAfter=base * 0.7, wordWrap="CJK"))
    ss.add(ParagraphStyle("code", fontName=FONT_MONO, fontSize=base * 0.86,
                          leading=base * 1.6, textColor=_c("#24405E"),
                          leftIndent=8, spaceBefore=3, spaceAfter=8,
                          backColor=_c("#F4F2EE"), wordWrap="CJK",
                          borderPadding=(6, 6, 6, 6)))
    ss.add(ParagraphStyle("bullet", fontName="CN", fontSize=base,
                          leading=lead * 0.97, textColor=_c(INK),
                          leftIndent=12, bulletIndent=2,
                          spaceAfter=base * 0.3, wordWrap="CJK",
                          alignment=TA_LEFT))
    ss.add(ParagraphStyle("caption", fontName="CN", fontSize=base * 0.82,
                          leading=base * 1.4, textColor=_c(GREY),
                          alignment=TA_CENTER, spaceBefore=3,
                          spaceAfter=base, wordWrap="CJK"))
    ss.add(ParagraphStyle("tcell", fontName="CN", fontSize=base * 0.82,
                          leading=base * 1.35, textColor=_c(INK), wordWrap="CJK"))
    ss.add(ParagraphStyle("tcellb", fontName="CN-B", fontSize=base * 0.82,
                          leading=base * 1.35, textColor=_c(BLUE), wordWrap="CJK"))
    ss.add(ParagraphStyle("cover_t", fontName="CN-B",
                          fontSize=30 if mobile else 28, leading=40,
                          textColor=_c(BLUE), spaceAfter=14, wordWrap="CJK"))
    ss.add(ParagraphStyle("cover_s", fontName="CN", fontSize=11,
                          leading=20, textColor=_c(GREY), wordWrap="CJK"))
    ss.add(ParagraphStyle("toc", fontName="CN", fontSize=base * 0.95,
                          leading=base * 1.9, textColor=_c(INK), wordWrap="CJK"))
    return ss


def _page_cb(mobile: bool, short_title: str):
    pagesize = A5_PAGE if mobile else B5_PAGE

    def cb(canvas, doc):
        canvas.saveState()
        w, h = pagesize
        canvas.setFillColor(_c(PAPER))
        canvas.rect(0, 0, w, h, stroke=0, fill=1)
        if doc.page > 1:
            m = PDF_MARGIN_MM["A5" if mobile else "B5"] * mm
            canvas.setStrokeColor(_c(RULE))
            canvas.setLineWidth(0.5)
            canvas.line(m, h - m * 0.62, w - m, h - m * 0.62)
            canvas.setFont("CN", 7.5 if mobile else 8)
            canvas.setFillColor(_c(GREY))
            canvas.drawString(m, h - m * 0.52, short_title[:46])
            canvas.drawRightString(w - m, h - m * 0.52, "AI-Learning-Lab")
            canvas.setFont("CN", 8)
            canvas.drawCentredString(w / 2, m * 0.5, str(doc.page))
        canvas.restoreState()

    return cb


def _parse_md(md: str):
    lines = md.splitlines()
    title = ""
    meta: list[str] = []
    blocks: list[tuple[str, object]] = []
    i, n = 0, len(lines)

    while i < n and not lines[i].startswith("# "):
        i += 1
    if i < n:
        title = lines[i][2:].strip()
        i += 1

    while i < n:
        ln = lines[i].strip()
        if ln.startswith(">"):
            meta.append(ln.lstrip("> ").strip())
            i += 1
        elif ln in ("", "---"):
            i += 1
        else:
            break

    buf_para: list[str] = []
    buf_list: list[str] = []
    buf_code: list[str] = []
    buf_table: list[list[str]] = []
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
        s = raw.strip()

        if s.startswith("```"):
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

        if s.startswith("|") and s.endswith("|"):
            flush()
            cells = [c.strip() for c in s.strip("|").split("|")]
            if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                buf_table.append(cells)
            i += 1
            continue
        if buf_table:
            blocks.append(("table", list(buf_table)))
            buf_table = []

        m = re.match(r"!\[(.*?)\]\((.*?)\)", s)
        if m:
            flush()
            blocks.append(("img", (m.group(1), m.group(2))))
            i += 1
            continue

        m = re.match(r"^(#{2,4})\s+(.*)$", s)
        if m:
            flush()
            blocks.append((f"h{len(m.group(1))}", m.group(2).strip()))
            i += 1
            continue

        if s == "---":
            flush()
            i += 1
            continue

        if s.startswith(">"):
            flush()
            q = [s.lstrip("> ").strip()]
            i += 1
            while i < n and lines[i].strip().startswith(">"):
                q.append(lines[i].strip().lstrip("> ").strip())
                i += 1
            blocks.append(("quote", " ".join(x for x in q if x)))
            continue

        m = re.match(r"^([-*]|\d+\.)\s+(.*)$", s)
        if m:
            if buf_para:
                blocks.append(("p", " ".join(buf_para)))
                buf_para = []
            buf_list.append(m.group(2).strip())
            i += 1
            continue

        if s == "":
            flush()
            i += 1
            continue

        if buf_list:
            blocks.append(("ul", list(buf_list)))
            buf_list = []
        buf_para.append(s)
        i += 1

    flush()
    return title, meta, blocks


def _table(rows: list[list[str]], st, avail: float):
    ncol = max(len(r) for r in rows)
    rows = [r + [""] * (ncol - len(r)) for r in rows]
    data = []
    for ri, r in enumerate(rows):
        style = st["tcellb"] if ri == 0 else st["tcell"]
        data.append([Paragraph(_inline(c), style) for c in r])
    if ncol == 2:
        widths = [avail * 0.38, avail * 0.62]
    elif ncol == 3:
        widths = [avail * 0.32, avail * 0.14, avail * 0.54]
    elif ncol == 4:
        widths = [avail * 0.26, avail * 0.24, avail * 0.24, avail * 0.26]
    else:
        widths = [avail / ncol] * ncol
    t = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), _c(TEAL_L)),
        ("TEXTCOLOR", (0, 0), (-1, 0), _c(BLUE)),
        ("GRID", (0, 0), (-1, -1), 0.4, _c(RULE)),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, _c("#FCFBF9")]),
    ]))
    return t


def build_pdf(md_path: Path, out: Path, mobile: bool,
              diagram_dir: Path, subtitle: str = "") -> Path:
    _ensure_fonts()
    pagesize = A5_PAGE if mobile else B5_PAGE
    pw, ph = pagesize
    key = "A5" if mobile else "B5"
    m = PDF_MARGIN_MM[key] * mm
    st = _styles(mobile)

    md = md_path.read_text(encoding="utf-8")
    title, meta, blocks = _parse_md(md)

    doc = BaseDocTemplate(
        str(out), pagesize=pagesize,
        leftMargin=m, rightMargin=m, topMargin=m * 1.25, bottomMargin=m * 1.15,
        title=f"{title} — AI-Learning-Lab", author="AI-Learning-Lab",
        subject=subtitle or "AI 零基础系统课程",
    )
    avail = pw - 2 * m - WIDTH_SAFETY
    frame = Frame(m, m * 1.15, avail, ph - m * 2.4, id="normal",
                  leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([PageTemplate(id="main", frames=[frame],
                                       onPage=_page_cb(mobile, title))])

    story: list = []
    story.append(Spacer(1, ph * 0.18))
    story.append(Paragraph("AI-Learning-Lab", st["cover_s"]))
    story.append(Spacer(1, 6))
    bar = Table([[""]], colWidths=[38], rowHeights=[4])
    bar.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), _c(TEAL))]))
    story.append(bar)
    story.append(Spacer(1, 22))
    story.append(Paragraph(_esc(title), st["cover_t"]))
    story.append(Spacer(1, 12))
    for line in meta:
        story.append(Paragraph(_inline(line), st["cover_s"]))
    story.append(Spacer(1, ph * 0.10))
    story.append(Paragraph(
        "本教材所有实验数字来自本机真实运行，可在 experiments/ 下复现。",
        st["caption"]))
    story.append(PageBreak())

    story.append(Paragraph("目录", st["h1"]))
    story.append(Spacer(1, 8))
    for kind, payload in blocks:
        if kind == "h2":
            story.append(Paragraph("　" + _inline(str(payload)), st["toc"]))
        elif kind == "h3":
            story.append(Paragraph("　　· " + _inline(str(payload)), st["caption"]))
    story.append(PageBreak())

    for kind, payload in blocks:
        if kind in ("h2", "h3"):
            story.append(Paragraph(_inline(str(payload)), st[kind]))
        elif kind == "h4":
            story.append(Paragraph(_inline(str(payload)), st["h3"]))
        elif kind == "p":
            story.append(Paragraph(_inline(str(payload)), st["body"]))
        elif kind == "quote":
            q = Table([[Paragraph(_inline(str(payload)), st["quote"])]],
                      colWidths=[avail - 10])
            q.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), _c(TEAL_XL)),
                ("LINEBEFORE", (0, 0), (0, -1), 2.2, _c(TEAL)),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]))
            story.append(q)
            story.append(Spacer(1, 9 if mobile else 8))
        elif kind == "code":
            body = _esc(str(payload)).replace("\n", "<br/>").replace(" ", "&nbsp;")
            story.append(Paragraph(body, st["code"]))
            story.append(Spacer(1, 9 if mobile else 8))
        elif kind == "ul":
            items = [ListItem(Paragraph(_inline(x), st["bullet"]), leftIndent=14)
                     for x in payload]  # type: ignore[union-attr]
            story.append(ListFlowable(items, bulletType="bullet",
                                      bulletFontName="CN", bulletFontSize=8,
                                      start="•", leftIndent=12))
            story.append(Spacer(1, 5))
        elif kind == "table":
            story.append(_table(list(payload), st, avail))  # type: ignore[arg-type]
            story.append(Spacer(1, 9 if mobile else 8))
        elif kind == "img":
            alt, rel = payload  # type: ignore[misc]
            cand = [(md_path.parent / rel).resolve(),
                    (ROOT / rel).resolve(),
                    (diagram_dir / Path(rel).name).resolve()]
            p = next((c for c in cand if c.exists()), None)
            if p is None:
                story.append(Paragraph(f"[缺图: {rel}]", st["caption"]))
                continue
            from PIL import Image as PILImage
            with PILImage.open(p) as im:
                iw, ih = im.size
            tw = avail * (0.96 if mobile else 1.0)
            th = tw * ih / iw
            max_h = ph * (0.44 if mobile else 0.48)
            if th > max_h:
                th = max_h
                tw = th * iw / ih
            story.append(KeepTogether([
                Image(str(p), width=tw, height=th),
                Paragraph(_inline(alt), st["caption"]),
            ]))
            story.append(Spacer(1, 4))

    doc.build(story)
    return out


# ============================================================================
#  PPTX
# ============================================================================
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt


def _rgb(h: str) -> RGBColor:
    h = h.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


class Deck:
    def __init__(self):
        self.prs = Presentation()
        self.prs.slide_width = Inches(13.333)
        self.prs.slide_height = Inches(7.5)
        self.W = self.prs.slide_width
        self.H = self.prs.slide_height

    def blank(self):
        s = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, self.W, self.H)
        bg.fill.solid()
        bg.fill.fore_color.rgb = _rgb(PAPER)
        bg.line.fill.background()
        bg.shadow.inherit = False
        return s

    def _rect(self, s, color, l, t, w, h, shape=MSO_SHAPE.RECTANGLE, line=None):
        sh = s.shapes.add_shape(shape, l, t, w, h)
        sh.fill.solid()
        sh.fill.fore_color.rgb = _rgb(color)
        if line:
            sh.line.color.rgb = _rgb(line)
            sh.line.width = Pt(1)
        else:
            sh.line.fill.background()
        sh.shadow.inherit = False
        return sh

    def text(self, s, txt, l, t, w, h, size=18, color=INK, bold=False,
             align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.35):
        tb = s.shapes.add_textbox(l, t, w, h)
        tf = tb.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = anchor
        tf.margin_left = 0; tf.margin_right = 0
        tf.margin_top = 0; tf.margin_bottom = 0
        for i, line in enumerate(str(txt).split("\n")):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = align
            p.line_spacing = spacing
            r = p.add_run()
            r.text = line
            r.font.size = Pt(size)
            r.font.color.rgb = _rgb(color)
            r.font.bold = bold
            r.font.name = FONT_CN
        return tb

    def bar(self, s, top=0.55):
        self._rect(s, TEAL, Inches(0.85), Inches(top),
                   Inches(0.55), Inches(0.06))

    def head(self, s, title):
        self.bar(s)
        self.text(s, title, Inches(0.85), Inches(0.78), Inches(11.6),
                  Inches(0.72), size=27, color=BLUE, bold=True)

    # ---- 幻灯片类型 ----
    def cover(self, title, sub, kicker=""):
        s = self.blank()
        self._rect(s, TEAL, Inches(0.85), Inches(2.35),
                   Inches(0.55), Inches(0.06))
        if kicker:
            self.text(s, kicker, Inches(0.85), Inches(2.55), Inches(9),
                      Inches(0.4), size=13, color=TEAL, bold=True)
            ty = Inches(2.95)
        else:
            ty = Inches(2.7)
        self.text(s, title, Inches(0.85), ty, Inches(11.4), Inches(1.8),
                  size=40, color=BLUE, bold=True, spacing=1.4)
        self.text(s, sub, Inches(0.85), ty + Inches(1.5), Inches(10.8),
                  Inches(1.2), size=16, color=GREY, spacing=1.55)
        return s

    def section(self, num, title, sub=""):
        s = self.blank()
        self.text(s, num, Inches(0.85), Inches(2.5), Inches(2), Inches(1.0),
                  size=58, color=TEAL_L, bold=True)
        self.text(s, title, Inches(0.85), Inches(3.35), Inches(11.2),
                  Inches(1.0), size=34, color=BLUE, bold=True)
        if sub:
            self.text(s, sub, Inches(0.9), Inches(4.4), Inches(10.6),
                      Inches(0.8), size=16, color=GREY)
        return s

    def bullets(self, title, items, note=None):
        s = self.blank()
        self.head(s, title)
        # 纵向预算：条目多时必须自适应压缩行距，否则会压到底部注释上
        # （几何校验器报 overlap ratio 0.81，ERR-2026-12-12-10）。
        # unit 的单位就是英寸，直接累加即为所需高度，不要再乘系数。
        y_top = 1.55
        y_floor = 6.0 if note else 6.95
        unit = [1.2 if isinstance(it, (tuple, list)) and len(it) > 1 else 0.6
                for it in items]
        need = sum(unit)
        avail = y_floor - y_top
        k = 1.0 if need <= avail else max(0.5, avail / need)
        y = Inches(y_top)
        for it, u in zip(items, unit):
            if isinstance(it, (tuple, list)):
                main, sub = it[0], it[1] if len(it) > 1 else ""
                self.text(s, main, Inches(0.95), y, Inches(11.5),
                          Inches(0.45 * k), size=19 * max(k, 0.82),
                          color=INK, bold=True)
                y += Inches(0.5 * k)
                if sub:
                    self.text(s, sub, Inches(1.35), y, Inches(11.0),
                              Inches(0.55 * k), size=14.5 * max(k, 0.82),
                              color=GREY, spacing=1.4)
                    y += Inches(0.7 * k)
            else:
                self.text(s, "· " + str(it), Inches(0.95), y, Inches(11.5),
                          Inches(0.45 * k), size=19 * max(k, 0.82), color=INK)
                y += Inches(0.6 * k)
        if note:
            self._rect(s, TEAL_L, Inches(0.9), Inches(6.25),
                       Inches(11.5), Inches(0.78),
                       shape=MSO_SHAPE.ROUNDED_RECTANGLE)
            self.text(s, note, Inches(1.15), Inches(6.42), Inches(11.0),
                      Inches(0.5), size=13.5, color=BLUE, bold=True)
        return s

    def figure(self, title, img: Path, caption=""):
        s = self.blank()
        self.head(s, title)
        from PIL import Image as PILImage
        if not img.exists():
            self.text(s, f"[缺图] {img.name}", Inches(1), Inches(3),
                      Inches(10), Inches(1), size=16, color=WARN)
            return s
        with PILImage.open(img) as im:
            ratio = im.height / im.width
        iw = Inches(11.4)
        ih = Emu(int(iw * ratio))
        if ih > Inches(4.5):
            ih = Inches(4.5)
            iw = Emu(int(ih / ratio))
        s.shapes.add_picture(str(img), Emu(int((self.W - iw) / 2)),
                             Inches(1.68), width=iw, height=ih)
        if caption:
            self.text(s, caption, Inches(0.95), Inches(6.6), Inches(11.5),
                      Inches(0.6), size=13.5, color=GREY, spacing=1.35)
        return s

    def stats(self, title, items):
        """items: [(big, label, sub), ...] 最多 4 个"""
        s = self.blank()
        self.head(s, title)
        n = len(items)
        gap = Inches(0.32)
        total = Inches(11.55)
        cw = Emu(int((total - gap * (n - 1)) / n))
        for i, (big, label, sub) in enumerate(items):
            x = Emu(int(Inches(0.88) + i * (cw + gap)))
            self._rect(s, WHITE, x, Inches(2.1), cw, Inches(2.45),
                       shape=MSO_SHAPE.ROUNDED_RECTANGLE, line=RULE)
            inner = Emu(int(cw - Inches(0.56)))
            self.text(s, big, x + Inches(0.28), Inches(2.38), inner,
                      Inches(0.85), size=32, color=TEAL, bold=True)
            self.text(s, label, x + Inches(0.28), Inches(3.22), inner,
                      Inches(0.45), size=15, color=INK, bold=True)
            self.text(s, sub, x + Inches(0.28), Inches(3.7), inner,
                      Inches(0.7), size=12, color=GREY, spacing=1.35)
        return s

    def formula(self, title, formula, points, note=""):
        s = self.blank()
        self.head(s, title)
        box_w = Inches(10.3)
        box_h = Inches(1.15)
        # 公式框高度固定，字号必须按「能塞进几行」反推，否则长公式会溢出
        # （几何校验器报 deficit 27.8pt，ERR-2026-12-12-10）。
        # 宽度估算：CJK 1.0em，ASCII 0.56em。Pt 与 Emu 的换算用 Emu(1)*Pt(1)。
        txt = str(formula)
        em = sum(1.0 if ord(ch) > 0x2E80 else 0.56 for ch in txt)
        # 留 8% 宽度余量：粗体 CJK 的实际宽度略大于 1.0em，
        # 按「刚好占满」估算会判成一行、渲染时却换行（ERR-2026-12-12-10 第二次）。
        usable_pt = (10.3 * 72 - 36) * 0.92
        size = 26
        for cand in (26, 23, 21, 20, 18, 16, 15, 14, 13, 12):
            per_line = usable_pt / cand      # 一行能放多少个 em
            lines = max(1, int(-(-em // max(per_line, 1e-9))))
            if lines * cand * 1.32 <= 62:    # 可用高度约 62pt
                size = cand
                break
        else:
            size = 12
        lines = max(1, int(-(-em // max(usable_pt / size, 1e-9))))
        th = int(Pt(size * 1.32 * lines))
        top = int(Inches(1.95) + (box_h - th) // 2)
        self._rect(s, WHITE, Inches(1.5), Inches(1.95), box_w, box_h,
                   shape=MSO_SHAPE.ROUNDED_RECTANGLE, line=TEAL)
        self.text(s, formula, Inches(1.75), Emu(top),
                  Emu(int(box_w - Inches(0.5))), Emu(th),
                  size=size, color=BLUE, bold=True, align=PP_ALIGN.CENTER,
                  spacing=1.32)
        y = Inches(3.45)
        for p in points:
            self.text(s, p, Inches(1.0), y, Inches(11.4), Inches(0.55),
                      size=17, color=INK, spacing=1.5)
            y += Inches(0.62)
        if note:
            self.text(s, note, Inches(1.0), Inches(6.3), Inches(11.4),
                      Inches(0.6), size=13.5, color=GREY, spacing=1.4)
        return s

    def table(self, title, header, rows, note="", col_ratio=None):
        s = self.blank()
        self.head(s, title)
        ncol = len(header)
        avail = Inches(11.5)
        if col_ratio:
            widths = [Emu(int(avail * r)) for r in col_ratio]
        else:
            widths = [Emu(int(avail / ncol))] * ncol
        top = Inches(1.75)
        rh = Inches(0.46)
        x = Inches(0.9)
        # 表头
        for j, h in enumerate(header):
            self._rect(s, TEAL_L, Emu(int(x)), top, widths[j], rh)
            self.text(s, h, Emu(int(x + Inches(0.12))), Emu(int(top + Inches(0.1))),
                      Emu(int(widths[j] - Inches(0.2))), Inches(0.3),
                      size=13, color=BLUE, bold=True)
            x = Emu(int(x + widths[j]))
        # 数据
        y = Emu(int(top + rh))
        for i, r in enumerate(rows):
            x = Inches(0.9)
            fill = WHITE if i % 2 == 0 else "#FCFBF9"
            for j, cell in enumerate(r):
                self._rect(s, fill, Emu(int(x)), y, widths[j], rh, line=RULE)
                self.text(s, str(cell), Emu(int(x + Inches(0.12))),
                          Emu(int(y + Inches(0.1))),
                          Emu(int(widths[j] - Inches(0.2))), Inches(0.3),
                          size=13, color=INK)
                x = Emu(int(x + widths[j]))
            y = Emu(int(y + rh))
        if note:
            self.text(s, note, Inches(0.95), Inches(6.55), Inches(11.4),
                      Inches(0.5), size=13, color=GREY)
        return s

    def statement(self, kicker, big, body=""):
        s = self.blank()
        self._rect(s, TEAL, Inches(0.85), Inches(2.0),
                   Inches(0.55), Inches(0.06))
        self.text(s, kicker, Inches(0.85), Inches(2.2), Inches(11),
                  Inches(0.45), size=14, color=TEAL, bold=True)
        self.text(s, big, Inches(0.85), Inches(2.7), Inches(11.6),
                  Inches(1.6), size=33, color=BLUE, bold=True, spacing=1.45)
        if body:
            self.text(s, body, Inches(0.88), Inches(4.5), Inches(11.2),
                      Inches(1.6), size=17, color=INK_SOFT, spacing=1.65)
        return s

    def save(self, out: Path):
        self.prs.save(str(out))
        return len(self.prs.slides._sldIdLst)


# ============================================================================
#  课程构建入口
# ============================================================================
def build_lesson(lesson_id: str, root: Path | None = None) -> dict:
    root = root or ROOT
    meta_path = root / "curriculum" / "_lessons" / f"{lesson_id}.json"
    if not meta_path.exists():
        raise FileNotFoundError(f"缺少课程定义: {meta_path}")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))

    md_path = root / meta["markdown"]
    if not md_path.exists():
        raise FileNotFoundError(f"缺少教材: {md_path}")

    dia_dir = root / "diagrams"
    out_dir_text = root / "textbooks"
    out_dir_slide = root / "slides"
    out_dir_text.mkdir(parents=True, exist_ok=True)
    out_dir_slide.mkdir(parents=True, exist_ok=True)

    result = {"lesson": lesson_id, "artifacts": {}, "errors": []}

    # --- PDF ---
    for mobile in (False, True):
        suffix = "mobile" if mobile else "B5"
        out = out_dir_text / f"{lesson_id}-{suffix}.pdf"
        try:
            build_pdf(md_path, out, mobile, dia_dir,
                      subtitle=meta.get("subtitle", ""))
            result["artifacts"][f"pdf_{suffix}"] = str(out.relative_to(root))
        except Exception as e:  # noqa: BLE001
            result["errors"].append(f"pdf_{suffix}: {type(e).__name__}: {e}")
            traceback.print_exc()

    # --- PPTX ---
    deck = Deck()
    try:
        for slide in meta.get("slides", []):
            t = slide.get("type")
            if t == "cover":
                deck.cover(slide["title"], slide.get("sub", ""),
                           slide.get("kicker", ""))
            elif t == "section":
                deck.section(slide["num"], slide["title"], slide.get("sub", ""))
            elif t == "bullets":
                deck.bullets(slide["title"], slide["items"],
                             slide.get("note"))
            elif t == "figure":
                deck.figure(slide["title"], root / slide["img"],
                            slide.get("caption", ""))
            elif t == "stats":
                deck.stats(slide["title"], slide["items"])
            elif t == "formula":
                deck.formula(slide["title"], slide["formula"],
                             slide.get("points", []), slide.get("note", ""))
            elif t == "table":
                deck.table(slide["title"], slide["header"], slide["rows"],
                           slide.get("note", ""), slide.get("col_ratio"))
            elif t == "statement":
                deck.statement(slide["kicker"], slide["big"],
                               slide.get("body", ""))
            else:
                result["errors"].append(f"unknown slide type: {t}")
        out_pptx = out_dir_slide / f"{lesson_id}.pptx"
        n = deck.save(out_pptx)
        result["artifacts"]["pptx"] = str(out_pptx.relative_to(root))
        result["slide_count"] = n
    except Exception as e:  # noqa: BLE001
        result["errors"].append(f"pptx: {type(e).__name__}: {e}")
        traceback.print_exc()

    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("lesson", nargs="+", help="课程编号，如 K01-02")
    args = ap.parse_args()
    for lid in args.lesson:
        r = build_lesson(lid)
        print(f"[{lid}] slides={r.get('slide_count')} "
              f"artifacts={len(r['artifacts'])} errors={len(r['errors'])}")
        for e in r["errors"]:
            print("   ERROR:", e)

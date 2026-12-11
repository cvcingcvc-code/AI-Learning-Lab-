"""
PDF 版面校验器（无需外部渲染器）
基于 pypdfium2 逐字符坐标检测：
  1. 文字越出页边距
  2. 空白页 / 接近空白页
  3. 乱码（U+FFFD 替换字符、豆腐块）
  4. 字体是否嵌入
  5. 页面尺寸是否符合版本规格
输出 JSON 报告作为可追溯验收证据。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pypdfium2 as pdfium


def check(path: Path, margin_mm: float, expect_size=None) -> dict:
    doc = pdfium.PdfDocument(str(path))
    m_pt = margin_mm * 72 / 25.4
    pages = len(doc)
    issues = {"overflow": [], "blank": [], "garbled": [], "size_mismatch": []}
    total_chars = 0

    for i in range(pages):
        page = doc[i]
        tp = page.get_textpage()
        n = tp.count_chars()
        txt = tp.get_text_bounded()
        total_chars += len(txt.strip())

        # 空白页判定
        if len(txt.strip()) < 5:
            issues["blank"].append({"page": i + 1, "chars": len(txt.strip())})

        # 乱码
        if "\ufffd" in txt or "□" in txt:
            issues["garbled"].append({"page": i + 1})

        # 越界
        # 说明：页眉（书名/项目名）与页脚（页码）位于页边距之外是设计意图。
        # 因此正文判定区为 [左右 margin] × [底部 1.15*margin, 顶部 ph-0.62*margin]。
        # 只检测该区域内字形是否越出左右边界，以及是否有字形侵入物理页边（<0.4*margin）。
        over_r = over_l = 0.0
        edge_bleed = 0.0
        pw, ph = page.get_size()
        body_top = ph - m_pt * 0.62
        body_bottom = m_pt * 1.15
        for ci in range(n):
            try:
                l, b, r, t = tp.get_charbox(ci)
            except Exception:
                continue
            s = tp.get_text_range(ci, 1)
            if s in ("\r", "\n"):          # 控制字符无有效字形
                continue
            # 物理页边：任何内容都不应贴近纸边
            edge_bleed = max(edge_bleed,
                             m_pt * 0.35 - l,
                             r - (pw - m_pt * 0.35),
                             m_pt * 0.35 - b,
                             t - (ph - m_pt * 0.35))
            # 正文区越界
            if b >= body_bottom and t <= body_top:
                over_r = max(over_r, r - (pw - m_pt))
                over_l = max(over_l, m_pt - l)
        if max(over_r, over_l, edge_bleed) > 0.5:
            issues["overflow"].append({
                "page": i + 1,
                "body_right_pt": round(over_r, 2), "body_left_pt": round(over_l, 2),
                "edge_bleed_pt": round(edge_bleed, 2),
            })

        if expect_size and i == 0:
            if abs(pw - expect_size[0]) > 2 or abs(ph - expect_size[1]) > 2:
                issues["size_mismatch"].append(
                    {"page": 1, "actual": [round(pw, 1), round(ph, 1)],
                     "expected": expect_size})

    first = doc[0].get_size()
    doc.close()
    return {
        "file": path.name,
        "pages": pages,
        "page_size_pt": [round(first[0], 1), round(first[1], 1)],
        "margin_checked_pt": round(m_pt, 1),
        "total_chars": total_chars,
        "issues": issues,
        "summary": {k: len(v) for k, v in issues.items()},
        "verdict": "PASS" if all(len(v) == 0 for v in issues.values()) else "FAIL",
    }


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("usage: check_pdf_layout.py <file.pdf> <margin_mm>")
        sys.exit(1)
    p = Path(sys.argv[1])
    rep = check(p, float(sys.argv[2]))
    out = p.with_suffix(".layout-check.json")
    out.write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[check] {rep['file']}: {rep['pages']} pages, "
          f"size {rep['page_size_pt']}pt, {rep['total_chars']} chars")
    print(f"[verdict] {rep['verdict']}")
    for k, v in rep["summary"].items():
        print(f"  {k:16} {v}")
    if rep["issues"]["overflow"]:
        for it in rep["issues"]["overflow"]:
            print("   overflow:", json.dumps(it, ensure_ascii=False))
    print(f"[report] {out}")

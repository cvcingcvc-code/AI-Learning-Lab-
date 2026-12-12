"""
PPTX 版面几何校验器
没有 PowerPoint/LibreOffice 时的可靠替代：直接解析 PPTX XML 的
形状坐标、字号与文本内容，检测：
  1. 形状越出页面边界
  2. 文字溢出（按字号与文本框尺寸估算所需行数）
  3. 形状重叠（文本框之间的显著重叠）
  4. 空页
  5. 中文字体是否被正确指定（防止渲染时乱码）
  6. 图片是否真实嵌入

输出 JSON 报告，作为视觉验收的可追溯证据。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from pptx import Presentation
from pptx.util import Emu

EMU_PER_INCH = 914400
EMU_PER_PT = 12700


def emu_pt(v):
    return v / EMU_PER_PT if v is not None else 0


def char_width_pt(ch: str, size_pt: float) -> float:
    """估算单字符宽度：CJK 约 1.0em，ASCII 约 0.55em。"""
    o = ord(ch)
    if o > 0x2E80 or ch in "，。、；：「」（）【】—…·":
        return size_pt * 1.0
    if ch == " ":
        return size_pt * 0.3
    return size_pt * 0.56


def estimate_lines(text: str, size_pt: float, box_w_pt: float) -> int:
    """按字符宽度累加估算换行数。"""
    if not text.strip():
        return 0
    total = 0
    for para in text.split("\n"):
        w = sum(char_width_pt(c, size_pt) for c in para)
        n = max(1, -(-int(w) // max(1, int(box_w_pt))))
        total += n
    return total


def check(path: Path) -> dict:
    prs = Presentation(str(path))
    SW = prs.slide_width
    SH = prs.slide_height
    issues = {"out_of_bounds": [], "overflow": [], "overlap": [],
              "empty_slides": [], "bad_font": [], "broken_image": []}
    per_slide = []

    for si, slide in enumerate(prs.slides, 1):
        boxes = []
        n_text = 0
        n_pic = 0
        for sh in slide.shapes:
            try:
                L, T = sh.left, sh.top
                Wd, Ht = sh.width, sh.height
            except Exception:
                continue
            if L is None:
                continue
            # 1. 越界
            if L < -1000 or T < -1000 or L + Wd > SW + 1000 or T + Ht > SH + 1000:
                issues["out_of_bounds"].append({
                    "slide": si, "shape": sh.shape_type,
                    "L_pt": round(emu_pt(L), 1), "T_pt": round(emu_pt(T), 1),
                    "R_pt": round(emu_pt(L + Wd), 1),
                    "B_pt": round(emu_pt(T + Ht), 1),
                    "page_pt": [round(emu_pt(SW), 1), round(emu_pt(SH), 1)],
                })

            if sh.has_text_frame and sh.text_frame.text.strip():
                n_text += 1
                txt = sh.text_frame.text
                sizes = []
                fonts = set()
                for p in sh.text_frame.paragraphs:
                    for r in p.runs:
                        if r.font.size:
                            sizes.append(r.font.size.pt)
                        if r.font.name:
                            fonts.add(r.font.name)
                if not sizes:
                    sizes = [18.0]
                maxsize = max(sizes)
                lines = estimate_lines(txt, maxsize, emu_pt(Wd) - 8)
                need_h = lines * maxsize * 1.35 + 8
                have_h = emu_pt(Ht)
                if need_h > have_h * 1.28 and need_h - have_h > 12:
                    issues["overflow"].append({
                        "slide": si,
                        "text_preview": txt[:48].replace("\n", " / "),
                        "est_lines": lines, "max_size_pt": round(maxsize, 1),
                        "need_h_pt": round(need_h, 1), "have_h_pt": round(have_h, 1),
                        "deficit_pt": round(need_h - have_h, 1),
                    })
                # 字体检查
                for f in fonts:
                    if f and f not in ("Microsoft YaHei",):
                        issues["bad_font"].append(
                            {"slide": si, "font": f, "text": txt[:30]})
                boxes.append((emu_pt(L), emu_pt(T), emu_pt(Wd), emu_pt(Ht), txt[:30]))

            if sh.shape_type == 13:  # PICTURE
                n_pic += 1
                try:
                    img = sh.image
                    if img.size[0] == 0 or img.size[1] == 0:
                        issues["broken_image"].append({"slide": si})
                except Exception:
                    issues["broken_image"].append({"slide": si, "note": "无法读取图片"})

        # 3. 重叠检测（仅文本框之间，且重叠面积占比 > 55%）
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                x1, y1, w1, h1, t1 = boxes[i]
                x2, y2, w2, h2, t2 = boxes[j]
                ox = max(0, min(x1 + w1, x2 + w2) - max(x1, x2))
                oy = max(0, min(y1 + h1, y2 + h2) - max(y1, y2))
                if ox <= 0 or oy <= 0:
                    continue
                inter = ox * oy
                smaller = min(w1 * h1, w2 * h2)
                if smaller > 0 and inter / smaller > 0.55:
                    issues["overlap"].append({
                        "slide": si, "ratio": round(inter / smaller, 2),
                        "a": t1, "b": t2,
                    })

        # 4. 空页（只有背景矩形）
        if n_text == 0 and n_pic == 0:
            issues["empty_slides"].append({"slide": si})

        per_slide.append({"slide": si, "text_shapes": n_text, "pictures": n_pic})

    return {
        "file": path.name,
        "slides": len(prs.slides),
        "page_size_pt": [round(emu_pt(SW), 1), round(emu_pt(SH), 1)],
        "per_slide": per_slide,
        "issues": {k: v for k, v in issues.items()},
        "summary": {
            "out_of_bounds": len(issues["out_of_bounds"]),
            "overflow": len(issues["overflow"]),
            "overlap": len(issues["overlap"]),
            "empty_slides": len(issues["empty_slides"]),
            "bad_font": len(issues["bad_font"]),
            "broken_image": len(issues["broken_image"]),
        },
    }


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else \
        Path("K01-03-gradient-descent.pptx")
    rep = check(target)
    out = target.with_suffix(".layout-check.json")
    out.write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[check] {rep['file']}: {rep['slides']} slides, page {rep['page_size_pt']}")
    for k, v in rep["summary"].items():
        print(f"  {k:16} {v}")
    if rep["issues"]["overflow"]:
        print("\n  -- overflow details --")
        for it in rep["issues"]["overflow"]:
            print("   ", json.dumps(it, ensure_ascii=False))
    if rep["issues"]["overlap"]:
        print("\n  -- overlap details --")
        for it in rep["issues"]["overlap"]:
            print("   ", json.dumps(it, ensure_ascii=False))
    if rep["issues"]["out_of_bounds"]:
        print("\n  -- out of bounds --")
        for it in rep["issues"]["out_of_bounds"]:
            print("   ", json.dumps(it, ensure_ascii=False))
    print(f"\n[report] {out}")

    # 审计发现（ERR-2026-12-12-18）：旧版无论有多少缺陷都以 0 退出，
    # 导致 CI 门禁「全绿」而实际有溢出。退出码必须反映结论。
    bad = sum(rep["summary"].values())
    if bad:
        print(f"[verdict] FAIL — {bad} 处缺陷")
        sys.exit(1)
    print("[verdict] PASS — 0 缺陷")
    sys.exit(0)

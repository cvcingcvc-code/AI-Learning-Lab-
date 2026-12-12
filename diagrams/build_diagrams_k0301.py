"""K03-01《第一行 Python》知识图解：BMI 决策流程 + Python 类型体系

两张都是概念图（非数据图），用 matplotlib 的矩形/文字直接绘制。
数字与分类阈值来自 experiments/exp-04-python-basics/results/metrics.json
与 WS/T 428-2013，不在本脚本里另造数字。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from lib_theme import (PAPER, INK, INK_SOFT, BLUE, TEAL, TEAL_L, TEAL_XL,
                       GREY, GREY_L, RULE, WARN, WHITE)

OUT = ROOT / "diagrams"
plt.rcParams.update({
    "font.sans-serif": ["Microsoft YaHei", "DejaVu Sans"],
    "axes.unicode_minus": False,
    "figure.facecolor": PAPER, "axes.facecolor": PAPER,
    "savefig.facecolor": PAPER,
    "text.color": INK, "font.size": 11,
})


def box(ax, x, y, w, h, text, fc=WHITE, ec=TEAL, tc=INK, fs=11,
        bold=False, rounded=0.12):
    p = FancyBboxPatch((x, y), w, h,
                       boxstyle=f"round,pad=0.02,rounding_size={rounded}",
                       linewidth=1.6, edgecolor=ec, facecolor=fc, zorder=3)
    ax.add_patch(p)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            color=tc, fontsize=fs, fontweight="bold" if bold else "normal",
            zorder=4, linespacing=1.4)


def arrow(ax, x1, y1, x2, y2, color=GREY, label=None, label_dx=0.0):
    a = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>",
                        mutation_scale=14, linewidth=1.5, color=color, zorder=2)
    ax.add_patch(a)
    if label:
        ax.text((x1 + x2) / 2 + label_dx, (y1 + y2) / 2 + 0.16, label,
                ha="center", va="center", color=INK_SOFT, fontsize=9.5,
                bbox=dict(boxstyle="round,pad=0.15", fc=PAPER, ec="none"), zorder=5)


def save(fig, name):
    fig.savefig(OUT / f"{name}.svg")
    fig.savefig(OUT / f"{name}.png", dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"[ok] {name}")


def fig_bmi_flow():
    """BMI 计算与分类的连续判断流程（对应教材 §5 图）"""
    fig, ax = plt.subplots(figsize=(9.2, 7.2))
    ax.set_xlim(0, 10); ax.set_ylim(0, 10); ax.axis("off")

    ax.text(5, 9.65, "BMI 计算器：从输入到分类",
            ha="center", va="center", color=BLUE, fontsize=17, fontweight="bold")
    ax.text(5, 9.25, "BMI = 体重(kg) ÷ 身高(m)²　｜　阈值来自 WS/T 428-2013",
            ha="center", va="center", color=GREY, fontsize=10.5)

    box(ax, 3.4, 8.1, 3.2, 0.72, "输入：weight, height", fc=TEAL_XL, bold=True, fs=11.5)
    arrow(ax, 5, 8.1, 5, 7.5)
    box(ax, 3.4, 6.8, 3.2, 0.72, "bmi = weight / height²", fc=WHITE, fs=11)
    arrow(ax, 5, 6.8, 5, 6.2)

    # 判断链：每个判断节点右侧是"命中"输出，下方是"未命中"继续
    y_dec = [6.05, 4.85, 3.65]
    conds = ["bmi < 18.5 ?", "bmi < 24.0 ?", "bmi < 28.0 ?"]
    outs = ["体重过低", "体重正常", "超重"]
    out_colors = [TEAL_L, TEAL_L, "#F3E6D6"]
    for i, (y, c, o, oc) in enumerate(zip(y_dec, conds, outs, out_colors)):
        box(ax, 3.5, y, 3.0, 0.66, c, fc=WHITE, ec=BLUE, fs=11.5)
        box(ax, 6.9, y, 2.4, 0.66, o, fc=oc, ec=TEAL, tc=INK, fs=11.5, bold=True)
        arrow(ax, 6.5, y + 0.33, 6.9, y + 0.33, color=TEAL, label="是", label_dx=0.0)
        if i < 2:
            arrow(ax, 5, y, 5, y_dec[i + 1] + 0.66,
                  color=GREY, label="否", label_dx=-0.28)
    # 最后的"否"→ 肥胖
    box(ax, 3.5, 2.45, 3.0, 0.66, "以上都不满足", fc=WHITE, ec=BLUE, fs=11.5)
    arrow(ax, 5, 3.65, 5, 3.11, color=GREY, label="否", label_dx=-0.28)
    box(ax, 6.9, 2.45, 2.4, 0.66, "肥胖", fc="#EADFD6", ec=WARN, fs=11.5, bold=True)
    arrow(ax, 6.5, 2.78, 6.9, 2.78, color=WARN, label="是", label_dx=0.0)

    ax.text(5, 1.45, "边界实测：18.5 → 正常　24.0 → 超重　28.0 → 肥胖",
            ha="center", va="center", color=INK_SOFT, fontsize=10.5,
            bbox=dict(boxstyle="round,pad=0.4", fc=TEAL_XL, ec=RULE))
    ax.text(5, 0.72, "半开区间：判断用 < ，恰好落在阈值上的值归右侧区间",
            ha="center", va="center", color=GREY, fontsize=10)
    save(fig, "fig-k0301-bmi-flow")


def fig_types():
    """Python 四种基础类型的关系，重点表达 bool ⊂ int"""
    fig, ax = plt.subplots(figsize=(9.0, 5.6))
    ax.set_xlim(0, 10); ax.set_ylim(0, 10); ax.axis("off")

    ax.text(5, 9.5, "Python 基础类型体系（本课只认识这四种）",
            ha="center", va="center", color=BLUE, fontsize=16, fontweight="bold")

    # object 顶层
    box(ax, 3.9, 8.0, 2.2, 0.68, "object（万物之基）", fc=INK, ec=INK, tc=WHITE, fs=11.5, bold=True)

    # 数值 / 文本 两个分支
    box(ax, 1.9, 6.4, 2.6, 0.68, "数值类型", fc=TEAL_L, ec=TEAL, fs=12, bold=True)
    box(ax, 5.5, 6.4, 2.6, 0.68, "文本类型", fc="#EADFD6", ec=WARN, fs=12, bold=True)
    arrow(ax, 5, 8.0, 3.2, 7.08, color=GREY)
    arrow(ax, 5, 8.0, 6.8, 7.08, color=GREY)

    # 数值分支：int, float；bool 作为 int 子类嵌在下层
    box(ax, 0.9, 4.7, 1.8, 0.62, "int 整数", fc=WHITE, ec=BLUE, fs=11.5)
    box(ax, 3.0, 4.7, 1.8, 0.62, "float 小数", fc=WHITE, ec=BLUE, fs=11.5)
    arrow(ax, 3.2, 6.4, 1.8, 5.32, color=GREY)
    arrow(ax, 3.2, 6.4, 3.9, 5.32, color=GREY)

    box(ax, 0.9, 3.1, 1.8, 0.62, "bool 布尔", fc=TEAL_XL, ec=TEAL, fs=11.5, bold=True)
    arrow(ax, 1.8, 4.7, 1.8, 3.72, color=TEAL)
    ax.text(2.85, 3.42, "bool 是 int 的子类", color=TEAL, fontsize=10.5,
            ha="left", va="center", fontweight="bold")

    # 文本分支：str
    box(ax, 5.5, 4.7, 2.6, 0.62, "str 字符串（不可变）", fc=WHITE, ec=WARN, fs=11.5)
    arrow(ax, 6.8, 6.4, 6.8, 5.32, color=GREY)

    # 底部事实条
    facts = [
        ("issubclass(bool, int) → True", BLUE),
        ("True + 1 == 2", BLUE),
        ("type(8/5) → float", TEAL),
        ('bool("0") → True（非空即为真）', WARN),
    ]
    for i, (t, c) in enumerate(facts):
        y = 2.3 - i * 0.46
        ax.text(0.8, y, "· " + t, color=c, fontsize=10.5, ha="left", va="center")
    # 来源行与最后一条事实（y=0.92）之间留出足够间距，避免 bbox_inches=tight 下重叠
    ax.text(5, 0.35, "实测来源：experiments/exp-04-python-basics/results/metrics.json",
            ha="center", va="center", color=GREY, fontsize=9.5)
    save(fig, "fig-k0301-types")


def main():
    # 从实验真实结果读取，确认脚本与实验数字未脱节
    m = json.load(open(ROOT / "experiments/exp-04-python-basics/results/metrics.json",
                       encoding="utf-8"))
    assert m["status"] == "VERIFIED", "EXP-04 未验证，禁止生成图解"
    cats = [r["category"] for r in m["bmi_results"]]
    assert cats == ["体重过低", "体重正常", "超重", "肥胖"], "BMI 分类与图解不一致"
    fig_bmi_flow()
    fig_types()


if __name__ == "__main__":
    main()

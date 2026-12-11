"""
知识图解生成器 —— 统一视觉风格
浅色米白背景 / 深灰深蓝正文 / 低饱和蓝绿强调
输出 SVG（矢量，可无损放大）与 PNG（便于嵌入 PPT）
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager

HERE = Path(__file__).resolve().parent
OUT = HERE
OUT.mkdir(exist_ok=True)

# ---------------------------- 统一视觉风格 ----------------------------
PAPER = "#FAF8F5"      # 米白背景
INK = "#2B2B33"        # 深灰正文
BLUE = "#1F3A5F"       # 深蓝标题
TEAL = "#4A8B87"       # 低饱和蓝绿强调
TEAL_L = "#D7E6E3"     # 淡蓝绿填充
GREY = "#8A8A94"
GREY_L = "#EDEBE7"

# 找可用的中文字体
_candidates = ["Microsoft YaHei", "SimHei", "SimSun", "Source Han Sans CN"]
_available = {f.name for f in font_manager.fontManager.ttflist}
CN = next((c for c in _candidates if c in _available), None)
print(f"[font] Chinese font resolved to: {CN}")
print(f"[font] candidates available: {[c for c in _candidates if c in _available]}")

plt.rcParams.update({
    "font.sans-serif": [CN, "DejaVu Sans"] if CN else ["DejaVu Sans"],
    "axes.unicode_minus": False,
    "figure.facecolor": PAPER,
    "axes.facecolor": PAPER,
    "savefig.facecolor": PAPER,
    "text.color": INK,
    "axes.labelcolor": INK,
    "xtick.color": GREY,
    "ytick.color": GREY,
    "axes.edgecolor": "#D8D5D0",
    "axes.linewidth": 0.8,
    "font.size": 11,
})


def _clean(ax, grid_axis="y"):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(True, axis=grid_axis, color=GREY_L, linewidth=1.0, zorder=0)
    ax.set_axisbelow(True)


def fig_landscape():
    """图 1：下山类比 —— 一维损失曲线与步进"""
    fig, ax = plt.subplots(figsize=(8.4, 4.2))
    w = np.linspace(-1.2, 3.2, 400)
    loss = (w - 0.85) ** 2 + 1.2
    ax.plot(w, loss, color=BLUE, linewidth=2.4, zorder=3)

    # 梯度下降轨迹（真实复算）
    lr, cur = 0.35, -0.9
    pts = [(cur, (cur - 0.85) ** 2 + 1.2)]
    for _ in range(9):
        g = 2 * (cur - 0.85)
        cur = cur - lr * g
        pts.append((cur, (cur - 0.85) ** 2 + 1.2))
    px, py = zip(*pts)
    ax.plot(px, py, "o-", color=TEAL, markersize=5.5, linewidth=1.4, zorder=4)
    ax.axvline(0.85, color=GREY, linestyle="--", linewidth=1.1, zorder=2)
    ax.annotate("最低点\n真正的答案", xy=(0.85, 1.2), xytext=(1.55, 3.4),
                color=TEAL, fontsize=10,
                arrowprops=dict(arrowstyle="->", color=TEAL, lw=1.2))
    ax.annotate("从随机猜测出发", xy=(-0.9, 4.4), xytext=(-1.15, 6.2),
                color=BLUE, fontsize=10,
                arrowprops=dict(arrowstyle="->", color=BLUE, lw=1.2))
    ax.set_xlabel("参数 w 的取值（模型的「猜测」）")
    ax.set_ylabel("损失 loss（猜错的程度）")
    ax.set_title("图1  梯度下降就是在雾中下山：每步朝最陡的下坡走一点",
                 color=BLUE, fontsize=13, pad=14, loc="left")
    _clean(ax)
    fig.tight_layout()
    fig.savefig(OUT / "fig1-landscape.svg")
    fig.savefig(OUT / "fig1-landscape.png", dpi=200)
    plt.close(fig)
    print("[ok] fig1-landscape")


def fig_learning_rate():
    """图 2：学习率三种命运 —— 真实轨迹"""
    fig, axes = plt.subplots(1, 3, figsize=(12.6, 4.0))
    configs = [
        (0.008, "太小：走得太慢", "爬了 80 步还在半山腰"),
        (0.35, "合适：稳步收敛", "约 20 步就接近谷底"),
        (1.6, "太大：越走越飞", "第 3 步就冲出画面"),
    ]
    w_true = 0.85
    for ax, (lr, title, sub) in zip(axes, configs):
        w = np.linspace(-0.5, 2.8, 300)
        ax.plot(w, (w - w_true) ** 2 + 1.2, color="#C9C6C0", linewidth=1.8, zorder=2)
        cur, xs, ys, blown = -0.35, [], [], False
        for _ in range(80):
            xs.append(cur); ys.append((cur - w_true) ** 2 + 1.2)
            cur = cur - lr * 2 * (cur - w_true)
            if abs(cur) > 40:
                blown = True
                break
        ax.plot(xs, ys, "o-", color=TEAL if not blown else "#C0563F",
                markersize=3.6, linewidth=1.3, zorder=4, alpha=0.9)
        ax.set_ylim(0, 8); ax.set_xlim(-0.6, 2.9)
        ax.set_title(title, color=BLUE, fontsize=12, loc="left", pad=8)
        ax.text(0.03, 0.93, sub, transform=ax.transAxes, fontsize=9,
                color=GREY, va="top")
        ax.text(0.03, 0.84, f"lr = {lr}", transform=ax.transAxes, fontsize=9,
                color=TEAL, va="top", family="monospace")
        ax.set_xlabel("w"); _clean(ax)
    fig.suptitle("图2  同一个山坡，学习率决定「慢死」「刚好」还是「摔死」",
                 color=BLUE, fontsize=13, x=0.012, ha="left", y=1.02)
    fig.tight_layout()
    fig.savefig(OUT / "fig2-learning-rate.svg")
    fig.savefig(OUT / "fig2-learning-rate.png", dpi=200)
    plt.close(fig)
    print("[ok] fig2-learning-rate")


def fig_standardization():
    """图 3：标准化前后损失地形对比（真实条件数）"""
    fig, axes = plt.subplots(1, 2, figsize=(11.4, 4.6))

    # 左：未标准化，x∈[30,120] → 病态椭圆
    a_hi, a_lo = 66698.4, 1.0
    t = np.linspace(0, 2 * np.pi, 300)
    for ax, (hi, lo, title, note) in zip(
        axes,
        [(a_hi, 2.0, "未标准化：又细又长的峡谷", "条件数 ≈ 66,698"),
         (a_lo, 2.0, "标准化后：接近正圆的碗", "条件数 ≈ 1.0000")],
    ):
        sx, sy = np.sqrt(hi / max(hi, lo)), np.sqrt(lo / max(hi, lo))
        for r in (0.25, 0.55, 0.95, 1.5):
            ax.plot(r * sx * np.cos(t), r * sy * np.sin(t),
                    color="#CFD8D6", linewidth=1.2)
        ax.plot(0, 0, "o", color=TEAL, markersize=8)
        ax.annotate("最低点", xy=(0, 0), xytext=(0.12, 0.16), color=TEAL, fontsize=9)
        ax.set_title(title, color=BLUE, fontsize=11.5, loc="left", pad=8)
        ax.text(0.02, 0.96, note, transform=ax.transAxes, fontsize=9.5,
                color=TEAL, va="top")
        ax.set_xlabel("参数方向 1"); ax.set_ylabel("参数方向 2")
        ax.set_xlim(-1.8, 1.8); ax.set_ylim(-1.8, 1.8)
        _clean(ax, "both")
    fig.suptitle("图3  为什么训练前必须标准化：损失地形的「形状」决定收敛快慢",
                 color=BLUE, fontsize=13, x=0.012, ha="left", y=1.01)
    fig.tight_layout()
    fig.savefig(OUT / "fig3-standardization.svg")
    fig.savefig(OUT / "fig3-standardization.png", dpi=200)
    plt.close(fig)
    print("[ok] fig3-standardization")


def fig_pipeline():
    """图 4：训练流程图（纯绘图，无外部依赖）"""
    fig, ax = plt.subplots(figsize=(12.4, 3.5))
    ax.set_xlim(0, 12.4); ax.set_ylim(0, 3.5); ax.axis("off")
    steps = [
        ("① 猜一个公式", "y = w·x + b\nw、b 是随机猜的"),
        ("② 算猜错多少", "损失 loss\n一个数字"),
        ("③ 求坡度", "梯度 dL/dw, dL/db\n哪边下坡最陡"),
        ("④ 往下走一步", "w ← w − lr·dL/dw\n学习率 lr 控制步长"),
        ("⑤ 重复几千次", "损失不断下降\n直到收敛"),
    ]
    bw, gap, y0, bh = 2.05, 0.44, 1.25, 1.15
    for i, (head, body) in enumerate(steps):
        x = 0.15 + i * (bw + gap)
        fill = TEAL_L if i in (1, 3) else "#F2F0EC"
        ax.add_patch(plt.Rectangle((x, y0), bw, bh, facecolor=fill,
                                   edgecolor=TEAL if i in (1, 3) else "#D8D5D0",
                                   linewidth=1.3, zorder=2))
        ax.text(x + bw / 2, y0 + bh - 0.26, head, ha="center", va="center",
                fontsize=10.5, color=BLUE, weight="bold", zorder=3)
        ax.text(x + bw / 2, y0 + 0.36, body, ha="center", va="center",
                fontsize=8.6, color=INK, zorder=3, linespacing=1.5)
        if i < len(steps) - 1:
            ax.annotate("", xy=(x + bw + gap - 0.06, y0 + bh / 2),
                        xytext=(x + bw + 0.02, y0 + bh / 2),
                        arrowprops=dict(arrowstyle="->", color=GREY, lw=1.4))
    # 回到起点的循环箭头
    ax.annotate("", xy=(0.15 + bw / 2, y0 - 0.05), xytext=(0.15 + 4 * (bw + gap) + bw / 2, y0 - 0.05),
                arrowprops=dict(arrowstyle="->", color=TEAL, lw=1.6,
                                connectionstyle="arc3,rad=0.18", linestyle="dashed"))
    ax.text(6.2, 0.22, "循环：用新的 w、b 回到第 ① 步", ha="center",
            fontsize=9, color=TEAL)
    ax.text(0.15, 3.15, "图4  一次「学习」的完整循环", color=BLUE, fontsize=13)
    fig.tight_layout()
    fig.savefig(OUT / "fig4-training-loop.svg")
    fig.savefig(OUT / "fig4-training-loop.png", dpi=200)
    plt.close(fig)
    print("[ok] fig4-training-loop")


if __name__ == "__main__":
    fig_landscape()
    fig_learning_rate()
    fig_standardization()
    fig_pipeline()
    print("\nAll diagrams written to", OUT)

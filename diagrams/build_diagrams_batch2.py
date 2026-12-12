"""K01-02 与 K01-04 的知识图解"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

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
    "text.color": INK, "axes.labelcolor": INK,
    "xtick.color": GREY, "ytick.color": GREY,
    "axes.edgecolor": RULE, "axes.linewidth": 0.8, "font.size": 11,
})


def clean(ax, grid="y"):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(True, axis=grid, color=GREY_L, linewidth=1.0, zorder=0)
    ax.set_axisbelow(True)


def save(fig, name):
    fig.savefig(OUT / f"{name}.svg")
    fig.savefig(OUT / f"{name}.png", dpi=200)
    plt.close(fig)
    print(f"[ok] {name}")


# ---------------------------------------------------------------- K01-02 图 1
def fig_loss_shapes():
    """三种损失函数对单个误差的惩罚曲线"""
    fig, ax = plt.subplots(figsize=(8.6, 4.4))
    e = np.linspace(-10, 10, 500)
    delta = 3.0
    mse = e ** 2
    mae = np.abs(e)
    hub = np.where(np.abs(e) <= delta, 0.5 * e ** 2, delta * (np.abs(e) - 0.5 * delta))

    ax.plot(e, mse, color=BLUE, lw=2.4, label="MSE = e²（平方误差）", zorder=4)
    ax.plot(e, mae, color=TEAL, lw=2.4, label="MAE = |e|（绝对误差）", zorder=4)
    ax.plot(e, hub, color="#B08A5A", lw=2.0, ls="--",
            label=f"Huber（δ={delta:g}）", zorder=4)
    ax.axvline(0, color=GREY, lw=1.0, ls=":")
    ax.set_ylim(0, 40)
    ax.set_xlabel("单个样本的误差 e = 预测值 − 真实值")
    ax.set_ylabel("这个错被罚了多少")
    ax.set_title("图1  三种损失函数：差别在「大错罚多重」",
                 color=BLUE, fontsize=13, loc="left", pad=14)
    ax.annotate("同样错 8 万：\nMSE 罚 64\nMAE 只罚 8", xy=(8, 64), xytext=(2.2, 46),
                color=BLUE, fontsize=9.5,
                arrowprops=dict(arrowstyle="->", color=BLUE, lw=1.1))
    ax.legend(frameon=False, loc="upper center", fontsize=10, ncol=3,
              bbox_to_anchor=(0.5, -0.16))
    clean(ax, "both")
    save(fig, "fig-k0102-loss-shapes")


# ---------------------------------------------------------------- K01-02 图 2
def fig_robust_fit():
    """真实数据：三条拟合线 + 一个离群点"""
    p = ROOT / "experiments/exp-02-loss-functions/results/fits.json"
    if not p.exists():
        print("[skip] fig-robust-fit: fits.json 不存在")
        return
    d = json.loads(p.read_text(encoding="utf-8"))
    x = np.array(d["x"]); y = np.array(d["y"])

    fig, ax = plt.subplots(figsize=(8.8, 4.8))
    ax.scatter(x, y, s=26, color=GREY, alpha=0.75, zorder=3,
               label="真实成交记录")
    ox, oy = d["outlier"]
    ax.scatter([ox], [oy], s=110, color=WARN, marker="X", zorder=6,
               label="录入错误的一套（100㎡ 记成 15 万）")

    styles = {"mse": (BLUE, "-", "MSE / OLS 拟合"),
              "huber": ("#B08A5A", "--", "Huber 拟合"),
              "mae": (TEAL, "-", "MAE 拟合")}
    for k, (c, ls, lab) in styles.items():
        w = d["lines"][k]["w"]; b = d["lines"][k]["b"]
        xs = np.array([x.min(), x.max()])
        ax.plot(xs, w * xs + b, color=c, ls=ls, lw=2.2, zorder=5,
                label=f"{lab}（w={w:.2f}）")

    ax.set_xlabel("面积（㎡）")
    ax.set_ylabel("成交价（万元）")
    ax.set_title("图2  一个错误数据点，三条线的反应完全不同",
                 color=BLUE, fontsize=13, loc="left", pad=14)
    ax.annotate("真实规律 w≈0.9", xy=(70, 0.9 * 70 + 8), xytext=(20, 95),
                color=TEAL, fontsize=9.5,
                arrowprops=dict(arrowstyle="->", color=TEAL, lw=1.1))
    ax.legend(frameon=False, fontsize=9.5, loc="upper left")
    clean(ax, "both")
    save(fig, "fig-k0102-robust-fit")


# ---------------------------------------------------------------- K01-02 图 3
def fig_model_loop():
    """模型-参数-损失 的关系图"""
    fig, ax = plt.subplots(figsize=(11.6, 3.4))
    ax.set_xlim(0, 11.6); ax.set_ylim(0, 3.4); ax.axis("off")

    boxes = [
        (0.15, "① 模型\nModel", "假设一种关系\ny = w·x + b", TEAL_XL),
        (2.55, "② 参数\nParameter", "w、b 这些\n可调的数字", TEAL_L),
        (4.95, "③ 预测\nPrediction", "拿参数算一遍\n得到 ŷ", TEAL_XL),
        (7.35, "④ 损失\nLoss", "ŷ 和真实 y\n差多少，一个数", TEAL_L),
        (9.75, "⑤ 调整\nUpdate", "改参数\n让损失变小", WHITE),
    ]
    bw, bh, y0 = 1.62, 1.30, 1.15
    for x, head, body, fill in boxes:
        ax.add_patch(plt.Rectangle((x, y0), bw, bh, facecolor=fill,
                                   edgecolor=TEAL if fill != WHITE else RULE,
                                   linewidth=1.3, zorder=2))
        ax.text(x + bw / 2, y0 + bh - 0.30, head, ha="center", va="center",
                fontsize=10.5, color=BLUE, weight="bold", zorder=3)
        ax.text(x + bw / 2, y0 + 0.42, body, ha="center", va="center",
                fontsize=8.8, color=INK, zorder=3, linespacing=1.5)
        if x < 9.0:
            ax.annotate("", xy=(x + bw + 0.72, y0 + bh / 2),
                        xytext=(x + bw + 0.06, y0 + bh / 2),
                        arrowprops=dict(arrowstyle="->", color=GREY, lw=1.4))

    ax.annotate("", xy=(0.96, y0 - 0.10), xytext=(10.56, y0 - 0.10),
                arrowprops=dict(arrowstyle="->", color=TEAL, lw=1.6,
                                linestyle="dashed",
                                connectionstyle="arc3,rad=0.14"))
    ax.text(5.7, 0.16, "循环：参数变了，预测就变了，损失也变了",
            ha="center", fontsize=9, color=TEAL)
    ax.text(0.15, 3.02, "图3  机器「学习」的全过程就是这五个概念的循环",
            color=BLUE, fontsize=13)
    save(fig, "fig-k0102-model-loop")


# ---------------------------------------------------------------- K01-04 图 1
def fig_overfit():
    """过拟合：训练损失 vs 验证损失"""
    p = ROOT / "experiments/exp-03-overfitting/results/curves.json"
    if not p.exists():
        print("[skip] fig-overfit: curves.json 不存在")
        return
    d = json.loads(p.read_text(encoding="utf-8"))
    ep = d["epochs"]; tr = d["train"]; va = d["val"]

    fig, ax = plt.subplots(figsize=(8.8, 4.6))
    ax.plot(ep, tr, color=BLUE, lw=2.2, label="训练损失（背题成绩）")
    ax.plot(ep, va, color=WARN, lw=2.2, label="验证损失（真实水平）")
    best = d["best_epoch"]
    ax.axvline(best, color=TEAL, ls="--", lw=1.4)
    ax.annotate(f"从第 {best} 轮开始\n验证损失回升",
                xy=(best, d["val"][min(best - 1, len(va) - 1)]),
                xytext=(best + 3, max(va) * 0.55),
                color=TEAL, fontsize=10,
                arrowprops=dict(arrowstyle="->", color=TEAL, lw=1.2))
    ax.fill_between(ep, tr, va, where=(np.array(va) > np.array(tr)),
                    color="#F3E4DE", alpha=0.55, zorder=1)
    ax.text(ep[len(ep) // 6], max(va) * 0.28, "这段是「过度自信」区间",
            color=WARN, fontsize=9.5)
    ax.set_xlabel("训练轮数 epoch")
    ax.set_ylabel("损失")
    ax.set_title("图4  过拟合长什么样：训练越来越好，真实水平反而变差",
                 color=BLUE, fontsize=13, loc="left", pad=14)
    ax.legend(frameon=False, fontsize=10, loc="upper right")
    clean(ax, "both")
    save(fig, "fig-k0104-overfit")


# ---------------------------------------------------------------- K01-04 图 2
def fig_split():
    """数据集划分示意"""
    fig, ax = plt.subplots(figsize=(11.2, 2.5))
    ax.set_xlim(0, 11.2); ax.set_ylim(0, 2.5); ax.axis("off")
    total, y0, h = 10.4, 1.0, 0.72
    parts = [(0.60, "训练集 Training", "用来调参数，模型「看得到」", TEAL),
             (0.20, "验证集 Validation", "用来选超参数，模型「看不到」", "#7FA8A4"),
             (0.20, "测试集 Test", "只在最后用一次", BLUE)]
    x = 0.4
    for frac, name, desc, col in parts:
        w = total * frac
        ax.add_patch(plt.Rectangle((x, y0), w, h, facecolor=col,
                                   edgecolor="none", alpha=0.88))
        ax.text(x + w / 2, y0 + h / 2, name, ha="center", va="center",
                fontsize=11, color=WHITE, weight="bold")
        ax.text(x + w / 2, y0 - 0.30, desc, ha="center", va="center",
                fontsize=8.8, color=GREY)
        ax.text(x + w / 2, y0 + h + 0.22, f"{int(frac*100)}%",
                ha="center", fontsize=12, color=col, weight="bold")
        x += w + 0.06

    ax.text(0.4, 2.14, "图5  为什么要分三份数据", color=BLUE, fontsize=13)
    ax.text(0.4, 0.34, "只分两份的问题：你会不知不觉用测试集调参，"
                       "最后这个分数就不再可信。",
            fontsize=9.2, color=WARN)
    save(fig, "fig-k0104-split")


if __name__ == "__main__":
    fig_loss_shapes()
    fig_robust_fit()
    fig_model_loop()
    fig_overfit()
    fig_split()
    print("\nall diagrams ->", OUT)

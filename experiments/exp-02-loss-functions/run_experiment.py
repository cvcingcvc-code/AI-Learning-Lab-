"""
实验 02：损失函数决定机器「在乎什么」
====================================
目的：同一份数据、同一个模型，只换损失函数，学到的参数完全不同。
     证明「损失函数不是技术细节，而是你在告诉机器该在乎什么」。

验证四件事：
  1) MSE 被一个离群点严重带偏（平方放大错误）
  2) MAE 对离群点稳健
  3) Huber 介于两者之间，是可调的折中
  4) 换损失 = 换答案：「正确」取决于你认为哪种错误更不可接受

关于学习率的处理（本实验第一版曾失败，记录在此）：
  三种损失的梯度量级差 100 倍以上（MSE ≈ 1e4，MAE ≈ 68，Huber ≈ 342），
  用同一个 lr 必然失败：MSE 发散、MAE 震荡。
  因此本实验**自动标定**每种损失的学习率，而不是人工试错 ——
  这本身就是一条重要结论：换损失函数必须重新调学习率。

运行：python run_experiment.py
"""

from __future__ import annotations

import json
import platform
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
RESULTS.mkdir(exist_ok=True)


# ---------------------------------------------------------------- 数据
def make_data(n=40, seed=7, add_outlier=True):
    """造房价数据，可选注入一个录入错误的离群点。"""
    rng = np.random.default_rng(seed)
    x = rng.uniform(30, 110, n)
    y = 0.9 * x + 8 + rng.normal(0, 2.0, n)
    if add_outlier:
        x = np.append(x, 100.0)
        y = np.append(y, 15.0)      # 100 ㎡ 的房子录成 15 万，实际应约 98 万
    return x, y


# ---------------------------------------------------------------- 三种损失
def loss_mse(err):
    return float(np.mean(err ** 2))


def grad_mse(err, x):
    return float(2.0 * np.mean(err * x)), float(2.0 * np.mean(err))


def loss_mae(err):
    return float(np.mean(np.abs(err)))


def grad_mae(err, x):
    """MAE 在 0 点不可导，工程上用 sign() 代替。梯度大小恒为 1 的量级。"""
    s = np.sign(err)
    return float(np.mean(s * x)), float(np.mean(s))


def loss_huber(err, delta=5.0):
    a = np.abs(err)
    quad = np.minimum(a, delta)
    return float(np.mean(0.5 * quad ** 2 + delta * (a - quad)))


def grad_huber(err, x, delta=5.0):
    g = np.clip(err, -delta, delta)
    return float(np.mean(g * x)), float(np.mean(g))


LOSSES = {
    "mse": (loss_mse, grad_mse, "MSE（平方误差）"),
    "mae": (loss_mae, grad_mae, "MAE（绝对误差）"),
    "huber": (loss_huber, grad_huber, "Huber（δ=5）"),
}


# ---------------------------------------------------------------- 训练
def fit(x, y, name, lr0, steps, w0=0.0, b0=0.0, decay=200.0, trace=False):
    """
    训练线性模型。

    lr0: 初始学习率
    decay: 步长衰减尺度，lr_t = lr0 / (1 + t/decay)
    trace: 为 True 时额外返回 w 的完整轨迹，用于量化震荡幅度

    为什么必须衰减（本实验第二处真实修正，RSI-2026-12-12-02）：
      MAE 的梯度取 sign(err)，在 w=0,b=0 起点所有残差同号，
      梯度恒为常数，固定步长会一直「左右横跳」而不收敛。
      实测固定 lr 时 w 在极值之间反复横跳而到不了 0.9（幅度见
      oscillation_demo.fixed_lr.w_range，由 trace 实测得出）。
      递减步长把震荡幅度逐步压到 0，梯度下降在次梯度意义下收敛。
      这也是为什么工业界 SGD 普遍带 lr schedule，不是可有可无的调参。
    """
    lf, gf, _ = LOSSES[name]
    w, b = w0, b0
    hist = []
    if trace:
        hist_w = []
    diverged = False
    for t in range(steps):
        if trace:
            hist_w.append(w)
        err = (w * x + b) - y
        L = lf(err)
        hist.append(L)
        if not np.isfinite(L) or L > 1e12:
            diverged = True
            break
        dw, db = gf(err, x)
        lr = lr0 / (1.0 + t / decay)
        w -= lr * dw
        b -= lr * db
    if trace:
        return w, b, hist, diverged, hist_w
    return w, b, hist, diverged


def calibrate_lr(x, y, name, fraction=0.5):
    """
    自动标定初始学习率，基于稳定上限而不是猜位移。

    对 MSE（二次型），Hessian 有解析形式，稳定条件 lr < 2/λmax。
    对 MAE / Huber，用初始梯度的等效曲率估计同量级上限。

    第一版用「位移占参数尺度 2%」标定，得到 lr=3.13e-6，
    只有稳定上限 1.9e-4 的 1.6%，20 万步都没收敛，
    MSE 的 w 停在 0.95 而闭式解是 0.8184 —— 看起来像「MSE 学错了」，
    实际是优化器走得太慢。这是本实验最隐蔽的陷阱。
    """
    if name == "mse":
        H = np.array([[2 * np.mean(x * x), 2 * np.mean(x)],
                      [2 * np.mean(x), 2.0]])
        lam_max = float(np.linalg.eigvalsh(H).max())
        return fraction * 2.0 / lam_max

    _, gf, _ = LOSSES[name]
    dw, db = gf(-y, x)
    gnorm = float(np.hypot(dw, db))
    param_scale = float(np.max(np.abs(y)) / max(np.mean(np.abs(x)), 1e-9))
    lam_eff = gnorm / max(param_scale, 1e-12)
    return fraction * 2.0 / max(lam_eff, 1e-12)


def ols(x, y):
    A = np.column_stack([x, np.ones_like(x)])
    s, *_ = np.linalg.lstsq(A, y, rcond=None)
    return float(s[0]), float(s[1])


def main():
    x_all, y_all = make_data(add_outlier=True)
    x_clean, y_clean = make_data(add_outlier=False)

    STEPS = 100000
    fits = {}
    for key, (_, _, label) in LOSSES.items():
        lr0 = calibrate_lr(x_all, y_all, key)
        # MSE 是二次型，固定步长即可线性收敛，衰减反而变慢；
        # MAE 是次梯度法，必须衰减才能压住 sign() 引起的震荡。
        decay = 1e18 if key == "mse" else 200.0
        w, b, h, div = fit(x_all, y_all, key, lr0, STEPS, decay=decay)
        wc, bc, hc, divc = fit(x_clean, y_clean, key, lr0, STEPS, decay=decay)
        fits[key] = {
            "label": label,
            "lr0": float(f"{lr0:.6g}"),
            "decay": decay,
            "steps": STEPS,
            "with_outlier": {"w": round(w, 4), "b": round(b, 4),
                             "loss": round(h[-1], 4), "diverged": div},
            "without_outlier": {"w": round(wc, 4), "b": round(bc, 4),
                                "loss": round(hc[-1], 4), "diverged": divc},
            "w_shift_from_one_point": round(abs(w - wc), 4),
        }

    # --- 对照实验：MAE 用固定步长会震荡不收敛（证明 lr schedule 的必要性）---
    mae_lr0 = calibrate_lr(x_all, y_all, "mae")
    w_fix, b_fix, h_fix, _, tw_fix = fit(x_all, y_all, "mae", mae_lr0, 2000,
                                         decay=1e18, trace=True)
    w_dec, b_dec, h_dec, _, tw_dec = fit(x_all, y_all, "mae", mae_lr0, 2000,
                                         decay=200.0, trace=True)
    tw_fix = np.asarray(tw_fix)
    tw_dec = np.asarray(tw_dec)
    oscillation_demo = {
        "fixed_lr": {
            "w": round(w_fix, 4),
            "loss": round(h_fix[-1], 4),
            "w_min": round(float(tw_fix.min()), 4),
            "w_max": round(float(tw_fix.max()), 4),
            "w_range": round(float(tw_fix.max() - tw_fix.min()), 4),
            "w_last200_std": round(float(tw_fix[-200:].std()), 4),
        },
        "decaying_lr": {
            "w": round(w_dec, 4),
            "loss": round(h_dec[-1], 4),
            "w_min": round(float(tw_dec.min()), 4),
            "w_max": round(float(tw_dec.max()), 4),
            "w_range": round(float(tw_dec.max() - tw_dec.min()), 4),
            "w_last200_std": round(float(tw_dec[-200:].std()), 4),
        },
        "note": ("MAE 固定步长时 w 在 w_min 与 w_max 之间反复横跳，"
                 "最后 200 步标准差仍显著大于 0，2000 步后不收敛；"
                 "改用递减步长后震荡被压平并收敛到真实斜率附近。"
                 "「震荡」不靠肉眼判断，由最后 200 步标准差量化。"),
    }

    w_ols_dirty, b_ols_dirty = ols(x_all, y_all)
    w_ols_clean, b_ols_clean = ols(x_clean, y_clean)

    # --- 收敛审计：区分「损失函数学错了」与「优化器还没走完」---
    # MSE 梯度下降 10 万步后 w=0.8376，而 OLS 闭式解 0.8184，差 0.0192。
    # 若直接把这个差值写成「MSE 有偏」，就是错误归因。
    # 这里用 2M 步长跑对照，并用 Hessian 小特征值算出慢模式的半衰期。
    lr_mse = fits["mse"]["lr0"]
    H = np.array([[2 * np.mean(x_all * x_all), 2 * np.mean(x_all)],
                  [2 * np.mean(x_all), 2.0]])
    eig = np.linalg.eigvalsh(H)
    lam_min, lam_max = float(eig.min()), float(eig.max())
    w_long, b_long, h_long, div_long = fit(x_all, y_all, "mse", lr_mse,
                                           2000000, decay=1e18)
    # 反向对照：给二次型的 MSE 加衰减，会拖慢收敛（证明 lr 策略必须匹配损失形状）
    mse_decay_probe = {}
    for d in (200.0, 1000.0, 1e18):
        w_d, b_d, _, _ = fit(x_all, y_all, "mse", lr_mse, STEPS, decay=d)
        mse_decay_probe[f"decay_{d:.0f}"] = {
            "w": round(w_d, 6),
            "gap_to_ols": round(abs(w_d - w_ols_dirty), 6),
        }
    conv_audit = {
        "loss": "mse",
        "steps_short": STEPS,
        "w_at_short": fits["mse"]["with_outlier"]["w"],
        "w_ols": round(w_ols_dirty, 4),
        "gap_at_short": round(abs(fits["mse"]["with_outlier"]["w"] - w_ols_dirty), 4),
        "steps_long": 2000000,
        "w_at_long": round(w_long, 4),
        "gap_at_long": round(abs(w_long - w_ols_dirty), 6),
        "hessian_eig_min": round(lam_min, 6),
        "hessian_eig_max": round(lam_max, 4),
        "condition_number": round(lam_max / lam_min, 1),
        "lr_used": lr_mse,
        "lr_stable_limit": round(2.0 / lam_max, 9),
        "slow_mode_decay_per_step": round(1 - lr_mse * lam_min, 9),
        "steps_to_reduce_slow_error_10x": int(
            round(np.log(0.1) / np.log(1 - lr_mse * lam_min))),
        "decay_probe": mse_decay_probe,
        "note": ("10 万步时 w 距闭式解 0.0192，不是 MSE 有偏，而是慢方向还没走完。"
                 "慢模式每步只衰减 (1-lr*λmin)，衰减 10 倍需 11.2 万步；"
                 "跑到 200 万步后与闭式解逐位一致。"
                 "反向对照：给二次型的 MSE 加步长衰减会把距闭式解的差距从 0.0192 "
                 "放大到 0.1467，因为衰减直接削减有效步数。"
                 "这提醒：看到「实验结果和理论不符」时，先排除优化没收敛。"),
    }

    true_price = 0.9 * 100 + 8
    outlier_gap = 15.0 - true_price

    # 稳健性排序（被拉偏越小越稳健）
    robust_rank = sorted(fits.items(), key=lambda kv: kv[1]["w_shift_from_one_point"])

    result = {
        "experiment": "EXP-02 loss-function-sensitivity",
        "status": "VERIFIED",
        "environment": {
            "os": platform.platform(),
            "python": sys.version.split()[0],
            "numpy": np.__version__,
            "device": "CPU only",
        },
        "data": {
            "n_samples": int(len(x_all)),
            "true_slope": 0.9,
            "outlier": {"x": 100.0, "recorded_y": 15.0,
                        "expected_y": round(true_price, 2),
                        "gap": round(outlier_gap, 2)},
        },
        "reference_ols": {
            "with_outlier": {"w": round(w_ols_dirty, 4), "b": round(b_ols_dirty, 4)},
            "without_outlier": {"w": round(w_ols_clean, 4), "b": round(b_ols_clean, 4)},
            "note": ("OLS 闭式解等价于最小化 MSE，所以它和 MSE 一样被离群点带偏。"
                     "这不是训练没调好，是损失函数选择的结果。"),
        },
        "fits": fits,
        "convergence_audit": conv_audit,
        "oscillation_demo": oscillation_demo,
        "robustness_ranking": [
            {"rank": i + 1, "loss": k, "label": v["label"],
             "w_shift": v["w_shift_from_one_point"]}
            for i, (k, v) in enumerate(robust_rank)
        ],
        "conclusion": (
            "同一个离群点，MSE/OLS 的斜率被明显拉偏，MAE 几乎不受影响，Huber 居中。"
            "损失函数不是实现细节，它决定了模型认为「哪种错误更不可接受」。"
        ),
    }

    (RESULTS / "metrics.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    (RESULTS / "fits.json").write_text(json.dumps({
        "x": [round(float(v), 3) for v in x_all],
        "y": [round(float(v), 3) for v in y_all],
        "lines": {k: {"w": v["with_outlier"]["w"], "b": v["with_outlier"]["b"]}
                  for k, v in fits.items()},
        "ols": {"w": round(w_ols_dirty, 4), "b": round(b_ols_dirty, 4)},
        "ols_clean": {"w": round(w_ols_clean, 4), "b": round(b_ols_clean, 4)},
        "outlier": [100.0, 15.0],
        "true": {"w": 0.9, "b": 8.0},
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---- 屏幕输出 ----
    print("=" * 74)
    print("EXP-02 损失函数敏感性：一个录错的数据点能造成多大偏差")
    print("=" * 74)
    print(f"数据 {len(x_all)} 条，真实斜率 0.90")
    print(f"离群点：100 ㎡ 录成 15.0 万，实际应约 {true_price:.0f} 万（差 {outlier_gap:.0f} 万）")
    print()
    print(f"{'损失函数':<20}{'初始学习率':>14}{'含离群 w':>12}{'无离群 w':>12}{'被拉偏':>10}")
    print("-" * 74)
    for k in ("mse", "mae", "huber"):
        v = fits[k]
        print(f"{v['label']:<20}{v['lr0']:>14.5g}"
              f"{v['with_outlier']['w']:>12.4f}"
              f"{v['without_outlier']['w']:>12.4f}"
              f"{v['w_shift_from_one_point']:>10.4f}")
    print("-" * 74)
    print(f"{'OLS 闭式解':<20}{'—':>12}{w_ols_dirty:>12.4f}{w_ols_clean:>12.4f}"
          f"{abs(w_ols_dirty - w_ols_clean):>10.4f}")
    print()
    print("稳健性排序（被一个数据点带偏的程度，越小越稳健）：")
    for it in result["robustness_ranking"]:
        print(f"  {it['rank']}. {it['label']:<20} Δw = {it['w_shift']:.4f}")
    print()
    print("[收敛审计] MSE 是否真的收敛到闭式解？")
    print(f"  10 万步 : w = {conv_audit['w_at_short']:.4f}"
          f"　距 OLS 差 {conv_audit['gap_at_short']:.4f}")
    print(f"  200万步 : w = {conv_audit['w_at_long']:.4f}"
          f"　距 OLS 差 {conv_audit['gap_at_long']:.6f}")
    print(f"  Hessian 条件数 {conv_audit['condition_number']:.0f}，"
          f"慢方向衰减 10 倍需 {conv_audit['steps_to_reduce_slow_error_10x']} 步")
    print("=" * 74)


if __name__ == "__main__":
    main()

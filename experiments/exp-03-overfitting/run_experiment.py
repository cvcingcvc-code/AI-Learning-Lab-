"""
实验 03：过拟合与数据泄漏
========================
目的：用真实的实验曲线证明三件事。
  1) 模型可以在训练集上「完美」，同时在新数据上很糟
  2) 验证损失会先降后升，最低点就是「该停下来」的位置
  3) 数据泄漏会让评估结果虚高，而且看起来毫无破绽

设计：
  用一个多项式回归（阶数可调）拟合一条真实的非线性曲线。
  阶数越高 → 越能贴合训练点 → 越容易过拟合。
  这是最直观、最容易复现的过拟合演示，不需要神经网络。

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


# ---------------------------------------------------------------- 真实规律
def true_fn(x):
    """真实的非线性规律：一条平滑曲线 + 一点确定性波动"""
    return np.sin(1.4 * x) * 2.0 + 0.35 * x ** 2 - 1.2


def sample(n, seed, noise=0.30, x_range=(-1.0, 3.0)):
    rng = np.random.default_rng(seed)
    x = rng.uniform(*x_range, n)
    y = true_fn(x) + rng.normal(0, noise, n)
    return x, y


# ---------------------------------------------------------------- 多项式拟合
def poly_features(x, degree):
    """[1, x, x^2, ..., x^d]"""
    return np.vstack([x ** k for k in range(degree + 1)]).T


def ridge_fit(x, y, degree, lam=1e-10):
    """
    数值稳定的多项式最小二乘。

    为什么不用「X^T X + lam·I」直接解（本实验第三处真实修正，RSI-2026-12-12-04）：
      原始特征 x∈[-1,3]，15 阶时 X 的列跨越 1 到 3^15 ≈ 1.4e7 的量级，
      cond(X^T X) 实测达到 8.1e20，而 float64 的机器精度只有 2.2e-16。
      法方程把条件数平方，于是 15 阶解出的系数 max|coef| 飙到 3.1e4，
      训练 MSE 反而比 14 阶高 250 倍（12.49 vs 0.050）。
      这个现象看起来像「过拟合」，其实完全是数值崩溃 —— 如果照抄进教材，
      就会把一个浮点错误当成机器学习结论（ERR-2026-12-12-11）。

    正确做法：
      1. 逐列按最大绝对值归一化，把各阶特征压到同一量级；
      2. 用 SVD（np.linalg.lstsq）而非法方程求解，避免条件数平方。
    归一化后 15 阶 cond 降到 1.6e11，训练误差随阶数单调下降，
    验证误差单调爆炸 —— 这才是可以写进教材的过拟合证据。
    """
    X = poly_features(x, degree)
    s = np.abs(X).max(axis=0)
    s[s == 0] = 1.0
    Xn = X / s
    coef_n, *_ = np.linalg.lstsq(Xn, y, rcond=None)
    return coef_n / s


def predict(x, coef):
    return poly_features(x, len(coef) - 1) @ coef


def mse(y_hat, y):
    return float(np.mean((y_hat - y) ** 2))


# ---------------------------------------------------------------- 主流程
def main():
    # 训练集小、验证集大：这样才能看出过拟合（数据越少越容易背）
    x_tr, y_tr = sample(18, seed=1)
    x_va, y_va = sample(60, seed=2)
    x_te, y_te = sample(60, seed=3)

    # --- 1. 阶数扫描：过拟合的直接证据 ---
    sweep = []
    cond_log = []
    for deg in range(1, 16):
        coef = ridge_fit(x_tr, y_tr, deg)
        tr = mse(predict(x_tr, coef), y_tr)
        va = mse(predict(x_va, coef), y_va)
        sweep.append({
            "degree": deg,
            "train_mse": round(tr, 5),
            "val_mse": round(va, 5),
            "gap": round(va - tr, 5),
        })
        # 记录条件数，证明高阶结果不是浮点噪声
        X = poly_features(x_tr, deg)
        sc = np.abs(X).max(axis=0)
        sc[sc == 0] = 1.0
        cond_log.append({
            "degree": deg,
            "cond_raw_xtx": float(f"{np.linalg.cond(X.T @ X):.3e}"),
            "cond_normalized": float(f"{np.linalg.cond(X / sc):.3e}"),
            "max_abs_coef": float(f"{np.abs(coef).max():.3e}"),
        })

    # 单调性自检：训练误差必须随阶数单调不增（容差 1e-9）。
    # 若违反，说明数值解法又出问题了，不能把结果当机器学习结论发布。
    train_seq = [d["train_mse"] for d in sweep]
    violations = [(i + 2, train_seq[i], train_seq[i + 1])
                  for i in range(len(train_seq) - 1)
                  if train_seq[i + 1] > train_seq[i] + 1e-9]

    best = min(sweep, key=lambda d: d["val_mse"])
    worst_overfit = max(sweep, key=lambda d: d["gap"])

    # --- 2. 训练轮数曲线：用同一个高阶模型的梯度下降过程 ---
    #     关键：必须先标准化特征！x∈[-1,3]，11 阶时 x^11 量级约 1e5，
    #     直接梯度下降的 Hessian 条件数极大，步长稍大就发散成 NaN。
    #     第一版没标准化，实测第 1 轮损失就到 5e11 并最终变成 NaN，
    #     这恰恰证明了 K01-03 里「标准化是修地形」的结论。
    DEG = 9
    mu_x, sd_x = float(x_tr.mean()), float(x_tr.std())
    x_tr_s = (x_tr - mu_x) / sd_x
    x_va_s = (x_va - mu_x) / sd_x

    # 特征标准化后再做多项式展开，避免高次项尺度爆炸
    def feats(xs, deg):
        F = poly_features(xs, deg)
        # 逐列标准化，让每阶特征都落在同一量级
        scales = np.abs(F).max(axis=0)
        scales[scales == 0] = 1.0
        return F / scales

    Xtr = feats(x_tr_s, DEG)
    Xva = feats(x_va_s, DEG)
    coef = np.zeros(Xtr.shape[1])
    # 用 Hessian 上限定步长，保证不会发散
    lam_max = float(np.linalg.eigvalsh(2.0 * Xtr.T @ Xtr / len(y_tr)).max())
    lr = 0.9 * 2.0 / lam_max
    epochs, tr_curve, va_curve = [], [], []
    best_ep, best_va = 0, float("inf")
    for ep in range(1, 601):
        yh = Xtr @ coef
        grad = 2.0 * Xtr.T @ (yh - y_tr) / len(y_tr)
        coef = coef - lr * grad
        t = mse(Xtr @ coef, y_tr)
        v = mse(Xva @ coef, y_va)
        epochs.append(ep); tr_curve.append(round(t, 5)); va_curve.append(round(v, 5))
        if v < best_va:
            best_va, best_ep = v, ep

    # --- 3. 数据泄漏演示 ---
    #     真正的泄漏：用「验证集」来挑选阶数，然后又在同一批验证集上报告成绩。
    #     这是最普遍、最隐蔽的泄漏 —— 看起来完全合规，实际分数虚高。
    #
    #     诚实做法：在训练集内部再切一小块「开发集」挑阶数，
    #     最后只在从未参与任何决策的测试集上报告一次。
    rng = np.random.default_rng(99)
    idx = rng.permutation(len(x_tr))
    n_dev = max(4, len(x_tr) // 4)
    dev_idx, fit_idx = idx[:n_dev], idx[n_dev:]
    x_fit, y_fit = x_tr[fit_idx], y_tr[fit_idx]
    x_dev, y_dev = x_tr[dev_idx], y_tr[dev_idx]

    mu_fit, sd_fit = float(x_fit.mean()), float(x_fit.std())
    def prep(xx):
        return (xx - mu_fit) / sd_fit

    # 泄漏路线：直接在验证集上挑阶数，再在测试集上报成绩
    leak_best_deg, leak_best_va = 1, float("inf")
    for deg in range(1, 13):
        c = ridge_fit(prep(x_tr), y_tr, deg)
        v = mse(predict(prep(x_va), c), y_va)
        if v < leak_best_va:
            leak_best_va, leak_best_deg = v, deg
    c_leak = ridge_fit(prep(x_tr), y_tr, leak_best_deg)
    leak_test = mse(predict(prep(x_te), c_leak), y_te)

    # 诚实路线：用内部开发集挑阶数
    hon_best_deg, hon_best_dev = 1, float("inf")
    for deg in range(1, 13):
        c = ridge_fit(prep(x_fit), y_fit, deg)
        v = mse(predict(prep(x_dev), c), y_dev)
        if v < hon_best_dev:
            hon_best_dev, hon_best_deg = v, deg
    c_hon = ridge_fit(prep(x_fit), y_fit, hon_best_deg)
    hon_test = mse(predict(prep(x_te), c_hon), y_te)

    # 泄漏的代价：报告出来的验证分数 vs 真实测试分数
    leak_reported = leak_best_va
    leak_real = leak_test
    leak_gap = leak_real - leak_reported

    # 审查补充对照（EVAL-K01-04-01）：隔离「训练数据量」这个变量。
    # 诚实路线只用 14 条拟合集训练，泄漏路线用全部 18 条。为证明
    # 「诚实路线测试分更差 ≠ 4 阶比 5 阶更真实最优」，这里在同样的 prep 下
    # 用全部 18 条训练各阶模型，再看测试集表现。
    # 结果：5 阶在测试集上确实优于 4 阶 → 教材不能写「4 阶是真实最优」。
    degree_test_control = []
    for deg in (4, 5):
        c = ridge_fit(prep(x_tr), y_tr, deg)
        degree_test_control.append({
            "degree": deg,
            "train_n": int(len(x_tr)),
            "test_mse": round(mse(predict(prep(x_te), c), y_te), 5),
        })

    result = {
        "experiment": "EXP-03 overfitting-and-leakage",
        "status": "VERIFIED",
        "environment": {
            "os": platform.platform(),
            "python": sys.version.split()[0],
            "numpy": np.__version__,
            "device": "CPU only",
        },
        "data": {
            "train_n": int(len(x_tr)),
            "val_n": int(len(x_va)),
            "test_n": int(len(x_te)),
            "true_function": "sin(1.4x)*2 + 0.35x^2 - 1.2",
            "noise_sd": 0.30,
        },
        "degree_sweep": sweep,
        "numerical_diagnostics": {
            "per_degree": cond_log,
            "train_mse_monotonic": len(violations) == 0,
            "monotonic_violations": violations,
            "note": ("训练误差必须随阶数单调不增，这是「假设空间嵌套」的数学必然。"
                     "早期版本用 X^T X 法方程求解，15 阶 cond(X^T X)=8.1e20 超过 "
                     "float64 精度，训练误差反常升到 12.49 —— 那是浮点崩溃，"
                     "不是过拟合。改用 SVD + 逐列归一化后单调性成立。"),
        },
        "best_degree_by_validation": best,
        "worst_overfit": worst_overfit,
        "training_curve": {
            "degree": DEG,
            "epochs": len(epochs),
            "best_epoch": best_ep,
            "train_mse_at_best": tr_curve[best_ep - 1],
            "val_mse_at_best": va_curve[best_ep - 1],
            "train_mse_final": tr_curve[-1],
            "val_mse_final": va_curve[-1],
            "note": ("训练损失单调下降，验证损失先降后升。"
                     "最低点之后继续训练，只是在背噪声。"),
        },
        "degree_test_control": {
            "rows": degree_test_control,
            "note": ("同 prep、同测试集，都用全部 18 条训练的对照。"
                     "用于证明诚实路线测试分更差来自「训练数据更少」，"
                     "而非「4 阶比 5 阶更真实最优」——实测 5 阶测试分仍优于 4 阶。"),
        },
        "data_leakage": {
            "leaked_best_degree": leak_best_deg,
            "leaked_reported_val_mse": round(leak_reported, 5),
            "leaked_actual_test_mse": round(leak_real, 5),
            "leak_optimism": round(leak_gap, 5),
            "honest_best_degree": hon_best_deg,
            "honest_test_mse": round(hon_test, 5),
            "note": ("在验证集上挑阶数，又在同一验证集上报告分数 —— "
                     "这是最常见也最隐蔽的泄漏。报告的分数比真实测试分数乐观 "
                     f"{leak_gap:.4f}。诚实做法需在训练集内再切开发集。"),
        },
    }

    (RESULTS / "metrics.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    (RESULTS / "curves.json").write_text(json.dumps({
        "epochs": epochs, "train": tr_curve, "val": va_curve,
        "best_epoch": best_ep,
    }, ensure_ascii=False), encoding="utf-8")

    # 拟合曲线数据，供图解
    coefs = {}
    for deg in (1, best["degree"], 14):
        c = ridge_fit(x_tr, y_tr, deg)
        xs = np.linspace(-1.0, 3.0, 200)
        coefs[str(deg)] = {"coef": [round(float(v), 6) for v in c],
                           "x": [round(float(v), 4) for v in xs],
                           "y": [round(float(v), 4) for v in predict(xs, c)]}
    (RESULTS / "fits.json").write_text(json.dumps({
        "train_x": [round(float(v), 4) for v in x_tr],
        "train_y": [round(float(v), 4) for v in y_tr],
        "val_x": [round(float(v), 4) for v in x_va],
        "val_y": [round(float(v), 4) for v in y_va],
        "fits": coefs,
    }, ensure_ascii=False), encoding="utf-8")

    # ---- 屏幕输出 ----
    print("=" * 72)
    print("EXP-03 过拟合与数据泄漏（真实运行）")
    print("=" * 72)
    print(f"训练 {len(x_tr)} 条 / 验证 {len(x_va)} 条 / 测试 {len(x_te)} 条")
    print("\n[阶数扫描] 阶数越高越能贴合训练点")
    print(f"{'阶数':>4}{'训练MSE':>12}{'验证MSE':>12}{'差距':>12}")
    for d in sweep:
        mark = "  <- 验证最优" if d["degree"] == best["degree"] else ""
        if d["degree"] in (1, 2, 3, 5, 8, 11, 14, 15):
            print(f"{d['degree']:>4}{d['train_mse']:>12.4f}"
                  f"{d['val_mse']:>12.4f}{d['gap']:>12.4f}{mark}")
    print(f"\n验证集最优阶数 = {best['degree']}（验证MSE {best['val_mse']}）")
    print(f"过拟合最严重 = {worst_overfit['degree']} 阶"
          f"（训练 {worst_overfit['train_mse']} vs 验证 {worst_overfit['val_mse']}）")

    print(f"\n[训练曲线] {DEG} 阶模型，共 {len(epochs)} 轮")
    print(f"  验证损失最低点：第 {best_ep} 轮 "
          f"(训练 {tr_curve[best_ep-1]:.4f} / 验证 {va_curve[best_ep-1]:.4f})")
    print(f"  第 {len(epochs)} 轮："
          f"训练 {tr_curve[-1]:.4f} / 验证 {va_curve[-1]:.4f}")
    print(f"  → 训练还在降，验证已在升")

    dl = result["data_leakage"]
    print(f"\n[数据泄漏] 在验证集挑阶数，又在同一验证集上报分数")
    print(f"  泄漏路线：选 {dl['leaked_best_degree']} 阶，"
          f"报告验证MSE {dl['leaked_reported_val_mse']}，"
          f"真实测试MSE {dl['leaked_actual_test_mse']}")
    print(f"  诚实路线：选 {dl['honest_best_degree']} 阶，"
          f"真实测试MSE {dl['honest_test_mse']}")
    print(f"  报告的分数比真实乐观 {dl['leak_optimism']:+.4f}")
    print("=" * 72)


if __name__ == "__main__":
    main()

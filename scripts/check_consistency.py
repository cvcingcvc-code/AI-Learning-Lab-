"""教材—实验结果一致性 + 废弃数值复发检测。

这是把 ERR-2026-12-12-13（K01-02 引用了已被 EXP-03 修正废弃的旧数值）
转化成自动化回归测试：同样的错误再用不同措辞写进任何教材，都会被抓出。

设计要点：
1. 数字溯源：教材中的关键数字必须能在对应 metrics.json 找到（按显示精度容差）。
2. 废弃值检测：某些数值只在一个「反面教材」白名单位置合法出现，
   出现在其他任何教材/课件元数据里都判为复发。
   这样 K01-04 §5.6 的「那个 12.49 不是过拟合」合法，
   而 K01-02 把 321676 当真实结果陈述会被拦下。
3. 灵敏度自检（--self-test）：用合成缺陷文本证明检测器真的能抓到缺陷，
   否则「全绿」只是它什么都没检查。

用法：
    python scripts/check_consistency.py            # 检查
    python scripts/check_consistency.py --self-test # 灵敏度自检
退出码：0 = 通过，1 = 发现问题。
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# ---- 1. 数字溯源：教材显示值 -> (metrics.json 路径, JSON 取值函数) ----
# 只列容易过期、审查中最关键的锚点数字，不追求穷举。
def _e2():
    return json.loads((ROOT / "experiments/exp-02-loss-functions/results/metrics.json")
                      .read_text(encoding="utf-8"))


def _e3():
    return json.loads((ROOT / "experiments/exp-03-overfitting/results/metrics.json")
                      .read_text(encoding="utf-8"))


def _e1():
    return json.loads((ROOT / "experiments/exp-01-gradient-descent/results/metrics.json")
                      .read_text(encoding="utf-8"))


def _e4():
    return json.loads((ROOT / "experiments/exp-04-python-basics/results/metrics.json")
                      .read_text(encoding="utf-8"))


def _decimals(shown):
    """按实际显示精度算小数位：尾随零是为对齐表格补的，不算有效精度。
    例：183469.87300 -> 3 位（对应 metrics 183469.87278 保留 3 位为 183469.873）。"""
    if "." not in shown:
        return 0
    return len(shown.split(".")[1].rstrip("0"))


def _trace_specs():
    e1, e2, e3 = _e1(), _e2(), _e3()
    d15 = next(s for s in e3["degree_sweep"] if s["degree"] == 15)
    d5 = next(s for s in e3["degree_sweep"] if s["degree"] == 5)
    c = e3["training_curve"]
    e4 = _e4()
    bmi = {r["name"]: r for r in e4["bmi_results"]}
    lf = e4["language_facts"]
    specs = {
        "textbooks/K01-03-gradient-descent.md": {
            "6355.05": e1["main_run"]["loss_start"],
            "14.7361": e1["main_run"]["loss_end"],
            "99.77": e1["main_run"]["loss_reduction_pct"],
            "66698.4": e1["standardization_study"]["hessian_condition_number_raw"],
        },
        "textbooks/K01-02-model-params-loss.md": {
            "0.8184": e2["reference_ols"]["with_outlier"]["w"],
            "0.1041": e2["fits"]["mse"]["w_shift_from_one_point"],
            "0.0049": e2["fits"]["mae"]["w_shift_from_one_point"],
            "0.0058": e2["fits"]["huber"]["w_shift_from_one_point"],
            "48553": e2["convergence_audit"]["condition_number"],
            "111796": e2["convergence_audit"]["steps_to_reduce_slow_error_10x"],
            "0.7966": e2["oscillation_demo"]["fixed_lr"]["w_last200_std"],
            "0.0674": e2["oscillation_demo"]["decaying_lr"]["w_last200_std"],
            "1.5932": e2["oscillation_demo"]["fixed_lr"]["w_max"],
        },
        "textbooks/K01-04-train-val-test-overfitting.md": {
            "0.02298": d15["train_mse"],
            "183469.87300": d15["val_mse"],
            "0.11535": d5["val_mse"],
            "0.03025": d5["gap"],
            "0.05584": e3["data_leakage"]["leak_optimism"],
            "0.17119": e3["data_leakage"]["leaked_actual_test_mse"],
            "0.18595": e3["data_leakage"]["honest_test_mse"],
            "0.12757": c["val_mse_at_best"],
            "0.13687": c["val_mse_final"],
            "0.18742": next(r["test_mse"] for r in e3["degree_test_control"]["rows"]
                            if r["degree"] == 4),
        },
        "textbooks/K03-01-first-python.md": {
            "900": lf["width_times_height"],
            "128": lf["two_pow_seven"],
            "14.0": lf["mixed_type_result"],
            "0.30000000000000004": lf["float_sum_01_02"],
            "16.33": bmi["甲"]["bmi_rounded"],
            "22.20": bmi["乙"]["bmi_rounded"],
            "26.78": bmi["丙"]["bmi_rounded"],
            "31.02": bmi["丁"]["bmi_rounded"],
            "411": e4["score_stats"]["total"],
            "82.2": e4["score_stats"]["average"],
            "92": e4["score_stats"]["max"],
            "66": e4["score_stats"]["min"],
        },
    }
    return specs


# ---- 2. 废弃值白名单 ----
# 每个废弃模式可有多个合法位置，每个位置用 section（md 章节）或
# context（关键词，用于 JSON/无标题文本）佐证是「反面教材」而非「正面结论」。
# 不在任何合法位置出现 = 复发。
STALE = [
    {
        "pattern": "12.48847",
        "allowed": [{"file": "textbooks/K01-04-train-val-test-overfitting.md",
                     "section": "### 5.6"}],
    },
    {
        "pattern": "12.49",
        "allowed": [
            {"file": "textbooks/K01-04-train-val-test-overfitting.md",
             "section": "### 5.6"},
            {"file": "curriculum/_lessons/K01-04.json",
             "context": "不是过拟合"},   # §5.6 标题页
            {"file": "curriculum/_lessons/K01-04.json",
             "context": "浮点溢出"},     # §5.6 note 页
        ],
    },
    {
        "pattern": "321676.15863",
        "allowed": [{"file": "textbooks/K01-04-train-val-test-overfitting.md",
                     "section": "### 5.6"}],
    },
    {
        "pattern": "321676",
        "allowed": [{"file": "textbooks/K01-04-train-val-test-overfitting.md",
                     "section": "### 5.6"}],
    },
]


def _in_allowed_section(text, pos, section):
    """判断 pos 是否位于指定章节标题之后、下一个同级/更高级标题之前。"""
    head = text[:pos]
    start = head.rfind(section)          # 最近的章节锚点位置
    if start == -1:
        return False
    # 从锚点标题的「下一行」到废弃值之间若出现任何 markdown 标题，说明已离开本节。
    after_heading = text[text.find("\n", start) + 1:pos]
    return re.search(r"(?m)^#{1,3}\s", after_heading) is None


# 扫描范围：所有教材 md + 课件 lesson 元数据 json + 实验 README
SCAN_GLOBS = ["textbooks/*.md", "curriculum/_lessons/*.json", "experiments/*/README.md"]


def scan_targets():
    files = []
    for g in SCAN_GLOBS:
        files.extend(ROOT.glob(g))
    return files


def check_trace():
    problems = []
    for rel, checks in _trace_specs().items():
        tb = (ROOT / rel).read_text(encoding="utf-8")
        for shown, actual in checks.items():
            if shown not in tb:
                problems.append(f"[溯源缺失] {rel}: 教材未出现锚点数字 {shown}")
                continue
            dec = _decimals(shown)
            if abs(round(float(actual), dec) - float(shown)) >= 10 ** (-dec) / 2 + 1e-9:
                problems.append(
                    f"[溯源不符] {rel}: 教材 {shown}（精度 {dec} 位）与 metrics {actual} 不一致")
    return problems


def check_stale_on(files=None):
    """返回 (问题列表, 扫描文件数)。files 参数便于 self-test 注入合成文本。"""
    if files is None:
        files = scan_targets()
    problems = []
    for f in files:
        try:
            text = f.read_text(encoding="utf-8")
        except Exception:
            continue
        rel = f.relative_to(ROOT).as_posix() if f.is_relative_to(ROOT) else str(f)
        for rule in STALE:
            for m in re.finditer(re.escape(rule["pattern"]), text):
                legal = False
                for spot in rule["allowed"]:
                    if rel != spot["file"]:
                        continue
                    if "section" in spot and _in_allowed_section(
                            text, m.start(), spot["section"]):
                        legal = True
                        break
                    if "context" in spot:
                        window = text[max(0, m.start() - 250):m.end() + 250]
                        if spot["context"] in window:
                            legal = True
                            break
                if legal:
                    continue  # 合法的反面教材引用
                line = text[:m.start()].count("\n") + 1
                problems.append(
                    f"[废弃值复发] {rel}:{line} 出现已废弃值 {rule['pattern']}，"
                    f"不在任何白名单语境（反面教材节）")
    return problems, len(files)


def self_test():
    """灵敏度验证：合成缺陷必须被抓到，干净文本必须不误报。"""
    # 直接用内存文本 + 伪造的相对路径，避免污染真实教材文件。
    cases = [
        # (相对路径, 文本, 期望问题数下限, 期望问题数上限, 说明)
        ("textbooks/K01-99-bad.md",
         "# 测试\n15 阶训练误差 12.49，验证误差 321676，差 2.5 万倍。\n",
         2, 99, "缺陷：非白名单文件正面引用旧值 -> 必须抓到"),
        ("textbooks/K01-99-good.md",
         "# 测试\n15 阶训练误差 0.0230，验证误差 183470，差 798 万倍。\n",
         0, 0, "干净：用真实值 -> 不允许误报"),
        # 合法反面教材：白名单文件 + 正确的 5.6 章节锚点 -> 必须放行
        ("textbooks/K01-04-train-val-test-overfitting.md",
         "# 标题\n## 5. 数据泄漏\n### 5.6 那个 12.49 不是过拟合\n"
         "早期版本长这样：15 阶 12.48847 / 321676.15863。\n"
         "## 6. 下一节\n正文不再提旧值。\n",
         0, 0, "合法：K01-04 §5.6 反面教材 -> 必须放行"),
    ]
    all_ok = True
    for rel, text, lo, hi, desc in cases:
        # 临时写入真实白名单路径下才能被 check_stale_on 正确识别相对路径。
        p = ROOT / rel
        backup = None
        if p.exists():
            backup = p.read_text(encoding="utf-8")
        p.write_text(text, encoding="utf-8")
        try:
            probs, _ = check_stale_on([p])
            ok = lo <= len(probs) <= hi
            all_ok &= ok
            print(f"[self-test] {'OK  ' if ok else 'FAIL'} {desc} "
                  f"(抓到 {len(probs)}, 期望 {lo}-{hi})")
            for x in probs[:3]:
                print("      ", x)
        finally:
            if backup is not None:
                p.write_text(backup, encoding="utf-8")
            else:
                p.unlink(missing_ok=True)
    return 0 if all_ok else 1


def main():
    if "--self-test" in sys.argv:
        return self_test()
    problems = check_trace()
    stale_p, nfiles = check_stale_on()
    problems += stale_p
    print(f"[consistency] 溯源锚点检查 + 废弃值扫描（{nfiles} 文件）")
    if problems:
        for p in problems:
            print("  FAIL", p)
        print(f"[consistency] 发现 {len(problems)} 处问题")
        return 1
    print("[consistency] PASS — 无溯源缺失、无废弃值复发")
    return 0


if __name__ == "__main__":
    sys.exit(main())

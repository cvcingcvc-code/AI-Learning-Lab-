#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
EXP-04　Python 基础程序：BMI 计算器 + 成绩统计

本实验服务于 K03-01《第一行 Python：变量、类型与表达式》，兼作 K03-02 的铺垫。
它不是一个"数值算法实验"，而是一个**可验证的程序正确性实验**：
把教材里讲的每个语言事实，变成一条能自动断言(windows下也可跑)的真实检查。

设计原则（与本项目其它实验一致）：
  1. 所有输出写入 results/metrics.json，教材数字必须从该文件核对。
  2. 不使用任何虚构数据；BMI 分类阈值来自国家卫生行业标准 WS/T 428-2013。
  3. 每条断言都是可失败的：一旦 Python 语义变化，实验会报错而不是悄悄通过。
  4. 只依赖 Python 标准库，零基础读者 copy 即可运行。

判定标准（WS/T 428-2013《成人体重判定》表 1）：
  体重过低   BMI < 18.5
  体重正常   18.5 <= BMI < 24.0
  超重       24.0 <= BMI < 28.0
  肥胖       BMI >= 28.0
来源：国家卫生健康委员会标准原文
      https://www.nhc.gov.cn/wjw/yingyang/201308/a233d450fdbc47c5ad4f08b7e394d1e8/files/1739783525660_19757.pdf

运行：python run_experiment.py
"""

from __future__ import annotations

import json
import platform
import sys
from pathlib import Path

# ---- BMI 分类：阈值直接对应 WS/T 428-2013，边界用 "<" 表达半开区间 ----
def bmi_category(bmi: float) -> str:
    """按 WS/T 428-2013 判定成人 BMI 分类。输入必须为正数。"""
    if bmi < 0:
        raise ValueError("BMI 不能为负数")
    if bmi < 18.5:
        return "体重过低"
    if bmi < 24.0:
        return "体重正常"
    if bmi < 28.0:
        return "超重"
    return "肥胖"


def calc_bmi(weight_kg: float, height_m: float) -> float:
    """BMI = 体重(kg) / 身高(m) 的平方。除零由 Python 自己抛 ZeroDivisionError。"""
    if height_m <= 0:
        raise ValueError("身高必须为正数")
    return weight_kg / (height_m * height_m)


def main() -> dict:
    checks: list[dict] = []

    def check(name: str, got, expected, note: str = ""):
        """记录一条可失败断言。"""
        ok = got == expected
        checks.append({"name": name, "got": str(got),
                       "expected": str(expected), "pass": ok, "note": note})
        if not ok:
            raise AssertionError(f"{name}: 期望 {expected!r}，实际 {got!r}")

    # ---- 1. 变量与表达式：官方文档 introduction.html §3.1.1 的例子 ----
    width = 20
    height_expr = 5 * 9
    check("变量赋值后可用于表达式", width * height_expr, 900,
          "对应官方教程 width=20; height=5*9; width*height -> 900")

    # ---- 2. 类型：int / float / bool 的关系（stdtypes.html 权威表述）----
    check("整数除法 / 返回 float", type(8 / 5).__name__, "float",
          "Python 3 中 / 总是 true division，返回 float")
    check("地板除 // 返回 int", type(17 // 3).__name__, "int")
    check("取余 % 的值", 17 % 3, 2)
    check("幂运算 **", 2 ** 7, 128)
    check("bool 是 int 的子类", issubclass(bool, int), True,
          "stdtypes.html: Booleans are a subtype of integers")
    check("True 在数值上下文等于 1", True + 1, 2)
    check("int 与 float 混合运算结果为 float", type(4 * 3.75 - 1).__name__, "float")

    # ---- 3. 浮点精度陷阱：可验证的语言事实，不是玄学 ----
    fsum = 0.1 + 0.2
    check("0.1+0.2 不等于 0.3（二进制浮点）", fsum == 0.3, False,
          f"实际得到 {fsum!r}")
    check("round 可得到期望的一位小数", round(fsum, 1), 0.3,
          "教学要点：比较浮点数用容差或 round，不要用 ==")

    # ---- 4. 真值测试：0 / 0.0 / 空字符串为假 ----
    check("0 的真值为 False", bool(0), False)
    check("0.0 的真值为 False", bool(0.0), False)
    check("空字符串的真值为 False", bool(""), False)
    check("非空字符串的真值为 True", bool("0"), True,
          "注意：字符串 '0' 非空，所以为真 —— 与数字 0 相反")

    # ---- 5. BMI 计算器：真实计算，覆盖四个分类与两个边界点 ----
    people = [
        {"name": "甲", "weight": 50, "height": 1.75},
        {"name": "乙", "weight": 68, "height": 1.75},
        {"name": "丙", "weight": 82, "height": 1.75},
        {"name": "丁", "weight": 95, "height": 1.75},
    ]
    bmi_results = []
    for p in people:
        bmi = calc_bmi(p["weight"], p["height"])
        bmi_results.append({
            "name": p["name"], "weight_kg": p["weight"], "height_m": p["height"],
            "bmi_rounded": round(bmi, 2), "category": bmi_category(bmi),
        })
    # 用分类结果做断言，验证边界逻辑真的按标准走
    check("BMI 四人分类序列", [r["category"] for r in bmi_results],
          ["体重过低", "体重正常", "超重", "肥胖"])
    # 精确边界：18.5 归入"正常"，24.0 归入"超重"（左闭右开）
    check("边界 18.5 归正常", bmi_category(18.5), "体重正常")
    check("边界 24.0 归超重", bmi_category(24.0), "超重")
    check("边界 28.0 归肥胖", bmi_category(28.0), "肥胖")
    check("边界 18.49999 归过低", bmi_category(18.49999), "体重过低")

    # ---- 6. 成绩统计：展示列表 / 循环 / 累加（K03-02 的钩子）----
    scores = [85, 92, 78, 90, 66]
    total = 0
    for s in scores:                      # 用循环，不用 sum()，教学目的
        total += s
    average = total / len(scores)
    check("成绩总分", total, 411)
    check("成绩平均分（float）", average, 82.2)
    check("最高分", max(scores), 92)
    check("最低分", min(scores), 66)

    # ---- 7. 可复现性：同输入两次计算逐位一致 ----
    check("BMI 计算可复现", calc_bmi(68, 1.75), calc_bmi(68, 1.75))

    result = {
        "experiment": "EXP-04",
        "status": "VERIFIED" if all(c["pass"] for c in checks) else "FAILED",
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "dependencies": "仅标准库（math/platform/sys/pathlib 之外无第三方依赖）",
        },
        "standard": {
            "name": "WS/T 428-2013《成人体重判定》表 1",
            "source": "https://www.nhc.gov.cn/wjw/yingyang/201308/a233d450fdbc47c5ad4f08b7e394d1e8/files/1739783525660_19757.pdf",
            "thresholds": {
                "体重过低": "BMI < 18.5",
                "体重正常": "18.5 <= BMI < 24.0",
                "超重": "24.0 <= BMI < 28.0",
                "肥胖": "BMI >= 28.0",
            },
        },
        "language_facts": {
            "width_times_height": width * height_expr,
            "eight_div_five": 8 / 5,
            "eight_div_five_type": type(8 / 5).__name__,
            "seventeen_floor_div_three": 17 // 3,
            "seventeen_mod_three": 17 % 3,
            "two_pow_seven": 2 ** 7,
            "bool_is_subclass_of_int": issubclass(bool, int),
            "true_plus_one": True + 1,
            "mixed_type_result": 4 * 3.75 - 1,
            "mixed_type_result_kind": type(4 * 3.75 - 1).__name__,
            "float_sum_01_02": fsum,
            "float_sum_equals_03": fsum == 0.3,
            "float_sum_rounded": round(fsum, 1),
            "truth_values": {
                "bool_0": bool(0), "bool_0_0": bool(0.0),
                "bool_empty_str": bool(""), "bool_str_0": bool("0"),
            },
        },
        "bmi_results": bmi_results,
        "score_stats": {
            "scores": scores, "total": total,
            "average": average, "max": max(scores), "min": min(scores),
        },
        "checks": checks,
        "checks_total": len(checks),
        "checks_passed": sum(1 for c in checks if c["pass"]),
        "conclusion": (
            f"{len(checks)} 条断言全部通过：变量赋值、类型关系（bool 是 int 子类）、"
            "运算符语义（/ 返回 float、// 取整、% 取余、** 幂）、"
            "浮点精度陷阱、真值测试、BMI 边界判定、循环累加，"
            "以及同输入计算可复现。所有数字来自本机真实运行。"
        ),
    }
    out = Path(__file__).resolve().parent / "results" / "metrics.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    json.dump(result, open(out, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print(f"[EXP-04] {result['status']}  {result['checks_passed']}/{result['checks_total']} 断言通过")
    for r in bmi_results:
        print(f"  {r['name']}  {r['weight_kg']}kg / {r['height_m']}m "
              f"-> BMI {r['bmi_rounded']}  {r['category']}")
    print(f"  浮点：0.1+0.2 = {fsum!r}（== 0.3 ? {fsum == 0.3}）")
    print(f"  成绩：总分 {total}，平均 {average}，最高 {max(scores)}，最低 {min(scores)}")
    print(f"  结果已写入 {out.relative_to(Path(__file__).resolve().parent.parent.parent)}")
    return result


if __name__ == "__main__":
    main()

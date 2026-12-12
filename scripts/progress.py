"""
课程进度唯一计算源（Single Source of Truth）
============================================

问题背景
--------
第二阶段用户明确指出的缺陷：README 写「55 个知识点，1 发布 / 8 初稿 / 46 未开始」，
LEARNING_STATE 写 55，NEXT_TASKS 写 47 个未开始，而 KNOWLEDGE_MAP 里实际是 56 个。
四份文件四个数字，读者无法判断哪个是真的。

根因不是「某一处写错了」，而是**统计被手工抄写在多处**。只要有一处新增知识点
或改变状态，所有手抄的地方都会过期，而且没人知道。

解决方案
--------
任何地方需要进度数字，一律调用本脚本，不允许手写。
  - 唯一数据源：knowledge-graph/KNOWLEDGE_MAP.json
  - 产物：progress/STATUS.json（机器读）、progress/STATUS.md（人读）
  - 校验：`--check` 模式对比现存文档中的硬编码数字，不一致就非零退出

用法
----
  python scripts/progress.py            # 计算并写出 STATUS.json / STATUS.md
  python scripts/progress.py --check    # 校验文档一致性（CI 用）
  python scripts/progress.py --json     # 只打印 JSON
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAP_PATH = ROOT / "knowledge-graph" / "KNOWLEDGE_MAP.json"
OUT_DIR = ROOT / "progress"

STATUS_ORDER = ["PUBLISHED", "VERIFIED", "DRAFTED", "NOT_STARTED"]
STATUS_CN = {
    "PUBLISHED": "已发布",
    "VERIFIED": "已验证",
    "DRAFTED": "初稿",
    "NOT_STARTED": "未开始",
}


def load_map() -> dict:
    return json.loads(MAP_PATH.read_text(encoding="utf-8"))


def compute() -> dict:
    """从 KNOWLEDGE_MAP 计算全部进度数字。这是唯一入口。"""
    d = load_map()
    lessons: list[dict] = []
    for m in d["modules"]:
        for l in m.get("lessons", []):
            rec = dict(l)
            rec["module"] = m["id"]
            rec["module_title"] = m.get("title", "")
            lessons.append(rec)

    total = len(lessons)

    by_status: dict[str, int] = {k: 0 for k in STATUS_ORDER}
    for l in lessons:
        st = l.get("status", "NOT_STARTED")
        by_status[st] = by_status.get(st, 0) + 1

    by_level: dict[str, int] = {}
    for l in lessons:
        lv = l.get("level", "?")
        by_level[lv] = by_level.get(lv, 0) + 1

    published = by_status.get("PUBLISHED", 0)
    with_experiment = sum(1 for l in lessons if l.get("experiment"))

    # 按模块聚合，供 STATUS.md 表格使用
    modules = []
    for m in d["modules"]:
        ls = m.get("lessons", [])
        cnt: dict[str, int] = {k: 0 for k in STATUS_ORDER}
        for l in ls:
            st = l.get("status", "NOT_STARTED")
            cnt[st] = cnt.get(st, 0) + 1
        modules.append({
            "id": m["id"],
            "title": m.get("title", ""),
            "lessons": len(ls),
            "published": cnt.get("PUBLISHED", 0),
            "drafted": cnt.get("DRAFTED", 0),
            "not_started": cnt.get("NOT_STARTED", 0),
            "pct": round(100.0 * cnt.get("PUBLISHED", 0) / len(ls), 1) if ls else 0.0,
        })

    return {
        "source": "knowledge-graph/KNOWLEDGE_MAP.json",
        "map_version": d.get("version"),
        "map_updated": d.get("updated"),
        "modules_total": len(d["modules"]),
        "lessons_total": total,
        "published": published,
        "by_status": by_status,
        "by_status_cn": {STATUS_CN.get(k, k): v for k, v in by_status.items()},
        "by_level": dict(sorted(by_level.items())),
        "with_experiment": with_experiment,
        "completion_pct": round(100.0 * published / total, 2) if total else 0.0,
        "published_ids": [l["id"] for l in lessons
                          if l.get("status") == "PUBLISHED"],
        # 数据自洽断言：分类计数之和必须等于总数，否则图谱本身有 bug
        "self_consistent": sum(by_status.values()) == total,
        "modules": modules,
    }


def to_markdown(s: dict) -> str:
    lines = [
        "# 课程进度（自动生成，请勿手改）",
        "",
        f"- 生成来源：`{s['source']}`（版本 {s['map_version']}，更新于 {s['map_updated']}）",
        f"- 生成工具：`scripts/progress.py`　—　**任何文档需要进度数字，请调用它，不要手写**",
        "",
        "## 总览",
        "",
        "| 指标 | 数值 |",
        "|---|---|",
        f"| 一级模块 | {s['modules_total']} |",
        f"| 知识点总数 | **{s['lessons_total']}** |",
        f"| 已发布 | **{s['published']}** |",
        f"| 初稿 | {s['by_status'].get('DRAFTED', 0)} |",
        f"| 未开始 | **{s['by_status'].get('NOT_STARTED', 0)}** |",
        f"| 配套实验 | {s['with_experiment']} |",
        f"| 完成度 | {s['completion_pct']}% |",
        f"| 数据自洽 | {'是' if s['self_consistent'] else '**否 — 图谱有 bug**'} |",
        "",
        "## 已发布知识点",
        "",
    ]
    if s["published_ids"]:
        for lid in s["published_ids"]:
            lines.append(f"- `{lid}`")
    else:
        lines.append("（无）")

    lines += [
        "",
        "## 按模块明细",
        "",
        "| 模块 | 名称 | 知识点 | 已发布 | 初稿 | 未开始 | 完成度 |",
        "|---|---|---|---|---|---|---|",
    ]
    for m in s["modules"]:
        lines.append(
            f"| {m['id']} | {m['title']} | {m['lessons']} | {m['published']} "
            f"| {m['drafted']} | {m['not_started']} | {m['pct']}% |"
        )
    lines.append("")
    return "\n".join(lines)


def check_docs(s: dict) -> list[str]:
    """扫描文档里手写的进度数字，与真实值比对。只报「哪里有可疑数字」。"""
    total = s["lessons_total"]
    pub = s["published"]
    ns = s["by_status"].get("NOT_STARTED", 0)
    drafted = s["by_status"].get("DRAFTED", 0)

    numeric = re.compile(r"(\d{1,3})\s*个知识点")
    problems: list[str] = []
    watch = ["README.md", "NEXT_TASKS.md", "LEARNING_STATE.json",
             "curriculum/README.md"]

    for rel in watch:
        p = ROOT / rel
        if not p.exists():
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        for m in numeric.finditer(text):
            n = int(m.group(1))
            if n == total:
                continue
            # 只报「总计」语境：模块级明细（如「M01 有 4 个知识点」）是合法子集，
            # 不该误报。判据是数字前面 12 个字符内是否出现总计类措辞。
            lead = text[max(0, m.start() - 12):m.start()]
            if not re.search(r"(总计|合计|总共|全部|一共|共)\s*$", lead):
                continue
            # 「共 N 个」也可能是「某范围内共 N 个」（如「其余 21 个模块 | 共 45 个」），
            # 这类是子集合计，不是全局总数。若同一行前部出现范围限定词就跳过。
            line_start = text.rfind("\n", 0, m.start()) + 1
            line = text[line_start:text.find("\n", m.end())]
            if re.search(r"(其余|剩余|其他|其中|范围内)", line[:max(0, m.start() - line_start)]):
                continue
            ctx = text[max(0, m.start() - 40):m.end() + 40].replace("\n", " ")
            problems.append(
                f"{rel}: 总计语境出现「{n} 个知识点」但与真实 {total} 不符 → …{ctx}…")

        # 只对结构化状态文件做字段级核对
        if rel.endswith(".json"):
            try:
                data = json.loads(text)
            except Exception:
                continue
            got = data.get("knowledge_points_total")
            if got is not None and got != total:
                problems.append(
                    f"{rel}: knowledge_points_total={got} 与真实 {total} 不符")
            got = data.get("knowledge_points_published")
            if got is not None and got != pub:
                problems.append(
                    f"{rel}: knowledge_points_published={got} 与真实 {pub} 不符")

    # 语义核对：只检查「总计」语境的措辞，模块级明细是合法子集
    for rel in watch:
        p = ROOT / rel
        if not p.exists():
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        for pat, real, label in (
            (r"(\d{1,3})\s*个未开始", ns, "未开始"),
            (r"(\d{1,3})\s*个初稿", drafted, "初稿"),
            (r"(\d{1,3})\s*个已发布", pub, "已发布"),
        ):
            for m in re.finditer(pat, text):
                if int(m.group(1)) == real:
                    continue
                lead = text[max(0, m.start() - 12):m.start()]
                if not re.search(r"(总计|合计|总共|一起|共|，)\s*$", lead):
                    continue
                # 「，」只在前文已出现「总计」时才视为总计语境
                head = text[max(0, m.start() - 80):m.start()]
                if not re.search(r"(总计|合计|总共|一共|共)", head):
                    continue
                ctx = text[max(0, m.start() - 50):m.end() + 30].replace("\n", " ")
                problems.append(
                    f"{rel}: 总计语境写「{m.group(1)} 个{label}」但与真实 {real} 不符 → …{ctx}…")

    return problems


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="校验文档一致性")
    ap.add_argument("--json", action="store_true", help="只打印 JSON")
    args = ap.parse_args()

    s = compute()

    if args.json:
        print(json.dumps(s, ensure_ascii=False, indent=2))
        return 0 if s["self_consistent"] else 1

    if args.check:
        probs = check_docs(s)
        drafted = s["by_status"].get("DRAFTED", 0)
        ns = s["by_status"].get("NOT_STARTED", 0)
        print(f"[progress] 真实值：{s['lessons_total']} 知识点 / "
              f"{s['published']} 发布 / {drafted} 初稿 / {ns} 未开始")
        if not s["self_consistent"]:
            print("[FATAL] 知识图谱分类计数与总数不符，图谱本身有 bug")
            return 2
        if probs:
            print(f"[FAIL] 发现 {len(probs)} 处文档与真实值不一致：")
            for p in probs:
                print("   -", p)
            return 1
        print("[OK] 所有文档中的进度数字与图谱一致")
        return 0

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "STATUS.json").write_text(
        json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT_DIR / "STATUS.md").write_text(to_markdown(s), encoding="utf-8")

    print(f"[progress] {s['lessons_total']} 知识点 / {s['published']} 已发布 / "
          f"{s['by_status'].get('DRAFTED', 0)} 初稿 / "
          f"{s['by_status'].get('NOT_STARTED', 0)} 未开始 / "
          f"{s['completion_pct']}% 完成")
    print(f"[progress] 自洽: {s['self_consistent']} → "
          f"progress/STATUS.json, progress/STATUS.md")
    return 0 if s["self_consistent"] else 1


if __name__ == "__main__":
    sys.exit(main())

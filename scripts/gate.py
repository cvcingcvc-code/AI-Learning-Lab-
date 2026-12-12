"""
统一质量门禁（单一入口）

为什么需要这个脚本（审计发现 ERR-2026-12-12-20）：
  各校验器单独调用时，PDF 的边距要靠人手传参（B5=18mm / mobile=13mm）。
  一旦传错（例如把 13 传给手机版），校验器会产出大量**假溢出**，
  并把错误的证据写进 *.layout-check.json，让"全绿"变成不可信的假象。
  本脚本从文件名推导边距，不给人传参的机会。

用法：
  python scripts/gate.py            # 全量门禁
  python scripts/gate.py --quick    # 跳过一致性自检（省时间）

任何一项失败 → 退出码 1。CI 与人工都只看退出码。
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"

# 边距只由文件名决定，不接受外部传参。
MARGIN_BY_SUFFIX = {"-B5.pdf": 18.0, "-mobile.pdf": 13.0}

TRACKED_JSON = [
    "LEARNING_STATE.json",
    "knowledge-graph/KNOWLEDGE_MAP.json",
    "progress/STATUS.json",
    "EXPERIMENT_REGISTRY.json",
]


def run(args: list[str]) -> tuple[bool, str]:
    """跑一个子进程，返回（是否成功, 输出尾部）。"""
    p = subprocess.run([sys.executable, *args], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8",
                       errors="ignore")
    tail = "\n".join((p.stdout or "").strip().splitlines()[-4:])
    return p.returncode == 0, tail


def margin_for(pdf: Path) -> float | None:
    for suf, mm in MARGIN_BY_SUFFIX.items():
        if pdf.name.endswith(suf):
            return mm
    return None


def check_error_refs() -> tuple[bool, str]:
    """错误编号引用不得悬空（教材/脚本/审查报告里引用的 ERR-* 必须已定义）。"""
    lib = (ROOT / "ERROR_LIBRARY.md").read_text(encoding="utf-8")
    defined = set(re.findall(r"^## (ERR-\S+)", lib, re.M))
    refs: set[str] = set()
    files = (list((ROOT / "textbooks").glob("*.md"))
             + list(SCRIPTS.glob("*.py"))
             + list((ROOT / "experiments").rglob("*.py"))
             + list((ROOT / "experiments").rglob("README.md"))
             + list((ROOT / "evaluations").glob("*.md"))
             + [ROOT / "ERROR_LIBRARY.md"])
    for f in files:
        refs |= set(re.findall(r"ERR-[0-9][0-9-]*",
                               f.read_text(encoding="utf-8", errors="ignore")))
    dangling = sorted(r for r in refs if r not in defined)
    if dangling:
        return False, f"悬空引用 {dangling}"
    return True, f"{len(defined)} 条定义，0 悬空"


def check_json() -> tuple[bool, str]:
    bad = []
    for rel in TRACKED_JSON:
        try:
            json.loads((ROOT / rel).read_text(encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            bad.append(f"{rel}: {e}")
    bad += [f"{p.name}: 非法" for p in (ROOT / "curriculum/_lessons").glob("*.json")
            if not _json_ok(p)]
    return (not bad), ("全部有效" if not bad else "; ".join(bad))


def _json_ok(p: Path) -> bool:
    try:
        json.loads(p.read_text(encoding="utf-8"))
        return True
    except Exception:  # noqa: BLE001
        return False


def main() -> int:
    quick = "--quick" in sys.argv
    results: list[tuple[str, bool, str]] = []

    pdfs = sorted((ROOT / "textbooks").glob("*.pdf"))
    for pdf in pdfs:
        mm = margin_for(pdf)
        if mm is None:
            results.append((f"PDF {pdf.name}", False, "文件名不含 -B5/-mobile，边距未定"))
            continue
        ok, tail = run(["scripts/check_pdf_layout.py", f"textbooks/{pdf.name}", str(mm)])
        results.append((f"PDF {pdf.name} ({mm:g}mm)", ok, tail))

    for pptx in sorted((ROOT / "slides").glob("*.pptx")):
        ok, tail = run(["scripts/check_pptx_layout.py", f"slides/{pptx.name}"])
        results.append((f"PPTX {pptx.name}", ok, tail))

    ok, tail = run(["scripts/progress.py", "--check"])
    results.append(("进度统计一致", ok, tail))

    ok, tail = run(["scripts/check_consistency.py"])
    results.append(("教材-实验一致", ok, tail))

    if not quick:
        ok, tail = run(["scripts/check_consistency.py", "--self-test"])
        results.append(("校验器灵敏度自检", ok, tail))

    ok, tail = check_error_refs()
    results.append(("错误编号引用", ok, tail))

    ok, tail = check_json()
    results.append(("状态 JSON 有效", ok, tail))

    ok, tail = run(["scripts/preflight_check.py"])
    results.append(("发布前检查", ok, tail))

    print("=" * 66)
    for name, ok, tail in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
        if not ok and tail:
            for line in tail.splitlines():
                print(f"        {line}")
    print("=" * 66)
    failed = [n for n, ok, _ in results if not ok]
    print(f"[gate] {len(results) - len(failed)}/{len(results)} 通过")
    if failed:
        print(f"[gate] FAIL — {len(failed)} 项未过：{', '.join(failed)}")
        return 1
    print("[gate] PASS — 全部门禁通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())

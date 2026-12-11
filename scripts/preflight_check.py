"""发布前完整性校验：链接、敏感信息、教材与实验结果一致性"""
import json
import re
from pathlib import Path

root = Path(__file__).resolve().parent.parent

print("=== 1. 相对链接完整性 ===")
bad = []
for md in root.rglob("*.md"):
    if ".git" in md.parts:
        continue
    txt = md.read_text(encoding="utf-8")
    for m in re.finditer(r"\[([^\]]+)\]\(([^)]+)\)", txt):
        link = m.group(2).strip()
        if link.startswith(("http://", "https://", "#", "mailto:")):
            continue
        target = (md.parent / link.split("#")[0]).resolve()
        if not target.exists():
            bad.append((md.relative_to(root).as_posix(), link))
print(f"broken relative links: {len(bad)}")
for b in bad[:20]:
    print("   ", b)

print("\n=== 2. 敏感信息扫描 ===")
patterns = {
    "openai_key": r"sk-[A-Za-z0-9]{20,}",
    "gh_token": r"gh[pousr]_[A-Za-z0-9]{30,}",
    "aws_key": r"AKIA[0-9A-Z]{16}",
    "generic_secret": r"""(?i)(api[_-]?key|secret|password)\s*[:=]\s*['"][A-Za-z0-9_\-]{16,}['"]""",
}
hits = []
for p in root.rglob("*"):
    if p.is_dir() or ".git" in p.parts:
        continue
    if p.suffix.lower() in (".pdf", ".png", ".svg", ".pptx"):
        continue
    try:
        t = p.read_text(encoding="utf-8")
    except Exception:
        continue
    for name, pat in patterns.items():
        for m in re.finditer(pat, t):
            hits.append((name, p.relative_to(root).as_posix(), m.group(0)[:40]))
print(f"sensitive hits: {len(hits)}")
for h in hits[:10]:
    print("   ", h)

print("\n=== 3. 教材数字 vs metrics.json 一致性 ===")
m = json.loads((root / "experiments/exp-01-gradient-descent/results/metrics.json")
               .read_text(encoding="utf-8"))
tb = (root / "textbooks/K01-03-gradient-descent.md").read_text(encoding="utf-8")
checks = {
    "6355.05": m["main_run"]["loss_start"],
    "14.7361": m["main_run"]["loss_end"],
    "99.77": m["main_run"]["loss_reduction_pct"],
    "0.9743": m["main_run"]["learned_w"],
    "0.8850": m["main_run"]["learned_b"],
    "0.8486": m["reference_ols"]["w"],
    "11.5934": m["reference_ols"]["b"],
    "66698.4": m["standardization_study"]["hessian_condition_number_raw"],
    "3.4951": m["standardization_study"]["standardized_1000_steps"]["loss"],
    "10.7091": m["standardization_study"]["raw_4000_steps"]["dist_to_ols"],
}
allok = True
for s, v in checks.items():
    in_tb = s in tb
    # 教材中的数字按显示精度四舍五入，因此按小数位数做容差比较，
    # 而不是要求浮点完全相等（metrics 里是 6355.0535，教材写 6355.05 是正确的）。
    dec = len(s.split(".")[1]) if "." in s else 0
    match = abs(round(float(v), dec) - float(s)) < 10 ** (-dec) / 2 + 1e-12
    ok = in_tb and match
    if not ok:
        allok = False
    print(f"  {'OK  ' if ok else 'FAIL'} {s:<10} metrics={v}  "
          f"in_textbook={in_tb}  rounded_ok={match}")
print("ALL MATCH:", allok)

print("\n=== 4. 文件大小 ===")
big = []
for p in root.rglob("*"):
    if p.is_dir() or ".git" in p.parts:
        continue
    sz = p.stat().st_size
    if sz > 5 * 1024 * 1024:
        big.append((p.relative_to(root).as_posix(), sz // 1024))
print(f"files > 5MB: {len(big)}")
for b in big:
    print("   ", b)

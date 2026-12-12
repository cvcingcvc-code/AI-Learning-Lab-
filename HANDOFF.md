# HANDOFF.md — 接手这份项目的第一份文件

> 面向：下一个接手的人，或下一个 AI 会话。
> 读完这一份就能开工，不需要读历史对话。
> 最后更新：2026-12-12

---

## 0. 一句话说清这是什么

一个**中文 AI 底层原理课程仓库**：不是教程合集，而是带**真跑实验**、**可溯源数字**、**独立审查报告**、**自动化质量门禁**的教材生产线。目前已产出 4 门课，覆盖「Python 第一行 → 模型与损失 → 梯度下降 → 训练/验证/过拟合」这条最关键的零基础链路。

**代码在这里**：`https://github.com/cvcingcvc-code/AI-Learning-Lab-`（分支 `main`）

---

## 1. 当前状态（可核查）

| 项 | 值 |
|---|---|
| 最新提交 | `6da61dd` + 本轮审计修复（见 `git log`） |
| 仓库规模 | 97 个跟踪文件，约 27 MB |
| 知识点总数 | **56**（24 个一级模块） |
| 已发布 `PUBLISHED` | **4** |
| 完课率 | **7.14%**（4/56，由脚本计算，非手写） |
| 真实可跑实验 | 4 个（EXP-01 ~ EXP-04） |
| 独立审查报告 | 4 份（最低 92 分，全部 PASS） |
| 质量门禁 | **18 项，全绿** |

> 数字全部由 `scripts/progress.py` 从 `knowledge-graph/KNOWLEDGE_MAP.json` 算出并写入 `progress/STATUS.json`。
> **不要手改这些数字**——文档里写死数字曾经导致过 55/56/46/47 四种互相矛盾的统计，门禁会直接抓你。

---

## 2. 已交付的 4 门课

| 课 | 标题 | 层次 | 配套实验 | 审查 |
|---|---|---|---|---|
| K03-01 | 第一行 Python：变量、类型与表达式 | L0–L1 | EXP-04 | 93/100 |
| K01-02 | 模型、参数与损失 | L0 | EXP-02 | 93/100 |
| K01-03 | 梯度下降：机器是怎么「学会」的 | L0–L2 | EXP-01 | 92/100 |
| K01-04 | 训练、验证、测试与过拟合 | L1–L2 | EXP-03 | 94/100 |

每门课的**完整闭环**都包含 7 类产物：

```
textbooks/K01-02-model-params-loss.md      ← 教材正文（14 项必备要素）
textbooks/K01-02-B5.pdf                    ← 平板版（18mm 边距）
textbooks/K01-02-mobile.pdf                ← 手机版（13mm 边距）
slides/K01-02.pptx                         ← 课件
diagrams/fig-k0102-*.svg + .png            ← 图解双格式
experiments/exp-02-loss-functions/          ← 实验代码 + results/metrics.json
evaluations/EVAL-K01-02-01.md              ← 独立审查报告
curriculum/_lessons/K01-02.json            ← 课程元数据（构建入口）
```

---

## 3. 五分钟上手

```bash
# 1) 克隆（不要放在 C 盘 —— 本项目硬性规定，见 AGENTS.md §2）
git clone https://github.com/cvcingcvc-code/AI-Learning-Lab-.git
cd AI-Learning-Lab-

# 2) 建虚拟环境（Python 3.13 实测可用）
python -m venv venv
venv/Scripts/python -m pip install numpy pandas matplotlib python-pptx reportlab pypdfium2 pillow

# 3) 跑门禁 —— 全绿说明环境 OK
python scripts/gate.py

# 4) 构建任一门课（会同时生成 PPTX + 双版 PDF）
python scripts/build_lesson.py K01-02
```

**依赖关键点**：字体用 Windows 自带 `C:/Windows/Fonts/msyh.ttc`（微软雅黑），路径写在 `scripts/lib_theme.py`。
**换到 Linux/macOS 必须改这一处**，否则中文会变成方框——`diagrams/` 里的墨迹比检查会显示 ink_ratio≈0。

---

## 4. 三个命令，覆盖 90% 日常

| 命令 | 作用 | 何时用 |
|---|---|---|
| `python scripts/gate.py` | **全量门禁 18 项**，失败退出 1 | 每次提交前必跑 |
| `python scripts/build_lesson.py <ID>` | 从 `curriculum/_lessons/<ID>.json` 生成 PPTX + 双版 PDF | 改完教材/课件定义后 |
| `python scripts/progress.py` | 重算进度写入 `progress/STATUS.json` | 改了任何课的状态后 |

`gate.py` 覆盖：8 份 PDF 布局、4 份 PPTX 几何、进度一致性、教材-实验数字一致性、校验器灵敏度自检、错误编号引用、状态 JSON 有效性、发布前检查（断链/敏感信息）。

> **边距不需要你传**——从文件名推导（`-B5.pdf`→18mm，`-mobile.pdf`→13mm）。这是刻意的：手传参数传错过一次，产出 194 条假溢出并污染了证据文件（ERR-2026-12-12-20）。

---

## 5. 谁是「唯一真相源」

文档多了必然打架，所以每个事实只能有一个来源：

| 事实 | 唯一来源 | 派生去向 |
|---|---|---|
| 知识点清单与依赖 | `knowledge-graph/KNOWLEDGE_MAP.json` | `progress/STATUS.json`、README 统计表 |
| 课程进度统计 | `progress/STATUS.json`（脚本生成） | README / curriculum/README |
| 实验数字 | `experiments/*/results/metrics.json` | 教材正文、审查报告 |
| 实验清单与状态 | `EXPERIMENT_REGISTRY.json` | README |
| 已知错误与教训 | `ERROR_LIBRARY.md` | 各教材的「踩坑」引用 |
| 下一步做什么 | `NEXT_TASKS.md` | — |
| 操作契约 | `AGENTS.md` | — |

**规则**：教材里的每个数字都必须能在 `metrics.json` 里找到。做不到就别写，或标 `UNTESTED`。

---

## 6. 质量标准（不能降）

- **百分制**，≥90 且门禁全过才允许标 `PUBLISHED`。当前 4 门课分别 93/93/92/94。
- **四层诚实标记**：`PUBLISHED`（有完整闭环+审查）/ `DRAFTED`（有草稿）/ `NOT_TESTED` / `UNTESTED`。
- **审查必须抓缺陷**。本轮 4 份审查共抓出并修正 6 个真实错误——只打分的审查不算审查。
- **校验器必须自证灵敏**。`check_consistency.py --self-test` 用 3 个合成样例验证「该抓的抓到、不该报的不报」。全绿但没做过灵敏度验证的门禁是不可信的。

---

## 7. 已知限制（如实声明，不要美化）

| 限制 | 影响 | 何时能解 |
|---|---|---|
| **无 PPT 渲染器**（本机无 PowerPoint/LibreOffice/WPS） | PPTX 只做了几何校验（越界/溢出/重叠/空页/字体/断图），**不等于目视验收** | 装 LibreOffice 后可截图对比 |
| **`UNVERIFIED` 视觉验收** | 4 份 PPTX 的真实观感未被任何人眼确认 | 同上 |
| **`HUMAN_UNTESTED`** | 没有任何真人试读过教材，教学效果无实证 | 找 1 位非技术背景读者做最小试读 |
| **非独立第三方评审** | 4 份审查报告由同一 Agent 切换角色完成，不算真正独立 | 换模型/换会话做对抗式审查 |
| **概念图内部排版** | matplotlib 位图里的文字重叠，PPT/PDF 几何校验**完全覆盖不到**，只能人工目视（ERR-2026-12-12-16） | 每次重生成图后必须看图 |

---

## 8. 踩过的坑（按危险度排序，读它能省几天）

1. **`AdapterRAM` 是 uint32，>4GB 会溢出** → 曾把 6GB 显存写成 4GB 并写进多处文档。查显存用 `nvidia-smi`，别信 CIM。
2. **法方程 `XᵀX` 条件数爆掉 ≠ 过拟合** → 15 阶多项式 `cond=8.1e20`，训练误差反升到 12.49，被误当教科书级过拟合证据。改 SVD + 逐列归一化后恢复单调。**看到「高阶模型训练误差反而变大」，先怀疑数值，再怀疑理论。**
3. **「实验结果和理论不符」先排除没收敛** → MSE 10 万步 `w=0.8376` vs 闭式解 `0.8184`，看着像学错了；跑到 200 万步逐位一致。慢方向衰减 10 倍需 11.2 万步。
4. **校验器没有退出码 = 假绿灯** → PPTX 校验器曾无论多少缺陷都退出 0（ERR-18）。**校验器的价值是退出码，不是 stdout。**
5. **人手传参数必然传错** → 边距传错产出 194 条假溢出并覆盖证据文件（ERR-20）。能用机制消除的，别靠纪律。
6. **教材交叉引用会失同步** → EXP-03 换解法后只改了 K01-04，忘了 K01-02 里 5 处旧值（ERR-13）。所以有了 `check_consistency.py`。
7. **Markdown 正则把文件名里的 `*` 当斜体** → `fig-k0102-*` 被吃掉一半导致 PDF 构建崩。先把 code span 抽成占位符再处理强调（ERR-09）。
8. **PPTX 纵向预算是英寸，别再乘一次 0.6** → 单位混用导致压缩系数反过来放大到 1.21（ERR-10）。
9. **依赖图字段名是 `prereq`**，不是 `prerequisites`/`deps`。查错字段会误判「无前置」。
10. **对比两条路线前先隔离变量** → 泄漏实验里两条路线训练数据量不同（18 vs 14），导致「4 阶真实最优」的错误结论（ERR-14）。

完整列表与根因见 `ERROR_LIBRARY.md`（20 条，全部 FIXED 或有明确状态）。

---

## 9. 下一步（P0，按依赖顺序）

1. **K03-02《列表、字典与循环》** — K03-01 的直接后续。EXP-04 的成绩统计已实测 `for` 累加（总分 411、平均 82.2），可直接做教材案例。
2. **K02-01/02 计算机基础** — 依赖图上 K03-01 的前置是 K02-02（文件、路径与命令行），目前仍是 `DRAFTED`，属真实断层。
3. **K01-01 人工智能是什么** — 整条链路的概念起点，目前仍是 `DRAFTED`。
4. **向量与矩阵（K04-01）、概率统计** — 用户明确点出的教学断层项，排在 Python 基础之后。

详细 DoD 见 `NEXT_TASKS.md`。

---

## 10. 三条不可越过的红线

1. **不在 C 盘建项目文件**（D 盘 ACL 拒绝写入，用 E/F）。
2. **不虚构数据**：实验没跑就标 `UNTESTED`；截图/日志/论文引用一律真实。
3. **不美化验收**：不要删 `HUMAN_UNTESTED` / `UNVERIFIED` 标记来让报告好看。

---

## 附：这份仓库恢复方式

本地副本已按要求清理。需要时：

```bash
git clone https://github.com/cvcingcvc-code/AI-Learning-Lab-.git
cd AI-Learning-Lab-
python -m venv venv && venv/Scripts/python -m pip install -r requirements.txt
python scripts/gate.py   # 应 18/18 通过
```

`requirements.txt` 已锁定实测版本号。若门禁因字体路径失败，见 §3 的说明。

`main` 分支即完整交付，无未推送内容。

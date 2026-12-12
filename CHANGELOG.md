# CHANGELOG

本项目遵循「可追溯」原则：每次变更记录**改了什么、为什么改、怎么验证**。

---

## [0.2.0] — 2026-12-12

交接前的代码审计。这一轮没有新增课程，只做**降低接手门槛**和**修掉会撒谎的门禁**。

### 新增

- `HANDOFF.md` —— 接手必读：现状、五分钟上手、文档权威顺序、已知限制、踩坑 Top10
- `requirements.txt` —— 锁定实测版本，接手不用猜版本
- `scripts/gate.py` —— **唯一门禁入口**，边距由文件名推导

### 修复（审计发现，均记入 ERROR_LIBRARY）

- **ERR-2026-12-12-18**：`check_pptx_layout.py` 无论多少缺陷都退出 0 → 改为缺陷数 > 0 退出 1。
  此前"全绿"结论依赖人肉看输出，无人值守时会放行有溢出的课件。
- **ERR-2026-12-12-19**：`preflight_check.py` 只打印 `ALL MATCH`，无退出码 → 断链/敏感信息/数字不符均改为硬失败。
- **ERR-2026-12-12-20**：PDF 边距靠人传参，误传 18mm 给手机版产出 194 条假溢出并覆盖证据 JSON
  → 恢复被污染证据；新增 `gate.py` 从文件名推导边距，不给人传参机会。

### 文档

- `NEXT_TASKS.md`：已完成的两课移入存档，P0 改为 K03-02 / K02-01-02 / K01-01
- `AGENTS.md` §6.3：门禁改为 `gate.py`，并写明"校验器必须用退出码表达结论"
- `README.md`：顶部指向 `HANDOFF.md`
- `CHANGELOG.md`：修正版本段倒序错乱（原为 0.1.0 → 0.1.2 → 0.1.1）

### 验证

- `python scripts/gate.py` → **18/18 PASS，退出码 0**
- 门禁自证：先在代码注释里引用未定义的 ERR-18/19/20，门禁立即报"悬空引用"并退出 1；补齐后转绿

---

## [0.1.2] — 2026-12-12

补齐 Python 基础教学断层，并修正实验注册表的历史失同步。

### 新增

#### 课程内容
- **K03-01《第一行 Python：变量、类型与表达式》** → `PUBLISHED`（EVAL 93/100）
  - `textbooks/K03-01-first-python.md`（13 节，零基础编程起点）
  - `textbooks/K03-01-B5.pdf`（16 页）/ `-mobile.pdf`（21 页）
  - `slides/K03-01.pptx`（21 页）
  - `curriculum/_lessons/K03-01.json`

#### 实验
- **EXP-04 Python 基础程序** → `VERIFIED`
  - 24/24 可失败断言，覆盖变量/类型/运算符/浮点精度/真值测试/BMI 边界/循环
  - BMI 阈值来自 WS/T 428-2013 官方标准并用 2024 版释义交叉验证
  - 重跑核心字段逐位一致

#### 图解与工具
- `fig-k0301-bmi-flow`、`fig-k0301-types`（各 SVG+PNG）
- `check_consistency.py` 新增 K03-01 的 12 个溯源锚点

### 修正
- `EXPERIMENT_REGISTRY.json` 硬件基线 GPU 显存 4GB → 6144 MiB（uint32 溢出旧值）
- 实验编号失同步：补登 EXP-02/EXP-03/EXP-04 真实记录，planned 顺延
- EXP-01 脚本与结果文件里的 GPU 描述 4GB → 6GB
- 审查发现并修正 3 处缺陷，记入 ERR-2026-12-12-15/16/17

### 验证
- 4 课 PPTX 几何校验 0 缺陷；8 份 PDF 布局全 PASS
- `check_consistency.py` PASS，自检 3/3，锚点注入测试精准抓错
- 进度由 `progress.py` 唯一计算：56 知识点 / 4 发布 / 4 初稿 / 48 未开始

---

## [0.1.1] — 2026-12-12

补齐 K01-02 / K01-04 闭环与科学审查报告。

- **K01-02《模型、参数与损失》** → `PUBLISHED`（EVAL 93/100）
- **K01-04《训练/验证/测试与过拟合》** → `PUBLISHED`（EVAL 94/100）
- EXP-02 损失函数敏感性、EXP-03 过拟合与数据泄漏 → `VERIFIED`
- 流水线：`lib_theme.py`、`build_lesson.py`、`progress.py`、`check_consistency.py`
- 统一进度计算源，消除 55/56/46/47 统计冲突
- GPU 显存 4GB → 6GB（uint32 溢出），全库错误编号统一

---

## [0.1.0] — 2026-12-12

首个可验证、可交付、可复现的学习闭环。

### 新增

#### 课程内容
- **K01-03《梯度下降：机器是怎么「学会」的》** → `PUBLISHED`
  - `textbooks/K01-03-gradient-descent.md` 教材正文（13 节，含 6 道练习与参考答案）
  - `textbooks/K01-03-gradient-descent-B5.pdf` B5 系统阅读版，17 页
  - `textbooks/K01-03-gradient-descent-mobile.pdf` A5 手机版，21 页
  - `slides/K01-03-gradient-descent.pptx` 33 页可编辑课件

#### 实验
- **EXP-01 手动实现梯度下降** → `VERIFIED`
  - `experiments/exp-01-gradient-descent/run_experiment.py` 可执行脚本
  - `results/metrics.json` 全部数值结果
  - `results/history_lr.json` 7 档学习率轨迹
  - `README.md` 环境、复现步骤、失败记录

#### 图解
- 4 张原创图解，每张含 SVG（矢量）与 PNG（200dpi）：
  - `fig1-landscape` 下山类比与迭代轨迹
  - `fig2-learning-rate` 三种学习率的命运
  - `fig3-standardization` 条件数可视化
  - `fig4-training-loop` 五步训练循环

#### 知识体系
- `knowledge-graph/KNOWLEDGE_MAP.json` 24 个一级模块、55 个知识点、完整前置依赖
- `RESEARCH_INDEX.md` 研究来源索引（8 个已读 + 30+ 已登记）
- `LEARNING_STATE.json` 区分 AI 进度与用户进度

#### 工程与治理
- `AGENTS.md` 后续 Agent 操作契约（14 节）
- `ERROR_LIBRARY.md` 5 条真实错误记录
- `RSI_LOG.md` 首轮自我改进记录
- `EXPERIMENT_REGISTRY.json` 实验登记表
- `NEXT_TASKS.md` 下一轮任务清单
- `scripts/check_pdf_layout.py` PDF 版面校验器
- `scripts/check_pptx_layout.py` PPTX 版面校验器

### 修正

| 编号 | 问题 | 修正 | 验证 |
|---|---|---|---|
| ERR-01 | 「参数不可辨识」误写为「梯度恒为 0」 | 重推公式并重写 | 双起点同损失不同参数实证 |
| ERR-02 | 空输入静默返回 NaN | 加显式 `ValueError` | `edge_cases.empty_dataset.raised == true` |
| ERR-03 | PDF 文字溢出 6.3pt / 9.4pt | Frame 收窄 6pt | 逐字符坐标检测 → 0 溢出 |
| ERR-04 | 校验器误判页眉页脚 | 引入正文区判定 | 合成缺陷测试 2/2 命中，无误报 |
| ERR-05 | 中文引号致 SyntaxError | 源码改用「」 | 重新执行通过 |

### 关键发现

**学习率临界点的理论值与实测值独立吻合。**

- 实测：临界区间 (1e-4, 2e-4)
- 理论：`lr < 2/λmax ≈ 2/12000 ≈ 1.67e-4`
- 结论：临界点不是代码 bug 造成的假象

这是本项目目前**最强的科学证据**，因为它来自两个独立方向。

### 已知限制（不隐瞒）

- `HUMAN_UNTESTED`：未做真人试读
- PPT/PDF 未经真实渲染目视确认（环境无 PowerPoint/LibreOffice/WPS）
- 审查为同 Agent 角色切换，非独立第三方
- 55 个知识点中仅 1 个 `PUBLISHED`，46 个 `NOT_STARTED`

### 环境

- 工作区：`F:\AI-Learning-Lab-workspace`（F 盘 57G 可用）
- Python 3.13.14 / NumPy 2.5.5 / python-pptx 1.0.2 / reportlab 5.1.3 / matplotlib 3.11.2
- CPU only（GTX 1660 Ti 未在本轮使用）

---

## 版本号规则

- `0.x.y` — 课程生产阶段（当前）
- `1.0.0` — 24 个模块全部 `PUBLISHED` 且通过阶段 3 验收
- `2.0.0` — 进入案例研究阶段（阶段 4+）

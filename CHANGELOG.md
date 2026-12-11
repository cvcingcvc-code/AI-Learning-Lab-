# CHANGELOG

本项目遵循「可追溯」原则：每次变更记录**改了什么、为什么改、怎么验证**。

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

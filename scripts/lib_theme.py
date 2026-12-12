"""
AI-Learning-Lab 统一视觉主题
============================
所有产物（PPTX / PDF / 图解）的唯一视觉定义来源。
改这里 = 改全部课程的视觉，避免每节课各写一套色值。

设计意图（对应 AGENTS.md §6）：
  浅色米白背景 / 深灰与深蓝正文 / 低饱和蓝绿强调 / 大量留白 / 无装饰性科技感
"""

from __future__ import annotations

# ---------------- 色板（hex 字符串，供 matplotlib / pptx / reportlab 共用）----------------
PAPER = "#FAF8F5"        # 米白背景
INK = "#2B2B33"          # 深灰正文
INK_SOFT = "#4A4A55"     # 次级正文
BLUE = "#1F3A5F"         # 深蓝标题
TEAL = "#4A8B87"         # 低饱和蓝绿强调
TEAL_L = "#D7E6E3"       # 淡蓝绿填充
TEAL_XL = "#EAF2F1"      # 极淡蓝绿
GREY = "#8A8A94"         # 辅助信息
GREY_L = "#EDEBE7"       # 分隔/网格
RULE = "#DEDBD6"         # 细线
WARN = "#B5654A"         # 错误/警告（低饱和砖红，非鲜红）
WHITE = "#FFFFFF"

# ---------------- 字体 ----------------
FONT_CN = "Microsoft YaHei"
FONT_CN_BOLD_FILE = "C:/Windows/Fonts/msyhbd.ttc"
FONT_CN_FILE = "C:/Windows/Fonts/msyh.ttc"
FONT_MONO = "Courier"

# ---------------- 版面 ----------------
SLIDE_W_IN = 13.333
SLIDE_H_IN = 7.5
MARGIN_IN = 0.85

B5 = "B5"
A5 = "A5"
PDF_MARGIN_MM = {B5: 18, A5: 13}

# ---------------- 语义色（按用途，不按颜色）----------------
LEVEL_COLOR = {
    "L0": TEAL,
    "L1": TEAL,
    "L2": BLUE,
    "L3": BLUE,
    "L4": BLUE,
}


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

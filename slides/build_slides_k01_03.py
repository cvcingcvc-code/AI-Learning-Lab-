"""
生成 K01-03 教学课件 PPTX
设计原则：一页一个核心概念，不堆字；浅色米白底 / 深蓝标题 / 蓝绿强调
"""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FIG = ROOT / "diagrams"
OUT = HERE / "K01-03-gradient-descent.pptx"

# 统一视觉
PAPER = RGBColor(0xFA, 0xF8, 0xF5)
INK = RGBColor(0x2B, 0x2B, 0x33)
BLUE = RGBColor(0x1F, 0x3A, 0x5F)
TEAL = RGBColor(0x4A, 0x8B, 0x87)
TEAL_L = RGBColor(0xD7, 0xE6, 0xE3)
GREY = RGBColor(0x8A, 0x8A, 0x94)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

FONT = "Microsoft YaHei"

W, H = Inches(13.333), Inches(7.5)


def new_deck():
    prs = Presentation()
    prs.slide_width = W
    prs.slide_height = H
    return prs


def blank(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, W, H)
    bg.fill.solid();
    bg.fill.fore_color.rgb = PAPER
    bg.line.fill.background()
    bg.shadow.inherit = False
    return s


def text(s, txt, left, top, width, height, size=18, color=INK,
         bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.35):
    tb = s.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = 0; tf.margin_right = 0
    tf.margin_top = 0; tf.margin_bottom = 0
    lines = txt.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        r = p.add_run()
        r.text = line
        r.font.size = Pt(size)
        r.font.color.rgb = color
        r.font.bold = bold
        r.font.name = FONT
    return tb


def accent_bar(s, top=Inches(0.55)):
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.85), top,
                             Inches(0.55), Inches(0.06))
    bar.fill.solid(); bar.fill.fore_color.rgb = TEAL
    bar.line.fill.background(); bar.shadow.inherit = False


def title_slide(prs, title, sub, kicker=None):
    s = blank(prs)
    accent_bar(s, Inches(2.35))
    if kicker:
        text(s, kicker, Inches(0.85), Inches(2.55), Inches(9), Inches(0.4),
             size=13, color=TEAL, bold=True)
        ty = Inches(2.95)
    else:
        ty = Inches(2.7)
    text(s, title, Inches(0.85), ty, Inches(11.2), Inches(1.5),
         size=44, color=BLUE, bold=True)
    text(s, sub, Inches(0.85), ty + Inches(1.35), Inches(10.5), Inches(1.0),
         size=17, color=GREY, spacing=1.5)


def section(prs, num, title, sub=""):
    s = blank(prs)
    text(s, num, Inches(0.85), Inches(2.5), Inches(2), Inches(1.0),
         size=60, color=TEAL_L, bold=True)
    text(s, title, Inches(0.85), Inches(3.35), Inches(11), Inches(1.0),
         size=36, color=BLUE, bold=True)
    if sub:
        text(s, sub, Inches(0.9), Inches(4.4), Inches(10.5), Inches(0.8),
             size=16, color=GREY)


def content_slide(prs, title, bullets, note=None, top=Inches(1.5)):
    s = blank(prs)
    accent_bar(s)
    text(s, title, Inches(0.85), Inches(0.78), Inches(11.5), Inches(0.7),
         size=27, color=BLUE, bold=True)
    y = top
    for b in bullets:
        if isinstance(b, tuple):
            main, sub = b
            text(s, main, Inches(0.95), y, Inches(11.4), Inches(0.45),
                 size=19, color=INK, bold=True)
            y += Inches(0.5)
            text(s, sub, Inches(1.35), y, Inches(10.9), Inches(0.5),
                 size=15, color=GREY, spacing=1.4)
            y += Inches(0.72)
        else:
            text(s, "· " + b, Inches(0.95), y, Inches(11.4), Inches(0.45),
                 size=19, color=INK)
            y += Inches(0.62)
    if note:
        box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.9),
                                 Inches(6.25), Inches(11.5), Inches(0.8))
        box.fill.solid(); box.fill.fore_color.rgb = TEAL_L
        box.line.fill.background(); box.shadow.inherit = False
        box.adjustments[0] = 0.08
        text(s, note, Inches(1.15), Inches(6.42), Inches(11.0), Inches(0.5),
             size=14, color=BLUE, bold=True)
    return s


def figure_slide(prs, title, img, caption, img_w=None):
    s = blank(prs)
    accent_bar(s)
    text(s, title, Inches(0.85), Inches(0.78), Inches(11.5), Inches(0.7),
         size=27, color=BLUE, bold=True)
    if not Path(img).exists():
        text(s, f"[缺图] {img}", Inches(1), Inches(3), Inches(10), Inches(1),
             size=16, color=RGBColor(0xC0, 0x56, 0x3F))
        return s
    iw = Inches(img_w) if img_w else Inches(11.4)
    from PIL import Image
    with Image.open(img) as im:
        ratio = im.height / im.width
    ih = Emu(int(iw * ratio))
    max_h = Inches(4.55)
    if ih > max_h:
        ih = max_h
        iw = Emu(int(ih / ratio))
    left = Emu(int((W - iw) / 2))
    s.shapes.add_picture(str(img), left, Inches(1.68), width=iw, height=ih)
    text(s, caption, Inches(0.95), Inches(6.62), Inches(11.4), Inches(0.6),
         size=14, color=GREY, spacing=1.3)
    return s


def big_number_slide(prs, items, headline):
    """一页展示几个关键真实数字"""
    s = blank(prs)
    accent_bar(s)
    text(s, headline, Inches(0.85), Inches(0.78), Inches(11.5), Inches(0.7),
         size=27, color=BLUE, bold=True)
    n = len(items)
    gap = Inches(0.35)
    total = Inches(11.5)
    cw = Emu(int((total - gap * (n - 1)) / n))
    for i, (num, label, sub) in enumerate(items):
        x = Emu(int(Inches(0.9) + i * (cw + gap)))
        card = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, Inches(2.05),
                                  cw, Inches(2.5))
        card.fill.solid(); card.fill.fore_color.rgb = WHITE
        card.line.color.rgb = RGBColor(0xE2, 0xDF, 0xDA)
        card.line.width = Pt(1)
        card.shadow.inherit = False
        card.adjustments[0] = 0.06
        text(s, num, x + Inches(0.28), Inches(2.32), Emu(int(cw - Inches(0.56))),
             Inches(0.85), size=34, color=TEAL, bold=True)
        text(s, label, x + Inches(0.28), Inches(3.2), Emu(int(cw - Inches(0.56))),
             Inches(0.45), size=15, color=INK, bold=True)
        text(s, sub, x + Inches(0.28), Inches(3.68), Emu(int(cw - Inches(0.56))),
             Inches(0.7), size=12, color=GREY, spacing=1.35)
    return s


def build():
    prs = new_deck()

    # 1 封面
    title_slide(prs,
                "梯度下降：机器是怎么「学会」的",
                "零基础也能看懂 AI 训练的第一性原理\n模块 M01 · 课程 K01-03 · L0 → L2",
                kicker="AI-Learning-Lab")

    # 2 一句话
    s = blank(prs)
    accent_bar(s, Inches(2.1))
    text(s, "如果只能记住一句话", Inches(0.85), Inches(2.35), Inches(9),
         Inches(0.5), size=15, color=TEAL, bold=True)
    text(s, "沿着损失下降最快的方向，\n一小步一小步地挪。",
         Inches(0.85), Inches(2.8), Inches(11.5), Inches(2.0),
         size=40, color=BLUE, bold=True, spacing=1.45)
    text(s, "它不需要聪明，只需要能算出坡度 —— 这正是机器能做的事。",
         Inches(0.88), Inches(4.85), Inches(11), Inches(0.6),
         size=17, color=GREY)

    # 3 章节
    section(prs, "01", "从猜房价开始", "一个普通人能立刻上手的具体问题")

    # 4 问题
    content_slide(prs, "手上有 60 套成交的房子，怎么估第 61 套？",
                  [("面积 30.7 ㎡ → 38.0 万元", "面积 55.2 ㎡ → 58.9 万元"),
                   ("面积 88.4 ㎡ → 87.3 万元", "面积 117.8 ㎡ → 112.1 万元"),
                   ("如果来一套 75 ㎡ 呢？", "人靠感觉，机器必须靠计算")],
                  note="把「估计」变成一个数学任务：找一个公式，让已知 60 套的预测尽量接近真实。")

    # 5 模型
    s = blank(prs)
    accent_bar(s)
    text(s, "最简单的公式：一条直线", Inches(0.85), Inches(0.78), Inches(11),
         Inches(0.7), size=27, color=BLUE, bold=True)
    box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.6),
                             Inches(2.0), Inches(10.1), Inches(1.5))
    box.fill.solid(); box.fill.fore_color.rgb = WHITE
    box.line.color.rgb = TEAL; box.line.width = Pt(1.8)
    box.shadow.inherit = False
    text(s, "预测价  =  w × 面积  +  b", Inches(1.9), Inches(2.42), Inches(9.5),
         Inches(0.8), size=32, color=BLUE, bold=True, align=PP_ALIGN.CENTER)
    text(s, "w  = 权重 weight →「每平米值多少万」",
         Inches(1.0), Inches(4.0), Inches(11), Inches(0.5), size=19, color=INK)
    text(s, "b  = 偏置 bias →「基础价」",
         Inches(1.0), Inches(4.62), Inches(11), Inches(0.5), size=19, color=INK)
    text(s, "w 和 b 就是「参数」，是机器唯一要学的东西。",
         Inches(1.0), Inches(5.4), Inches(11), Inches(0.5), size=19,
         color=TEAL, bold=True)
    text(s, "参数（parameter）：模型内部可以调整的数字，决定了模型的行为。",
         Inches(1.0), Inches(5.95), Inches(11), Inches(0.4), size=13, color=GREY)

    # 6 穷举行不通
    big_number_slide(prs, [
        ("60 万", "本问题的穷举量", "2 个参数，还能勉强算"),
        ("几千亿", "GPT 类模型的参数数", "穷举组合是天文数字"),
        ("不可能", "穷举的结论", "宇宙寿命也不够"),
    ], "为什么不能「试遍所有可能」")

    # 7 换思路
    s = blank(prs)
    accent_bar(s)
    text(s, "换一个思路", Inches(0.85), Inches(0.78), Inches(11), Inches(0.7),
         size=27, color=BLUE, bold=True)
    text(s, "不找「最好的」，只找「更好的」，然后重复。",
         Inches(0.85), Inches(2.1), Inches(11.5), Inches(0.9),
         size=30, color=BLUE, bold=True)
    text(s, "从随便一个猜测出发\n每次改一点点，让结果变好一点点\n改几千次",
         Inches(0.9), Inches(3.3), Inches(11), Inches(2.2),
         size=20, color=INK, spacing=1.75)
    text(s, "这就是梯度下降（Gradient Descent）",
         Inches(0.9), Inches(5.6), Inches(11), Inches(0.6),
         size=22, color=TEAL, bold=True)

    # 8 类比
    section(prs, "02", "大雾天怎么下山", "生活化类比：坡度、步长、谷底")

    # 9 类比图
    figure_slide(prs, "你在雾里，只能感受脚下的坡度",
                 FIG / "fig1-landscape.png",
                 "每个点是一次迭代。看不见整座山，只靠「当前脚下的坡度」一步步挪向谷底。",
                 img_w=10.6)

    # 10 类比对照
    s = blank(prs)
    accent_bar(s)
    text(s, "这个类比能一路用到深度学习", Inches(0.85), Inches(0.78),
         Inches(11), Inches(0.7), size=27, color=BLUE, bold=True)
    rows = [("你站的位置", "当前的参数 w, b"),
            ("海拔高度", "损失 loss（猜错的程度）"),
            ("脚下的坡度方向", "梯度 dL/dw, dL/db"),
            ("一步迈多远", "学习率 learning rate"),
            ("走到谷底", "收敛 converged")]
    y = Inches(1.95)
    for left_t, right_t in rows:
        text(s, left_t, Inches(1.0), y, Inches(4.6), Inches(0.5),
             size=19, color=INK)
        arrow = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(5.55),
                                   Emu(int(y + Inches(0.1))), Inches(0.5),
                                   Inches(0.24))
        arrow.fill.solid(); arrow.fill.fore_color.rgb = TEAL_L
        arrow.line.fill.background(); arrow.shadow.inherit = False
        text(s, right_t, Inches(6.35), y, Inches(6.0), Inches(0.5),
             size=19, color=BLUE, bold=True)
        y += Inches(0.85)

    # 11 原理
    section(prs, "03", "把「坡度」写成一个数", "损失函数、梯度、更新规则")

    # 12 损失
    s = blank(prs)
    accent_bar(s)
    text(s, "先要能衡量「错得多厉害」", Inches(0.85), Inches(0.78), Inches(11),
         Inches(0.7), size=27, color=BLUE, bold=True)
    text(s, "均方误差  MSE", Inches(0.9), Inches(1.9), Inches(6), Inches(0.5),
         size=20, color=TEAL, bold=True)
    box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.3),
                             Inches(2.5), Inches(10.5), Inches(0.95))
    box.fill.solid(); box.fill.fore_color.rgb = WHITE
    box.line.color.rgb = RGBColor(0xE2, 0xDF, 0xDA); box.line.width = Pt(1)
    box.shadow.inherit = False
    text(s, "loss = (1/n) × Σ (预测价 − 真实价)²", Inches(1.6), Inches(2.72),
         Inches(10), Inches(0.6), size=24, color=BLUE, bold=True,
         align=PP_ALIGN.CENTER)
    text(s, "为什么平方？", Inches(0.9), Inches(3.85), Inches(6), Inches(0.5),
         size=18, color=TEAL, bold=True)
    text(s, "① 正负误差不会互相抵消\n     猜高 10 万 + 猜低 10 万 ≠ 完美\n\n"
            "② 大错惩罚更重\n     错 2 倍，惩罚 4 倍",
         Inches(1.1), Inches(4.35), Inches(11), Inches(2.0),
         size=17, color=INK, spacing=1.5)

    # 13 梯度
    s = blank(prs)
    accent_bar(s)
    text(s, "梯度：坡度就是一个导数", Inches(0.85), Inches(0.78), Inches(11),
         Inches(0.7), size=27, color=BLUE, bold=True)
    box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.4),
                             Inches(1.95), Inches(10.5), Inches(1.05))
    box.fill.solid(); box.fill.fore_color.rgb = WHITE
    box.line.color.rgb = RGBColor(0xE2, 0xDF, 0xDA); box.line.width = Pt(1)
    box.shadow.inherit = False
    text(s, "dL/dw = (2/n) × Σ (预测价 − 真实价) × 面积",
         Inches(1.7), Inches(2.2), Inches(10), Inches(0.6), size=22,
         color=BLUE, bold=True, align=PP_ALIGN.CENTER)
    text(s, "不用背。它只回答一个问题：", Inches(1.0), Inches(3.35),
         Inches(10), Inches(0.5), size=18, color=INK)
    text(s, "「如果我把 w 调大一点点，loss 会变多少」",
         Inches(1.0), Inches(3.85), Inches(11), Inches(0.6),
         size=23, color=TEAL, bold=True)
    text(s, "dL/dw > 0  →  w 变大 loss 也变大  →  应该减小 w\n"
            "dL/dw < 0  →  w 变大 loss 变小  →  应该增大 w\n"
            "两种情况合起来 = 朝梯度的反方向走",
         Inches(1.1), Inches(4.75), Inches(11), Inches(1.6),
         size=17, color=INK, spacing=1.75)

    # 14 更新规则
    s = blank(prs)
    accent_bar(s)
    text(s, "更新规则：只有两行", Inches(0.85), Inches(0.78), Inches(11),
         Inches(0.7), size=27, color=BLUE, bold=True)
    box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.9),
                             Inches(2.0), Inches(9.5), Inches(1.7))
    box.fill.solid(); box.fill.fore_color.rgb = TEAL_L
    box.line.fill.background(); box.shadow.inherit = False
    text(s, "w  ←  w − lr × dL/dw\nb  ←  b − lr × dL/db",
         Inches(2.2), Inches(2.3), Inches(9), Inches(1.2), size=28,
         color=BLUE, bold=True, spacing=1.6)
    text(s, "那个减号 = 反方向", Inches(1.0), Inches(4.15), Inches(5.5),
         Inches(0.5), size=19, color=TEAL, bold=True)
    text(s, "lr = 学习率 = 一步迈多远", Inches(1.0), Inches(4.75), Inches(8),
         Inches(0.5), size=19, color=TEAL, bold=True)
    text(s, "这两个字是整套方法里唯一需要「调」的东西。",
         Inches(1.0), Inches(5.6), Inches(11), Inches(0.5),
         size=17, color=GREY)

    # 15 边界提示
    s = blank(prs)
    accent_bar(s, Inches(2.0))
    text(s, "一个重要但常被跳过的边界", Inches(0.85), Inches(2.25), Inches(11),
         Inches(0.5), size=15, color=TEAL, bold=True)
    text(s, "负梯度只保证「局部」最快。",
         Inches(0.85), Inches(2.75), Inches(11.5), Inches(0.9),
         size=34, color=BLUE, bold=True)
    text(s, "三米之内最陡的下坡，不等于通往山谷的全局最优路径。\n"
            "这正是深度学习最核心的困难之一 —— 后面会反复回到这一点。",
         Inches(0.88), Inches(3.9), Inches(11), Inches(1.4),
         size=18, color=INK, spacing=1.7)

    # 16 实验
    section(prs, "04", "亲手跑一遍", "全部数字来自本机真实运行，不是估算")

    # 17 环境
    content_slide(prs, "实验环境（真实记录）",
                  [("Windows 11 · Python 3.13.14 · NumPy 2.5.5", ""),
                   ("Intel Core i7-9750H @ 2.60GHz", "6 物理核 / 12 逻辑核 · 7.8 GB 内存"),
                   ("仅使用 CPU", "本机有 GTX 1660 Ti (4GB)，但数据太小，GPU 传输开销反而更大"),
                   ("60 条房价数据", "真实规律 y = 0.85x + 12，叠加噪声 σ=2.5")],
                  note="工程纪律：性能数据必须记录真实硬件与测试条件，否则不可信。")

    # 18 主实验
    big_number_slide(prs, [
        ("99.77%", "损失下降幅度", "6355.05 → 14.74\n4000 步"),
        ("0.9743", "学到的 w", "闭式解 0.8486\n已很接近"),
        ("10.71", "b 的偏差", "闭式解 11.59\n差得很远"),
    ], "跑通了，但有个奇怪的地方")

    # 19 为什么
    s = blank(prs)
    accent_bar(s)
    text(s, "为什么 w 学好了，b 却差这么远？", Inches(0.85), Inches(0.78),
         Inches(11.5), Inches(0.7), size=27, color=BLUE, bold=True)
    text(s, "算一下损失地形的「形状」—— Hessian 条件数", Inches(0.9),
         Inches(1.75), Inches(11), Inches(0.5), size=18, color=INK)
    b1 = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.95),
                            Inches(2.38), Inches(5.4), Inches(1.35))
    b1.fill.solid(); b1.fill.fore_color.rgb = WHITE
    b1.line.color.rgb = RGBColor(0xE2, 0xDF, 0xDA); b1.line.width = Pt(1)
    b1.shadow.inherit = False
    text(s, "未标准化\n66,698.4", Inches(1.2), Inches(2.6), Inches(4.9),
         Inches(1.0), size=26, color=RGBColor(0xC0, 0x56, 0x3F), bold=True)
    b2 = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.95),
                            Inches(2.38), Inches(5.4), Inches(1.35))
    b2.fill.solid(); b2.fill.fore_color.rgb = WHITE
    b2.line.color.rgb = RGBColor(0xE2, 0xDF, 0xDA); b2.line.width = Pt(1)
    b2.shadow.inherit = False
    text(s, "标准化后\n1.0000", Inches(7.2), Inches(2.6), Inches(4.9),
         Inches(1.0), size=26, color=TEAL, bold=True)
    text(s, "条件数衡量地形有多扭曲。66,698 意味着它像一条又长又窄的峡谷：",
         Inches(0.95), Inches(3.95), Inches(11.3), Inches(0.5),
         size=17, color=INK)
    text(s, "沿 w 方向极平缓（走不动）+ 沿 b 方向极陡峭（易冲过头）\n"
            "两个参数被绑在同一个步长上，谁都走不舒服。",
         Inches(0.98), Inches(4.55), Inches(11.2), Inches(1.0),
         size=17, color=INK, spacing=1.6)

    # 20 标准化对照
    big_number_slide(prs, [
        ("4000 步", "未标准化", "loss 14.74\n距正确答案 10.71"),
        ("1000 步", "标准化后", "loss 3.50\n距正确答案 0.0000"),
        ("1/4", "所需步数", "结果还更准"),
    ], "把特征标准化，等于把峡谷改成碗")

    # 21 学习率
    figure_slide(prs, "学习率：同一个山坡，三种命运",
                 FIG / "fig2-learning-rate.png",
                 "左：太小，爬了 80 步还在半山腰。中：合适，约 20 步接近谷底。右：太大，第 3 步冲出画面。")

    # 22 临界点
    s = blank(prs)
    accent_bar(s)
    text(s, "临界点窄得让人意外", Inches(0.85), Inches(0.78), Inches(11),
         Inches(0.7), size=27, color=BLUE, bold=True)
    rows = [("1e-06", "loss 16.82", "几乎没动", GREY),
            ("1e-04", "loss 16.44", "稳定下降", TEAL),
            ("2e-04", "第 21 步发散", "已越界", RGBColor(0xC0, 0x56, 0x3F)),
            ("1e-02", "第 3 步发散", "崩得更快", RGBColor(0xC0, 0x56, 0x3F))]
    y = Inches(1.85)
    text(s, "学习率", Inches(1.05), Inches(1.6), Inches(3), Inches(0.4),
         size=13, color=GREY, bold=True)
    text(s, "结果", Inches(3.6), Inches(1.6), Inches(3), Inches(0.4),
         size=13, color=GREY, bold=True)
    text(s, "含义", Inches(6.6), Inches(1.6), Inches(4), Inches(0.4),
         size=13, color=GREY, bold=True)
    for lr, res, meaning, col in rows:
        text(s, lr, Inches(1.05), y, Inches(2.5), Inches(0.5), size=20,
             color=BLUE, bold=True)
        text(s, res, Inches(3.6), y, Inches(3), Inches(0.5), size=19, color=col)
        text(s, meaning, Inches(6.6), y, Inches(5), Inches(0.5), size=17,
             color=GREY)
        y += Inches(0.82)
    text(s, "真实临界点落在 1e-4 与 2e-4 之间。",
         Inches(1.05), Inches(5.3), Inches(11), Inches(0.5),
         size=20, color=TEAL, bold=True)
    text(s, "越小越稳但越慢，越大越快但会炸 —— 这就是调参的核心矛盾。",
         Inches(1.05), Inches(5.9), Inches(11), Inches(0.5),
         size=16, color=GREY)

    # 23 标准化图解
    figure_slide(prs, "条件数可视化：从裂缝到圆",
                 FIG / "fig3-standardization.png",
                 "左：未标准化的等高线细长得像一道裂缝。右：标准化后接近正圆，所有方向都能用同一步长。")

    # 24 流程图
    figure_slide(prs, "整个训练的循环，五步", FIG / "fig4-training-loop.png",
                 "后面所有模型 —— 神经网络、Transformer、大语言模型 —— 都是这五步，只是第 ① 步的公式变复杂了。",
                 img_w=11.8)

    # 25 错误
    section(prs, "05", "五个必须知道的坑", "知道什么时候不管用，才是真的懂了")

    # 26 错误1
    content_slide(prs, "坑 1：以为负梯度一定通向全局最优",
                  [("不成立", "负梯度只保证局部最陡"),
                   ("凸问题只有一个坑，所以能到全局最优", "本课的线性回归属于这种情况"),
                   ("神经网络不凸，会卡在离你最近的坑里", "这是深度学习的核心困难之一")],
                  note="在小王这个房价问题里能收敛到全局最优，是「凸」带来的运气，不是梯度下降的普遍性质。")

    # 27 错误2
    s = blank(prs)
    accent_bar(s)
    text(s, "坑 2：以为「损失降为 0」就是成功", Inches(0.85), Inches(0.78),
         Inches(11.5), Inches(0.7), size=27, color=BLUE, bold=True)
    text(s, "真实边界测试：输入全是同一个常数（面积都是 5 ㎡）",
         Inches(0.95), Inches(1.72), Inches(11.3), Inches(0.5),
         size=17, color=INK)
    b1 = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.95),
                            Inches(2.35), Inches(5.4), Inches(1.2))
    b1.fill.solid(); b1.fill.fore_color.rgb = WHITE
    b1.line.color.rgb = RGBColor(0xE2, 0xDF, 0xDA); b1.line.width = Pt(1)
    b1.shadow.inherit = False
    text(s, "起点 A → w = 1.346, b = 0.269\n损失 = 0.000000",
         Inches(1.18), Inches(2.58), Inches(5), Inches(0.9), size=15,
         color=INK, spacing=1.5)
    b2 = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.95),
                            Inches(2.35), Inches(5.4), Inches(1.2))
    b2.fill.solid(); b2.fill.fore_color.rgb = WHITE
    b2.line.color.rgb = RGBColor(0xE2, 0xDF, 0xDA); b2.line.width = Pt(1)
    b2.shadow.inherit = False
    text(s, "起点 B → w = 100.0, b = −493.0\n损失 = 0.000000",
         Inches(7.18), Inches(2.58), Inches(5), Inches(0.9), size=15,
         color=INK, spacing=1.5)
    text(s, "两个完全不同的答案，同样「完美」。",
         Inches(0.98), Inches(3.85), Inches(11), Inches(0.6),
         size=24, color=RGBColor(0xC0, 0x56, 0x3F), bold=True)
    text(s, "这叫参数不可辨识（unidentifiable）：存在无穷多组参数给出同样的预测。\n"
            "损失为 0 只说明「在当前数据上没错」，不说明「学到了正确规律」。\n"
            "所以必须有验证集和测试集。",
         Inches(1.0), Inches(4.5), Inches(11.2), Inches(1.5),
         size=16, color=INK, spacing=1.7)
    text(s, "※ 我在初稿里把这个现象误写成「w 的梯度恒为 0」，实际梯度不为零。已修正。",
         Inches(1.0), Inches(6.5), Inches(11.4), Inches(0.4), size=12,
         color=GREY)

    # 28 错误3-5
    content_slide(prs, "坑 3 · 4 · 5",
                  [("以为标准化永远有用", "它只在特征之间存在尺度差异时才有显著收益；且不改变问题的凸性"),
                   ("对坏输入沉默失败", "初稿代码在空输入时只发警告、返回 NaN 却「跑完」；修正后显式报错"),
                   ("混淆「AI 训练」与 RSI", "本项目 RSI 指课程与实验流程迭代，不是模型权重重训")],
                  note="沉默的失败比报错更危险 —— 因为你不会发现它。")

    # 29 练习
    section(prs, "06", "练习与边界", "含参考答案，在教材正文第 8 节")

    # 30 最有价值的一题
    s = blank(prs)
    accent_bar(s)
    text(s, "最能串起全课的一道题", Inches(0.85), Inches(0.78), Inches(11),
         Inches(0.7), size=27, color=BLUE, bold=True)
    text(s, "对最简单的损失 L = w²，一次更新后：",
         Inches(1.0), Inches(1.85), Inches(11), Inches(0.5), size=18, color=INK)
    box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.5),
                             Inches(2.4), Inches(9.5), Inches(0.8))
    box.fill.solid(); box.fill.fore_color.rgb = TEAL_L
    box.line.fill.background(); box.shadow.inherit = False
    text(s, "w_new = w − lr·2w = w(1 − 2·lr)", Inches(1.8), Inches(2.58),
         Inches(8.8), Inches(0.5), size=24, color=BLUE, bold=True,
         align=PP_ALIGN.CENTER)
    text(s, "要让 w 不发散，需要 |1 − 2·lr| < 1，即  0 < lr < 1。",
         Inches(1.0), Inches(3.55), Inches(11.2), Inches(0.6),
         size=21, color=TEAL, bold=True)
    text(s, "但房价问题里 x 的量级是 30–120，Hessian 中会出现 x²（量级 10000），\n"
            "临界学习率被压到 1e-4 量级。\n\n"
            "这正好解释了为什么未标准化时窗口这么窄 —— 数据尺度直接缩放进了临界值公式。",
         Inches(1.02), Inches(4.35), Inches(11.2), Inches(2.0),
         size=17, color=INK, spacing=1.65)

    # 31 能力
    content_slide(prs, "学完这个，你能判断什么",
                  [("看懂「AI 为什么会一本正经胡说」的起点", "模型不是在找真理，是在最小化你给的那个数字"),
                   ("理解为什么调参经常失败", "因为在跟条件数和学习率窗口搏斗"),
                   ("判断一个训练结果是否可信", "损失低 ≠ 学会了，要看验证集"),
                   ("读懂后续所有训练代码", "神经网络、Transformer 的循环结构和这里完全一样")])

    # 32 下一步
    s = blank(prs)
    accent_bar(s)
    text(s, "接下来往哪走", Inches(0.85), Inches(0.78), Inches(11),
         Inches(0.7), size=27, color=BLUE, bold=True)
    nxt = [("K01-04  过拟合与数据划分", "学会判断模型是真会了还是背下来了"),
           ("K07-01  线性回归的闭式解", "理解为什么有些问题根本不需要迭代"),
           ("SGD  随机梯度下降", "数据量大到一次算不完时怎么办"),
           ("K08-02  反向传播", "多层网络里梯度怎么一层层算出来")]
    y = Inches(2.05)
    for i, (t, d) in enumerate(nxt, 1):
        text(s, f"0{i}", Inches(0.95), y, Inches(0.8), Inches(0.5),
             size=20, color=TEAL_L, bold=True)
        text(s, t, Inches(1.75), y, Inches(10), Inches(0.5), size=20,
             color=BLUE, bold=True)
        text(s, d, Inches(1.78), y + Inches(0.42), Inches(10), Inches(0.5),
             size=15, color=GREY)
        y += Inches(1.05)

    # 33 收尾
    title_slide(prs,
                "梯度下降不是终点，\n而是一切训练的起点。",
                "本教材所有数字来自 experiments/exp-01-gradient-descent 的真实运行\n"
                "复现命令：python run_experiment.py",
                kicker="K01-03 · PUBLISHED")

    prs.save(OUT)
    print(f"[ok] saved {OUT}  ({OUT.stat().st_size/1024:.0f} KB, {len(prs.slides.__iter__.__self__._sldIdLst)} slides)")


if __name__ == "__main__":
    build()

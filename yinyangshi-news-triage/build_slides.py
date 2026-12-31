# -*- coding: utf-8 -*-
"""生成 12/31 课堂汇报演示文稿 PPTX"""
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

BASE = Path(r"D:\大数据与人工智能\big-data-and-ai\yinyangshi-news-triage")
OUT = BASE / "12月31日汇报演示文稿.pptx"
SHOTS = BASE / "data" / "盲测原始凭证"

NAVY = RGBColor(0x0F, 0x3D, 0x5E)
BLUE = RGBColor(0x1D, 0x6F, 0xA5)
DARK = RGBColor(0x1F, 0x29, 0x37)
GRAY = RGBColor(0x4B, 0x55, 0x63)
LIGHT = RGBColor(0xF1, 0xF5, 0xF9)
RED = RGBColor(0xB9, 0x1C, 0x1C)
GREEN = RGBColor(0x15, 0x80, 0x3D)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Microsoft YaHei"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
SW, SH = prs.slide_width, prs.slide_height
BLANK = prs.slide_layouts[6]

def add_slide():
    return prs.slides.add_slide(BLANK)

def rect(s, x, y, w, h, color, line=None):
    from pptx.enum.shapes import MSO_SHAPE
    sh = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
    sh.fill.solid(); sh.fill.fore_color.rgb = color
    if line is None: sh.line.fill.background()
    else: sh.line.color.rgb = line
    sh.shadow.inherit = False
    return sh

def txt(s, x, y, w, h, text, size=16, bold=False, color=DARK, align=PP_ALIGN.LEFT,
        anchor=MSO_ANCHOR.TOP, line_spacing=1.25):
    tb = s.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame; tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = Pt(2); tf.margin_right = Pt(2)
    tf.margin_top = Pt(1); tf.margin_bottom = Pt(1)
    for i, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = line; p.alignment = align
        p.line_spacing = line_spacing
        for r in p.runs:
            r.font.name = FONT; r.font.size = Pt(size)
            r.font.bold = bold; r.font.color.rgb = color
    return tb

def header(s, title, idx=None):
    rect(s, 0, 0, SW, Inches(0.95), NAVY)
    txt(s, Inches(0.55), Inches(0.14), Inches(11.2), Inches(0.7), title, 24, True, WHITE, anchor=MSO_ANCHOR.MIDDLE)
    if idx:
        txt(s, Inches(11.85), Inches(0.2), Inches(1.05), Inches(0.5), idx, 12, True, RGBColor(0xC9,0xDD,0xEC), PP_ALIGN.RIGHT)
    rect(s, 0, Inches(7.2), SW, Inches(0.3), LIGHT)
    txt(s, Inches(0.55), Inches(7.18), Inches(9.5), Inches(0.32),
        "《阴阳师》选题助手 · 网易游戏新媒体剪辑实习生（广州）· 12/31 课堂汇报", 8, False, GRAY, anchor=MSO_ANCHOR.MIDDLE)

def bullets(s, x, y, w, h, items, size=14, gap=6):
    tb = s.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame; tf.word_wrap = True
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        if isinstance(it, tuple):
            head, body = it
            r = p.add_run(); r.text = "▪ " + head
            r.font.name=FONT; r.font.size=Pt(size); r.font.bold=True; r.font.color.rgb=NAVY
            r2 = p.add_run(); r2.text = body
            r2.font.name=FONT; r2.font.size=Pt(size); r2.font.color.rgb=DARK
        else:
            r = p.add_run(); r.text = "▪ " + it
            r.font.name=FONT; r.font.size=Pt(size); r.font.color.rgb=DARK
        p.line_spacing = 1.25; p.space_after = Pt(gap)
    return tb

def table(s, x, y, w, h, data, colw=None, fontsize=12):
    rows, cols = len(data), len(data[0])
    gt = s.shapes.add_table(rows, cols, x, y, w, h).table
    if colw:
        for j, cw in enumerate(colw): gt.columns[j].width = cw
    for i, row in enumerate(data):
        for j, val in enumerate(row):
            c = gt.cell(i, j)
            c.text = str(val)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            c.margin_left = Pt(5); c.margin_right = Pt(5)
            for p in c.text_frame.paragraphs:
                p.alignment = PP_ALIGN.CENTER if j > 0 else PP_ALIGN.LEFT
                for r in p.runs:
                    r.font.name = FONT; r.font.size = Pt(fontsize)
                    r.font.bold = (i == 0)
                    r.font.color.rgb = WHITE if i == 0 else DARK
            c.fill.solid()
            c.fill.fore_color.rgb = NAVY if i == 0 else (WHITE if i % 2 else LIGHT)
    return gt

# ===== 1 封面 =====
s = add_slide()
rect(s, 0, 0, SW, SH, NAVY)
rect(s, 0, Inches(2.5), SW, Inches(0.08), RGBColor(0x38,0x9D,0xD6))
txt(s, Inches(0.9), Inches(1.35), Inches(11.5), Inches(1.0),
    "网易游戏剪辑实习生·阴阳师选题助手", 34, True, WHITE)
txt(s, Inches(0.9), Inches(2.75), Inches(11.5), Inches(0.8),
    "对标岗位：网易游戏新媒体剪辑实习生（广州）｜基于 156 条 1:1 平衡真实 B 站视频（底表 391 条）", 18, False, RGBColor(0xC9,0xDD,0xEC))
txt(s, Inches(0.9), Inches(4.1), Inches(11.5), Inches(1.6),
    "《大数据与人工智能》分类器建模与评测 · 12/31 课堂汇报\n单人独立完成　|　2026-12-30", 15, False, RGBColor(0xE2,0xEE,0xF7), line_spacing=1.6)
txt(s, Inches(0.9), Inches(5.75), Inches(11.5), Inches(0.6),
    "可交互在线演示（扫码/点开即用）：https://pengyiling07.github.io/big-data-and-ai/", 14, True, RGBColor(0x9A,0xD8,0xFF))

# ===== 2 一句话结论 =====
s = add_slide(); header(s, "一句话结论与岗位对齐", "01")
rect(s, Inches(0.55), Inches(1.3), Inches(12.2), Inches(1.25), LIGHT)
txt(s, Inches(0.8), Inches(1.45), Inches(11.7), Inches(1.0),
    "输入一个尚未发布的《阴阳师》视频选题，基于 156 条 1:1 平衡真实视频（78 爆 + 78 非）\n的点赞/评论/收藏，输出它成为爆款的概率（示例：77.9%）—— 供剪辑实习生初筛选题，最终由编辑人工拍板。",
    15.5, True, NAVY, anchor=MSO_ANCHOR.MIDDLE)
bullets(s, Inches(0.6), Inches(2.85), Inches(12.1), Inches(4.1), [
    ("对标岗位：", "网易游戏新媒体剪辑实习生（广州），核心职责为短视频脚本与创意视频策划；收窄到《阴阳师》单一游戏。"),
    ("分析单元：", "一行 = 1 条真实 B 站《阴阳师》视频（选题潜力初筛类）；建模主表 156 条 = 78 爆 + 78 非（1:1 平衡，种子 20261231，取自 391 条底表）。"),
    ("最终效果（一句话）：", "锁死测试 31 条：Macro-F1 0.483（最笨基线 0.326）、Precision 53.8%、Recall 87.5%、AUC 0.458；留一法 Acc 53.2% / AUC 0.659 —— 用作初筛，不单独决策。"),
    ("为什么不用大模型猜：", "概率必须来自真实互动数据的统计分类，而不是模型主观编造；老师明确要求「基于已有真实数据」。"),
    ("产物形态：", "分类器 + 在线互动网页（扫码即用）+ 可复现评测脚本，不是 agent。"),
], 14)

# ===== 3 数据卡与零泄漏 =====
s = add_slide(); header(s, "数据卡与零目标泄漏（现场抽问①）", "02")
table(s, Inches(0.55), Inches(1.25), Inches(12.2), Inches(3.6), [
    ["项", "口径", "获取时间点 / 说明"],
    ["样本", "156 条 1:1 平衡（78 爆 + 78 非，种子 20261231）；取自底表 391 条（官号 100 + 玩家自制 291）", "合规公开接口采集、脱敏；采集截止 2026-12-30"],
    ["标签 y", "绝对口径：表内「爆款标签」= 原 391 条热度分序前 20%（78 爆，基线 50%）；相对口径：同账号历史中位数倍率≥2.0（75 条子集）", "点赞+评论+收藏归一化；仅用于打标与核验"],
    ["特征 X", "标题/简介 2~3 字 n-gram、发布时段、内容形式、账号此前历史热度", "全部发布前可得，预测那一刻真的拿得到"],
    ["禁用", "播放/点赞/评论/收藏/投币/分享均不入 X", "发布后才产生，入模即目标泄漏"],
    ["切分", "分层切分 train 94 / valid 31 / test_locked 31（锁死 31 条，正例 16）；5 折 GroupKFold(按账号)", "种子 20261231；旧 391 底表时间切分 274/117（--legacy 复现）"],
], [Inches(1.3), Inches(6.2), Inches(4.7)], 11.5)
rect(s, Inches(0.55), Inches(5.15), Inches(12.2), Inches(1.75), LIGHT)
txt(s, Inches(0.8), Inches(5.3), Inches(11.7), Inches(1.5),
    "抽问①预案：指着 DATA_CARD 任一 X 特征列，都能回答「它在视频发布前就已确定」。\n"
    "例：标题是发布时拟定的；账号此前历史热度只取早于当前条目的作品；发布时段由排期决定。\n"
    "而点赞/评论/收藏是发布后累积的结果，只用来算热度分序打 y，绝不作输入。", 13, False, NAVY, line_spacing=1.45)

# ===== 4 三档阶梯 =====
s = add_slide(); header(s, "三档阶梯对照与混淆矩阵（锁死测试集）", "03")
txt(s, Inches(0.55), Inches(1.15), Inches(12), Inches(0.4),
    "绝对口径(156条)｜表内分层切分：训练 125 / 锁死测试 31（正例 16）｜阈值 t=0.50｜种子 20261231", 12, True, BLUE)
table(s, Inches(0.55), Inches(1.65), Inches(12.2), Inches(2.3), [
    ["档位", "Precision", "Recall", "Macro-F1", "AUC", "TP/FP/FN/TN"],
    ["档1 最笨基线(多数类)", "0.0%", "0.0%", "0.326", "0.500", "0/0/16/15"],
    ["档2 仅上下文", "0.0%", "0.0%", "0.326", "0.485", "0/0/16/15"],
    ["档3 上下文+文本", "53.8%(14/26)", "87.5%(14/16)", "0.483", "0.458", "14/12/2/3"],
], [Inches(3.4), Inches(2.0), Inches(2.0), Inches(1.5), Inches(1.3), Inches(2.0)], 11.5)
bullets(s, Inches(0.6), Inches(4.2), Inches(12.1), Inches(2.9), [
    ("文本真实增益 +0.157：", "Macro-F1 从 0.326 提升到 0.483；5 折 GroupKFold 0.342±0.068；留一法(156 条)准确率 53.2% / AUC 0.659。"),
    ("诚实注：", "锁死测试仅 31 条（正例 16），单次切分波动大——档3 AUC 0.458 低于 0.5，与留一法 0.659 的差距如实报告。"),
    ("相对口径：", "75 条子集（正例 14，测试仅 13 条/正例 2）样本过小不作结论；旧 391 口径 AUC 0.434 的负结果留档。"),
    ("阈值取舍：", "t=0.50 锁定保 Recall 87.5%(只漏 2 条真爆款，代价 12 条误报)；t=0.60 Macro-F1 0.497 略高但漏报升到 5 条。"),
], 13)

# ===== 5 在线演示（分类器网页，动图演示运行效果） =====
s = add_slide(); header(s, "可交互演示：分类器网页（扫码即用）", "04")
GIF = BASE / "在线演示运行效果.gif"
QR = BASE / "在线演示二维码.png"
gw = Inches(5.5); gh = int(gw * 629 / 620)
rect(s, Inches(0.45), Inches(1.05), gw + Inches(0.14), gh + Inches(0.14), RGBColor(0xD8,0xE0,0xE8))
s.shapes.add_picture(str(GIF), Inches(0.52), Inches(1.12), width=gw, height=gh)
# 右侧二维码与链接
rect(s, Inches(6.45), Inches(1.25), Inches(2.02), Inches(2.02), WHITE, RGBColor(0xC9,0xD5,0xE0))
s.shapes.add_picture(str(QR), Inches(6.53), Inches(1.33), width=Inches(1.86), height=Inches(1.86))
txt(s, Inches(8.65), Inches(1.26), Inches(4.1), Inches(0.32), "扫码即开 · 手机电脑都能用", 11.5, True, NAVY)
txt(s, Inches(8.65), Inches(1.6), Inches(4.1), Inches(0.8),
    "https://pengyiling07.github.io/\nbig-data-and-ai/", 11, True, BLUE, line_spacing=1.15)
txt(s, Inches(8.65), Inches(2.5), Inches(4.1), Inches(0.9),
    "永久链接（GitHub Pages 托管），不依赖任何短链服务或临时沙箱，不会过期；二维码同时印在报告封面与仓库 网址与出处清单。", 9.5, False, GRAY, line_spacing=1.25)
bullets(s, Inches(6.45), Inches(3.55), Inches(6.4), Inches(2.9), [
    ("放映即自动播放：", "左侧动图由真实运行录制——依次点示例 1 / 2 / 6，概率 77.9% → 50.0% → 87.2%；下一页是静态对照与词条依据。"),
    ("能做什么：", "输入一个还没发布的新选题 / 脚本想法，实时输出它成为爆款的概率，并列出命中的可追溯词条与最相似的真实历史视频。"),
    ("口径一致：", "线上页面与 run_eval.py 用同一套 156 条 1:1 平衡真实视频拟合权重（种子 20261231）；输入只在浏览器本地计算，不上传任何文字。"),
], 11.5, gap=8)
txt(s, Inches(6.45), Inches(6.45), Inches(6.4), Inches(0.55),
    "页面源码在仓库 gh-pages 分支；离线单文件 HTML 同存 yinyangshi-news-triage/，断网也能演示。", 10, False, GRAY)

# ===== 6 实际运行效果对照 =====
s = add_slide(); header(s, "实际运行效果：换个选题，概率从 77.9% 到 48.4%", "05")
for k, (fn, cap) in enumerate([
    ("运行效果_示例1_77.9.png", "示例 1：新式神CG混剪，请知名声优配音 → 77.9%（可能性：高）"),
    ("运行效果_示例3_48.4.png", "示例 3：做个阴阳师电竞比赛解说视频 → 48.4%（可能性：低）"),
]):
    iw = Inches(3.55); ih = int(iw * 993 / 978)
    x = Inches(0.45) + k * (iw + Inches(0.18))
    rect(s, x - Inches(0.06), Inches(1.12), iw + Inches(0.12), ih + Inches(0.12), RGBColor(0xD8,0xE0,0xE8))
    s.shapes.add_picture(str(BASE / fn), x, Inches(1.18), width=iw, height=ih)
    txt(s, x, Inches(1.18) + ih + Inches(0.06), iw, Inches(0.5), cap, 9.5, True, NAVY, line_spacing=1.15)
bullets(s, Inches(7.85), Inches(1.2), Inches(5.0), Inches(4.2), [
    ("同一套权重：", "只改输入文字，不动任何参数；全样本基线 50.0%（156 条中 78 条爆款）。"),
    ("77.9% 怎么来的：", "命中推高词条——「神cg」真实 15 条/爆款 14 条=93.3%、「式神c」12/11=91.7%、「神c」19/16=84.2%、「cg」40/30=75.0%、「配音」5/4=80.0%、「式神」58/34=58.6%。"),
    ("48.4% 怎么来的：", "只命中 1 条拉低词条「视频」——真实 30 条、爆款 14 条 = 46.7%，把概率压到基线以下。"),
    ("可核查：", "每条词条都写明真实条数与爆款数；页面底部可展开最相似真实视频回 B 站核对。"),
], 11, gap=8)
rect(s, Inches(0.45), Inches(5.72), Inches(12.4), Inches(0.82), LIGHT)
txt(s, Inches(0.7), Inches(5.8), Inches(11.9), Inches(0.68),
    "现场演示路径：扫码打开 → 输入任意选题 → 点「预测成为爆款的概率」；结果在浏览器本地算出（不联网、不上传）；同一页还可切换到「数据看板」「方法与合规」两栏。", 11.5, True, NAVY, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.2)

# ===== 7 分组审计 =====
s = add_slide(); header(s, "分组误差审计与边界清单", "06")
table(s, Inches(0.55), Inches(1.25), Inches(12.2), Inches(1.9), [
    ["口径", "子群体", "样本数", "误报率 FP", "漏报率 FN", "Macro-F1"],
    ["绝对(156)", "官方号 UP_c1f978", "13", "100.0%(7/7)", "0.0%(0/6)", "0.316"],
    ["绝对(156)", "其他账号(玩家/同人)", "18", "62.5%(5/8)", "20.0%(2/10)", "0.579"],
], [Inches(1.0), Inches(3.4), Inches(1.2), Inches(2.4), Inches(2.4), Inches(1.8)], 11.5)
bullets(s, Inches(0.6), Inches(3.4), Inches(12.1), Inches(3.7), [
    ("系统性偏差：", "官方号常规 CG/式神鉴赏标题命中高频通用词，7/7 全误报（与旧 391 口径 20/20 一致），必须编辑人工把关。"),
    ("均衡重采的动因：", "官号从旧版 45% 压到 25.6%、补入 171 条同人二创/玩家自制，避免单一账号支配指标。"),
    ("没采到的混杂因素：", "投流预算、封面点击率、热点撞车、视频时长/完播率、剪辑节奏、BGM、评论区舆情。"),
    ("平台采样偏差：", "仅 B 站单一平台、删帖/限流/扑街帖难采全的幸存者偏差。"),
    ("人工把关底线：", "新闻公共价值、事实可得性（不把投诉当已证实事实）、伦理底线、是否立项跟进。"),
], 13)

# ===== 7 数据测验表 =====
s = add_slide(); header(s, "数据测验表：考卷 → 我的两轮答案 → AI 作答 → 独立判卷", "07")
table(s, Inches(0.55), Inches(1.2), Inches(6.9), Inches(1.65), [
    ["答案方（1:1 新 20 题，真值 10 爆 / 10 非）", "判「爆」", "对真值正确"],
    ["我的第1轮（纯人工盲判，密封）", "13/20", "45.0% (9/20)"],
    ["我的第2轮（看模型分数后重判）", "15/20", "55.0% (11/20)"],
    ["AI 作答（分类器只读考卷，t=0.50）", "15/20", "65.0% (13/20)"],
], [Inches(3.7), Inches(1.3), Inches(1.9)], 11)
bullets(s, Inches(0.6), Inches(3.05), Inches(6.85), Inches(4.2), [
    ("① 我出答案（两轮）：", "第1轮 17:15–17:25 纯人工盲判（未看模型分数）；第2轮 17:33–17:44 看模型分数重判；4 张带时间戳截图"),
    ("② AI 独立作答：", "只读 01 考卷（题面无答案）→ 03_AI作答（156 条平衡版分类器，阈值 0.50，不读我的答案）"),
    ("③ 另一个程序判卷：", "05_判卷程序.py → 06 逐条表 / 07 汇总 / 08 报告"),
    ("改判 4 条：", "M05 0→1 改错、M07 1→0 改对、M11 0→1 改对、M14 0→1 改对（改对 3 / 改错 1）"),
    ("一致率：", "以第1轮为准则 AI 一致 70.0%（κ=0.294）；以第2轮为准则 90.0%（κ=0.733）"),
    ("分类器未改动：", "爆款概率分类器.py（156 条 1:1 平衡版，阈值 0.50）；误报 6 / 漏报 1（M13）"),
], 10.5, gap=5)
rect(s, Inches(7.65), Inches(1.2), Inches(5.1), Inches(5.55), LIGHT)
txt(s, Inches(7.85), Inches(1.3), Inches(4.7), Inches(0.35), "数据测验表 / 目录（可直接复算）", 12, True, NAVY)
files = [
    "00_说明.md",
    "01_考卷_给AI作答.csv",
    "02_我的答案_密封.csv",
    "03_AI作答_分类器.csv",
    "04_AI答题程序.py",
    "05_判卷程序.py",
    "06_逐条判卷表.csv",
    "07_最终准确率汇总.csv",
    "08_测验报告.txt",
    "09_导入考卷与我的答案.py",
    "数据测验表_最终结果.docx",
]
txt(s, Inches(7.9), Inches(1.72), Inches(4.65), Inches(2.9), "\n".join(files), 9.6, False, DARK, line_spacing=1.3)
txt(s, Inches(7.9), Inches(4.6), Inches(4.65), Inches(1.5),
    "复现：\npython 数据测验表/09_导入考卷与我的答案.py\npython 数据测验表/04_AI答题程序.py\npython 数据测验表/05_判卷程序.py\npython build_test_docx.py", 8.6, False, BLUE, line_spacing=1.3)
txt(s, Inches(7.9), Inches(5.9), Inches(4.65), Inches(0.8),
    "「另一个程序」= 05_判卷程序.py：不调用分类器、不改数据，只把 我的两轮答案 / AI 作答 / 真值 三方比对。", 8.6, False, GRAY, line_spacing=1.2)

# ===== 8 现场抽问预案 =====
s = add_slide(); header(s, "现场抽问三类问题 · 应答预案", "08")
bullets(s, Inches(0.6), Inches(1.35), Inches(12.1), Inches(5.7), [
    ("① 指 DATA_CARD 任一特征列：预测那一刻真的拿得到吗？",
     "\n　　→ 标题/简介、发布时段、内容形式、账号此前历史热度均在发布前已确定；点赞/评论/收藏只算 y，不入 X。"),
    ("② 指 1 个误报或漏报：模型当时为什么判错？怎么定位？",
     "\n　　→ 误报例 BV-0090（官方号白藏主 CG，0.8054）：标题含「式神/CG」高频词，历史基线高但未超阈值，属官方号系统性误报。\n"
     "　　　漏报例 BV-0016「【阴阳师手书|修帝】卜祝之舞」（0.3959）：手书/二创新账号无历史可比、上下文缺失，文本命中不足；用 run_eval.py 的 15 条错因归类表定位。"),
    ("③ 指某人名下 1 条 PR / 提交：为什么这么改、相比初版否定了什么？",
     "\n　　→ 单人组：说明重采 PR 把官号从 45% 压到 25.6%、补 171 条同人二创；否定了「只抓官号、绝对播放量前 20% 打标」的初版。\n"
     "　　　因为官方号 100% 误报支配了全局指标，且跨账号打标会混淆「谁是大号」。"),
], 14, gap=10)

# ===== 9 复现与提交 =====
s = add_slide(); header(s, "一键复现与提交清单", "09")
rect(s, Inches(0.55), Inches(1.25), Inches(12.2), Inches(0.8), LIGHT)
txt(s, Inches(0.8), Inches(1.35), Inches(11.7), Inches(0.6),
    "一键复现：python run_eval.py（零第三方依赖，种子 20261231）—— 复算出三档阶梯、混淆矩阵、分组审计与 15 条错因", 14, True, NAVY, anchor=MSO_ANCHOR.MIDDLE)
bullets(s, Inches(0.6), Inches(2.35), Inches(12.1), Inches(4.6), [
    ("仓库：", "PengYiLing07/big-data-and-ai（分支 main）；含源码、DATA_CARD.md、MODEL_CARD.md、README.md、脱敏分析表与结果表。"),
    ("在线演示：", "https://pengyiling07.github.io/big-data-and-ai/（GitHub Pages 永久链接，扫码即用；离线单文件 HTML 同存仓库）。"),
    ("评测与审计报告：", "评测与审计报告.pdf（5 页：阶梯对照、混淆矩阵、分组审计、数据测验表与两轮 4 张时间戳凭证、最终结论）。"),
    ("数据测验表：", "数据测验表/（01 考卷 → 02 我的两轮答案 → 03 AI 作答 → 05 判卷程序 → 06/07/08 结果 + 09 导入 + 结果 docx）+ 数据表/盲测卷_20条_1比1_两轮.xlsx 与 4 张时间戳截图（数据表/盲测原始凭证_20261231/）。"),
    ("提交包：", "学习通上传 组号_项目简称_分类器建模与评测.zip，文本框填报仓库链接与答辩后修订 PR 链接。"),
    ("时间节点：", "12/31 08:40–10:20 榆中校区校园实践 2 汇报；2027/1/1 18:00 前合入终版并关闭提交。"),
], 13.5)

# ===== 10 最终结论：分类器最终效果 =====
s = add_slide(); header(s, "最终结论：这个分类器的最终效果", "10")
rect(s, Inches(0.55), Inches(1.15), Inches(12.2), Inches(0.72), LIGHT)
txt(s, Inches(0.75), Inches(1.22), Inches(11.85), Inches(0.6),
    "一句话：156 条 1:1 平衡主表训练、锁定 t=0.50，31 条锁死测试 Macro-F1 0.483（最笨基线 0.326）、"
    "Recall 87.5%、Precision 53.8%、AUC 0.458 —— 真爆款基本捞得回，但误报多、排序弱，只能当初筛提醒。",
    12.5, True, NAVY, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.2)
table(s, Inches(0.55), Inches(2.05), Inches(6.15), Inches(2.55), [
    ["指标（锁死测试 31 条，正例 16）", "最笨基线", "最终方案 t=0.50"],
    ["Precision", "0.0%", "53.8% (14/26)"],
    ["Recall", "0.0%", "87.5% (14/16)"],
    ["Macro-F1", "0.326", "0.483"],
    ["Accuracy", "48.4%", "54.8%"],
    ["AUC", "0.500", "0.458"],
    ["TP/FP/FN/TN", "0/0/16/15", "14/12/2/3"],
], [Inches(2.85), Inches(1.55), Inches(1.75)], 10.5)
bullets(s, Inches(6.95), Inches(2.05), Inches(5.85), Inches(4.85), [
    ("能用（初筛）：", "16 条真爆款只漏 2 条；数据测验表 20 题 65.0%，高于本人第1轮 45.0% 与第2轮 55.0%。"),
    ("不能用（单独拍板）：", "报警 26 条里 12 条是误报（白做脚本）；锁死测试 AUC 0.458<0.5（留一法 0.659）；官方号 CG 7/7 全误报。"),
    ("其他口径：", "留一法 156 条 Acc 53.2% / P 52.1% / R 80.8% / F1 63.3% / AUC 0.659；GroupKFold 0.342±0.068。"),
    ("与旧 391 口径：", "Acc 47.1%→53.2% 系基率 19.9%→50% 所致、不可直接比；AUC 0.743→0.659 略降，如实报告。"),
    ("落点：", "机器初筛 + 编辑在报警里筛误报后拍板；官方号 CG 强制人工复核。"),
], 11.5, gap=8)
txt(s, Inches(0.55), Inches(4.85), Inches(6.15), Inches(2.0),
    "口径一致：本页数字与 评测与审计报告.pdf 第 5 页「六、最终结论」、MODEL_CARD.md、data/评测结果_*.csv 完全相同；\n"
    "可一键复算：python run_eval.py（锁死测试 31 条）｜ python 爆款概率分类器.py --eval（留一法 156 条）。",
    10.5, False, GRAY, line_spacing=1.35)

prs.save(str(OUT))
print("已生成", OUT.name, OUT.stat().st_size, "字节，共", len(prs.slides), "页")

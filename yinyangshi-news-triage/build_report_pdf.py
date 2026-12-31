# -*- coding: utf-8 -*-
"""生成《评测与审计报告》PDF（重证据轻篇幅，汇集阶梯对照/混淆矩阵/分组审计/数据测验表凭证/边界清单）"""
import os
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                                Image, PageBreak, KeepTogether)
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from PIL import Image as PILImage

BASE = Path(r"D:\大数据与人工智能\big-data-and-ai\yinyangshi-news-triage")
OUT = BASE / "评测与审计报告.pdf"
SHOTS = BASE / "data" / "盲测原始凭证"

pdfmetrics.registerFont(TTFont("MSYH", "C:/Windows/Fonts/msyh.ttc", subfontIndex=0))
pdfmetrics.registerFont(TTFont("MSYHBD", "C:/Windows/Fonts/msyhbd.ttc", subfontIndex=0))
F = "MSYH"
FB = "MSYHBD"

def st(name, size, bold=False, leading=None, align=TA_LEFT, color=colors.HexColor("#1f2937"), space=0):
    return ParagraphStyle(name, fontName=FB if bold else F, fontSize=size,
                          leading=leading or size * 1.45, alignment=align,
                          textColor=color, spaceAfter=space, wordWrap="CJK")

H1 = st("h1", 15, True, color=colors.HexColor("#0f3d5e"), space=4)
H2 = st("h2", 11.5, True, color=colors.HexColor("#0f3d5e"), space=3)
BODY = st("body", 9.3, leading=14, space=2)
SMALL = st("small", 8.2, leading=11.2, color=colors.HexColor("#4b5563"), space=1)
TITLE = st("title", 20, True, align=TA_CENTER, color=colors.HexColor("#0f3d5e"), space=6)
SUB = st("sub", 10, align=TA_CENTER, color=colors.HexColor("#4b5563"), space=4)

def tbl(data, colw, header=True, fontsize=8.2):
    t = Table(data, colWidths=colw, repeatRows=1 if header else 0)
    style = [
        ("FONTNAME", (0,0), (-1,-1), F),
        ("FONTSIZE", (0,0), (-1,-1), fontsize),
        ("GRID", (0,0), (-1,-1), 0.4, colors.HexColor("#cbd5e1")),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING", (0,0), (-1,-1), 2),
        ("BOTTOMPADDING", (0,0), (-1,-1), 2),
        ("LEFTPADDING", (0,0), (-1,-1), 4),
        ("RIGHTPADDING", (0,0), (-1,-1), 4),
        ("ROWBACKGROUNDS", (0,1 if header else 0), (-1,-1), [colors.white, colors.HexColor("#f8fafc")]),
    ]
    if header:
        style += [("BACKGROUND", (0,0), (-1,0), colors.HexColor("#0f3d5e")),
                  ("TEXTCOLOR", (0,0), (-1,0), colors.white),
                  ("FONTNAME", (0,0), (-1,0), FB)]
    t.setStyle(TableStyle(style))
    return t

S = []
W = A4[0] - 36*mm

# ===== 封面 =====
S += [Spacer(1, 2*mm), Paragraph("《大数据与人工智能》分类器建模与评测", TITLE),
      Paragraph("评测与审计报告", st("t2", 16, True, align=TA_CENTER, color=colors.HexColor("#0f3d5e"), space=4)),
      Paragraph("项目：网易游戏剪辑实习生·阴阳师选题助手　|　对标岗位：网易游戏新媒体剪辑实习生（广州）", SUB),
      Paragraph("单人独立完成　|　1:1 平衡建模 156 条（底表 391 条）　|　2026-12-31 课堂汇报版", SUB),
      Spacer(1, 3*mm)]
COV = st("cov", 7.4, leading=9.2)
S += [tbl([
    [Paragraph("分析单元", COV), Paragraph("一行 = 1 条真实 B 站《阴阳师》视频（选题潜力初筛类）", COV)],
    [Paragraph("样本与来源", COV), Paragraph("底表 391 条（官号 100 / 玩家自制 291，账号 198 个）；B 站公开接口合规采集、脱敏", COV)],
    [Paragraph("建模主表（12-31）", COV), Paragraph("156 条 = 78 爆 + 78 非（1:1 平衡，种子 20261231）；分层切分 train 94 / validation 31 / test_locked 31；阈值 0.50、基线 50%；留一法 准确率 53.2% / 精确率 52.1% / 召回率 80.8% / F1 63.3% / AUC 0.659", COV)],
    [Paragraph("标签 y", COV), Paragraph("绝对：156 平衡表「爆款标签」= 原 391 条热度分序前 20% 的 78 条（基线 50%）；相对：同账号历史中位数倍率 ≥2.0（75 条子集 / 14 正例，样本小仅参考）", COV)],
    [Paragraph("特征 X（零泄漏）", COV), Paragraph("仅发布前可得：标题/简介 2~3 字 n-gram、发布时段、内容形式、账号此前历史热度；点赞/评论/收藏只用于打标与核验，禁入 X", COV)],
    [Paragraph("切分与锁死", COV), Paragraph("156 平衡主表：分层切分 train 94 / validation 31 / test_locked 31（开发 125 / 锁死测试 31，正例 16），种子 20261231；底表 391 条历史口径：时间切分 274/117（正例 36），种子 20261227", COV)],
], [32*mm, W-32*mm], header=False, fontsize=7.4)]

QR = BASE / "在线演示二维码.png"
if QR.exists():
    demo = Table([[Image(str(QR), 21*mm, 21*mm),
                   Paragraph("<b>可交互在线演示（永久链接，扫码即用）</b><br/>"
                             "<font color='#1d6fa5'><b>https://pengyiling07.github.io/big-data-and-ai/</b></font><br/>"
                             "GitHub Pages 静态托管，不依赖短链或临时沙箱；输入一个还没发布的新选题，实时输出它成为爆款的概率"
                             "（156 条 1:1 平衡真实 B 站视频训练，阈值 0.50）。", SMALL)]],
                 colWidths=[25*mm, W-25*mm])
    demo.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"MIDDLE"),("BOX",(0,0),(-1,-1),0.5,colors.HexColor("#cbd5e1")),
                              ("BACKGROUND",(0,0),(-1,-1),colors.HexColor("#f8fafc")),
                              ("LEFTPADDING",(0,0),(-1,-1),4),("RIGHTPADDING",(0,0),(-1,-1),4),
                              ("TOPPADDING",(0,0),(-1,-1),3),("BOTTOMPADDING",(0,0),(-1,-1),3)]))
    S += [Spacer(1, 1.5*mm), demo]

S += [Spacer(1, 1.5*mm), Paragraph("一、三档阶梯对照与混淆矩阵（156 条 1:1 平衡主表，锁死测试 31 条，阈值 t=0.50）", H1)]
S += [Paragraph("绝对口径（156 条平衡主表，锁死测试 31 条 / 正例 16 条，种子 20261231）：", H2)]
S += [tbl([
    ["档位", "Precision", "Recall", "Macro-F1", "Accuracy", "AUC", "TP/FP/FN/TN"],
    ["档1 最笨基线（多数类）", "0.0%", "0.0%", "0.326", "48.4%", "0.500", "0/0/16/15"],
    ["档2 仅上下文", "0.0%", "0.0%", "0.326", "48.4%", "0.485", "0/0/16/15"],
    ["档3 上下文+文本", "53.8% (14/26)", "87.5% (14/16)", "0.483", "54.8%", "0.458", "14/12/2/3"],
], [46*mm, 24*mm, 26*mm, 17*mm, 17*mm, 14*mm, W-144*mm], fontsize=7.9)]
S += [Paragraph("文本真实增益 +0.157（Macro-F1 0.326→0.483）；5 折 GroupKFold（按账号）档3 Macro-F1 = 0.342 ± 0.068；"
                "留一法（156 条全量）准确率 53.2% / 精确率 52.1% / 召回率 80.8% / F1 63.3% / AUC 0.659。"
                "锁死测试仅 31 条（正例 16），样本小、单次切分波动大：档3 这次 AUC 0.458 低于 0.5，与留一法 0.659 的差距如实报告，不挑好看的。", SMALL)]
S += [Spacer(1, 2*mm), Paragraph("相对口径（75 条可打标子集，测试集 13 条 / 正例仅 2 条，样本过小仅参考）：", H2)]
S += [tbl([
    ["档位", "Precision", "Recall", "Macro-F1", "Accuracy", "AUC", "TP/FP/FN/TN"],
    ["档1 最笨基线", "0.0%", "0.0%", "0.458", "84.6%", "0.500", "0/0/2/11"],
    ["档2 仅上下文", "0.0%", "0.0%", "0.458", "84.6%", "0.477", "0/0/2/11"],
    ["档3 上下文+文本", "100.0% (1/1)", "50.0% (1/2)", "0.812", "92.3%", "0.545", "1/0/1/11"],
], [46*mm, 24*mm, 26*mm, 17*mm, 17*mm, 14*mm, W-144*mm], fontsize=7.9)]
S += [Paragraph("相对口径下样本过小（正例 2 条）不作结论；旧 391 条口径下的诚实负结果（AUC 0.434 < 0.5，标题文本难以预测「超过自己账号历史」）留档 data/旧391口径/。", SMALL)]

S += [Spacer(1, 4*mm), Paragraph("阈值取舍与岗位代价（绝对口径档3，锁死测试 31 条）", H2)]
S += [tbl([
    ["阈值", "Precision", "Recall", "FP(白做脚本)", "FN(漏真爆款)", "Macro-F1"],
    ["0.30", "51.6%", "100.0%", "15", "0", "0.340"],
    ["0.40", "50.0%", "93.8%", "15", "1", "0.326"],
    ["0.50（锁定）", "53.8%", "87.5%", "12", "2", "0.483"],
    ["0.60", "52.4%", "68.8%", "10", "5", "0.497"],
], [26*mm, 24*mm, 22*mm, 30*mm, 30*mm, W-132*mm], fontsize=8.1)]
S += [Paragraph("剪辑实习生人力有限：多报 = 白做一条脚本(FP)，漏报 = 错失高传播选题(FN)。156 平衡版锁定 t=0.50（平衡样本基率 50%）优先保 Recall 87.5%（16 条真爆款只漏 2 条，代价 12 条误报）；t=0.60 的 Macro-F1 0.497 略高但漏报升到 5 条，且样本小，不为一两个点折腾阈值；最终立项须编辑人工拍板。", SMALL)]

S += [PageBreak()]
S += [Paragraph("二、分组误差审计（账号体量维度，156 平衡表锁死测试 31 条）", H1)]
S += [tbl([
    ["口径", "子群体", "样本数", "误报率 FP", "漏报率 FN", "Macro-F1"],
    ["绝对口径(156)", "官方号 UP_c1f978", "13", "100.0% (7/7)", "0.0% (0/6)", "0.316"],
    ["绝对口径(156)", "其他账号(玩家/同人)", "18", "62.5% (5/8)", "20.0% (2/10)", "0.579"],
    ["相对口径(75)", "官方号 UP_c1f978", "12", "0.0% (0/10)", "50.0% (1/2)", "0.810"],
    ["相对口径(75)", "其他账号", "1", "—(0/1)", "—(0/0)", "0.500"],
], [26*mm, 42*mm, 16*mm, 34*mm, 34*mm, W-152*mm], fontsize=8.0)]
S += [Paragraph("结论：官方号常规 CG/式神鉴赏在绝对口径下 7/7 全误报（与旧 391 口径 20/20 一致），仍是系统性偏差来源，必须编辑人工把关；其他账号 18 条里误报 5/8、漏报 2/10。相对口径只有 75 条可打标、测试集正例 2 条，样本过小不作解读。旧 391 口径审计（官方号 n=45 FP 100.0%(20/20)、其他 n=72 FP 39.3%(24/61)）留档 data/旧391口径/。", SMALL)]

S += [Spacer(1, 4*mm), Paragraph("三、典型错例与边界清单", H1)]
S += [Paragraph("156 平衡版锁死测试集错例已归类 15 条（绝对口径 12 FP + 2 FN，相对口径 1 FN；详见 data/评测结果_20条错因归类.csv），错因分四类：① 官方号常规更新命中高频通用词（误报主力，如 BV-0090「白藏主CG」、BV-0218「式神鉴赏 夜刀神」）；② 攻略/数值类标题被系统性压低（漏报，如 BV-0060、BV-0016）；③ 新账号无历史可比、上下文特征缺失；④ 个别高似然比词但整体传播未达爆款。", BODY)]
S += [Paragraph("没采到的混杂因素：投流预算、封面点击率、当期热点撞车、视频时长/完播率、剪辑节奏、BGM、评论区舆情走向。平台采样偏差：仅 B 站单一平台、幸存者偏差（删帖/限流/扑街帖难采全），跨账号体量不均（虽已均衡重采）。必须留给编辑人工拍板的底线：新闻公共价值、事实可得性（「不要把投诉当已证实事实」）、伦理底线、是否立项或跟进核实；模型输出仅作「历史相似传播信号」，不得当作因果规律。", BODY)]

S += [Spacer(1, 4*mm), Paragraph("四、数据测验表：考卷 → 我的两轮答案 → AI 作答 → 独立判卷（1:1 新题包）", H1)]
S += [Paragraph(
    "按 12/31 与老师讨论后的口径重做（分类器本身未改动：爆款概率分类器.py，156 条 1:1 平衡版，阈值 0.50）。"
    "新 20 题 = 10 爆 + 10 非（取自 156 条平衡表锁死测试集 test_locked，种子 20261231；旧 20 题结果作废留档）。"
    "① 我给出答案并密封：02_我的答案_密封.csv —— 第1轮纯人工盲判（2026-12-31 17:15–17:25，未看模型分数，13 条判爆）"
    "+ 第2轮看模型分数后重判（17:33–17:44，15 条判爆）；原始凭证为数据表/盲测卷_20条_1比1_两轮.xlsx、两个时点快照及 4 张带任务栏时间戳截图"
    "（17:15 / 17:25 / 17:33 / 17:44）；第1轮 M08、M19 两处笔误经本人 17:45 确认 0→1 更正（原件保留）。"
    "② AI 只看题面独立作答：01_考卷_给AI作答.csv 只有题号/标题/简介前80字/账号历史档/发布季度，"
    "04_AI答题程序.py 只读考卷调用分类器生成 03_AI作答_分类器.csv（不读我的答案；表头出现答案类列即报错停机）。"
    "③ 另一个程序判卷：05_判卷程序.py（不调用分类器、不改数据）读 01/02/03 与 真值密钥，写出 06/07/08。", BODY)]
S += [tbl([
    ["答案方（20 题，真值 10 爆 / 10 非）", "判「爆」数", "对真值正确率", "明细"],
    ["我的第1轮（纯人工盲判，密封）", "13 / 20", "45.0%（9/20）", "TP=6 FP=7 FN=4 TN=3"],
    ["我的第2轮（看模型分数后重判）", "15 / 20", "55.0%（11/20）", "TP=8 FP=7 FN=2 TN=3"],
    ["AI 作答（分类器只读考卷，t=0.50）", "15 / 20", "65.0%（13/20）", "TP=9 FP=6 FN=1 TN=4；Precision 60.0% / Recall 90.0% / F1 0.720 / AUC 0.760"],
], [62*mm, 22*mm, 34*mm, W-118*mm], fontsize=8.0)]
S += [Paragraph(
    "改判：第1轮→第2轮共 4 条 —— M05 0→1（改错）、M07 1→0（改对）、M11 0→1（改对）、M14 0→1（改对），改对 3 条 / 改错 1 条。"
    "一致率：以我的第1轮为准则 AI 一致 70.0%（14/20，Cohen's κ = 0.294）；以第2轮为准则一致 90.0%（18/20，κ = 0.733）。"
    "分类器误报 6 条（M01/M04/M05/M08/M12/M15，概率 0.51~0.81），漏报 1 条（M13，概率 0.4628）；我的第1轮答错 11 条。", BODY)]
S += [Paragraph(
    "诚实口径：20 题取自训练用 156 条平衡表的 test_locked，词表含这 20 题统计，且第2轮本人看过模型分数，"
    "故 65.0% 属「与在线演示同口径」的卷面成绩，不是无泄漏泛化成绩；无泄漏成绩见 爆款概率分类器.py --eval"
    "（留一法 156 条：准确率 53.2% / 精确率 52.1% / 召回率 80.8% / F1 63.3% / AUC 0.659）。"
    "复现：python 数据测验表/09_导入考卷与我的答案.py → 04_AI答题程序.py → 05_判卷程序.py → python build_test_docx.py。", SMALL)]

S += [PageBreak()]
S += [Paragraph("五、数据测验表原始凭证（两轮盲测填写过程 + 任务栏时间戳，2026-12-31）", H1)]
S += [Paragraph("以下 4 张为本人 2026-12-31 在 WPS 填两轮盲测卷的实时截图，含 Windows 任务栏系统时间："
                "17:15 第1轮开始（题面为空）→ 17:25 第1轮填完（20 条判断+置信度+理由）→ 17:33 第2轮开始（看模型分数）→ 17:44 第2轮填完（重判+是否改判）。"
                "与 数据表/盲测卷_20条_1比1_两轮.xlsx 及两个时点快照（留存_第1轮已填快照_20261231_1725 / 留存_第2轮已填原始快照_20261231_1744）互相印证。", SMALL)]
SHOTS2 = BASE / "数据表" / "盲测原始凭证_20261231"
shots = [
    ("01_第1轮开始_1715.png", "17:15　第1轮开始：仅看题面（题号/标题/简介前80字/账号历史档/发布季度），判断列未填"),
    ("02_第1轮填完_1725.png", "17:25　第1轮填完：20 条判断 + 置信度(1-5) + 一句话理由（第2轮工作表此时仍隐藏）"),
    ("03_第2轮开始_1733.png", "17:33　第2轮开始：已解锁第2轮模型辅助表，可看模型分数与建议（阈值 0.50）"),
    ("04_第2轮填完_1744.png", "17:44　第2轮填完：逐条重判 + 是否改判 + 改判理由（改判 4 条：M05/M07/M11/M14）"),
]
for fn, cap in shots:
    p = SHOTS2 / fn
    im = PILImage.open(p)
    w, h = im.size
    target_w = W - 10*mm
    draw_w = min(target_w, 168*mm)
    draw_h = draw_w * h / w
    if draw_h > 82*mm:
        draw_h = 82*mm
        draw_w = draw_h * w / h
    S += [KeepTogether([Paragraph(cap, SMALL), Image(str(p), width=draw_w, height=draw_h), Spacer(1, 3*mm)])]

# ===== 六、最终结论（分类器的最终效果） =====
S += [PageBreak()]
S += [Paragraph("六、最终结论：这个分类器的最终效果", H1)]
S += [Paragraph(
    "一句话：最终方案（上下文＋文本，156 条 1:1 平衡主表训练，锁定阈值 t=0.50）在 31 条锁死测试上 "
    "Macro-F1 0.483（最笨基线 0.326，高 0.157）、Precision 53.8%（14/26）、Recall 87.5%（14/16）、"
    "Accuracy 54.8%、AUC 0.458 —— 真爆款基本捞得回来（16 条只漏 2 条），但报警里一半是误报（12 条白做脚本）、"
    "排序能力弱，因此它的定位是「初筛提醒」，不是「自动决策器」。", BODY)]
S += [Spacer(1, 1.5*mm)]
S += [tbl([
    ["指标（锁死测试 31 条，正例 16）", "档1 最笨基线（多数类）", "档3 最终方案 t=0.50"],
    ["Precision", "0.0%", "53.8%（14/26）"],
    ["Recall", "0.0%", "87.5%（14/16）"],
    ["Macro-F1", "0.326", "0.483"],
    ["Accuracy", "48.4%", "54.8%"],
    ["AUC", "0.500", "0.458"],
    ["TP / FP / FN / TN", "0/0/16/15", "14/12/2/3"],
], [62*mm, 46*mm, W-108*mm], fontsize=8.4)]
S += [Paragraph(
    "同一版分类器的其他口径：留一法 156 条（无泄漏）准确率 53.2% / 精确率 52.1% / 召回率 80.8% / F1 63.3% / AUC 0.659；"
    "5 折 GroupKFold（按账号）档3 Macro-F1 0.342±0.068；数据测验表 20 题（1:1 新题包，AI 只读考卷）65.0%（13/20）、"
    "精确率 60.0%、召回率 90.0%、F1 0.720、AUC 0.760；分组审计：官方号 n=13 误报 100.0%（7/7）、漏报 0.0%（0/6），"
    "其他账号 n=18 误报 62.5%（5/8）、漏报 20.0%（2/10）。", SMALL)]
S += [Spacer(1, 2*mm)]
S += [Paragraph(
    "① 能用：当初筛「提醒编辑看一眼」——26 条报警里 14 条是真爆款、16 条真爆款只漏 2 条；"
    "20 题数据测验表上机器 65.0% 也高于本人第1轮盲判 45.0% 与第2轮重判 55.0%。", SMALL)]
S += [Paragraph(
    "② 不能用：单独拍板——31 条测试里误报 12 条（每 2 条报警就有 1 条白做脚本）；锁死测试 AUC 0.458 低于随机 0.5，"
    "留一法 0.659 也谈不上强排序；官方号常规 CG/式神鉴赏 7/7 全误报，属系统性偏差。", SMALL)]
S += [Paragraph(
    "③ 与旧 391 条口径对比：Accuracy 47.1%→53.2% 是基率从 19.9% 升到 50% 造成的，两者不可直接比较；"
    "AUC 0.743→0.659 略降（负例更难），如实报告不挑好看的；旧口径结果留档 data/旧391口径/，可用 run_eval.py --legacy 复现。", SMALL)]
S += [Paragraph(
    "④ 给编辑的用法：机器先把 20% 以内的选题过一遍，把报警的 26 条（按 31 条测试推算）交回来，"
    "人工在这 26 条里筛掉 12 条误报、并重点复核官方号常规 CG，最后立项仍由编辑拍板。", SMALL)]

def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont(F, 8)
    canvas.setFillColor(colors.HexColor("#6b7280"))
    canvas.drawCentredString(A4[0]/2, 10*mm, "《大数据与人工智能》分类器建模与评测 · 评测与审计报告 · 第 %d 页" % doc.page)
    canvas.restoreState()

doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=18*mm, rightMargin=18*mm,
                        topMargin=15*mm, bottomMargin=15*mm, title="评测与审计报告")
doc.build(S, onFirstPage=footer, onLaterPages=footer)
print("已生成", OUT.name, OUT.stat().st_size, "字节")

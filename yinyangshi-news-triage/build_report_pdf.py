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
        ("TOPPADDING", (0,0), (-1,-1), 3),
        ("BOTTOMPADDING", (0,0), (-1,-1), 3),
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
S += [Spacer(1, 4*mm), Paragraph("《大数据与人工智能》分类器建模与评测", TITLE),
      Paragraph("评测与审计报告", st("t2", 16, True, align=TA_CENTER, color=colors.HexColor("#0f3d5e"), space=4)),
      Paragraph("项目：网易游戏剪辑实习生·阴阳师选题助手　|　对标岗位：网易游戏新媒体剪辑实习生（广州）", SUB),
      Paragraph("单人独立完成　|　绝对口径 391 条真实 B 站视频　|　2026-12-31 课堂汇报版", SUB),
      Spacer(1, 5*mm)]
COV = st("cov", 8.3, leading=10.9)
S += [tbl([
    [Paragraph("分析单元", COV), Paragraph("一行 = 1 条真实 B 站《阴阳师》视频（选题潜力初筛类）", COV)],
    [Paragraph("样本与来源", COV), Paragraph("391 条，官号 100(25.6%) + 玩家自制 291，账号 198 个；B 站公开接口合规采集、脱敏", COV)],
    [Paragraph("标签 y", COV), Paragraph("绝对口径：热度分序(点赞+评论+收藏归一化)前 20% = 78 条爆款，基线 19.9%；相对口径：同账号此前历史中位数倍率 ≥2.0，193 条可打标子集 / 40 正例", COV)],
    [Paragraph("特征 X（零泄漏）", COV), Paragraph("仅发布前可得：标题/简介 2~3 字 n-gram、发布时段、内容形式、账号此前历史热度；点赞/评论/收藏/播放/投币/分享只用于打标与核验，禁入 X", COV)],
    [Paragraph("切分与锁死", COV), Paragraph("时间切分：前 70% 训练(274) / 后 30% 锁死测试(117，正例 36)；辅以 5 折 GroupKFold(按账号)；随机种子 20261227", COV)],
    [Paragraph("一键复现", COV), Paragraph("python run_eval.py（零第三方依赖）；参考 MODEL_CARD.md、DATA_CARD.md、README.md", COV)],
], [34*mm, W-34*mm], header=False, fontsize=8.3)]

QR = BASE / "在线演示二维码.png"
if QR.exists():
    demo = Table([[Image(str(QR), 21*mm, 21*mm),
                   Paragraph("<b>可交互在线演示（永久链接，扫码即用）</b><br/>"
                             "<font color='#1d6fa5'><b>https://pengyiling07.github.io/big-data-and-ai/</b></font><br/>"
                             "GitHub Pages 静态托管，不依赖短链或临时沙箱；输入一个还没发布的新选题，实时输出它成为爆款的概率"
                             "（391 条真实 B 站视频训练，与 run_eval.py 同口径）。", SMALL)]],
                 colWidths=[25*mm, W-25*mm])
    demo.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"MIDDLE"),("BOX",(0,0),(-1,-1),0.5,colors.HexColor("#cbd5e1")),
                              ("BACKGROUND",(0,0),(-1,-1),colors.HexColor("#f8fafc")),
                              ("LEFTPADDING",(0,0),(-1,-1),4),("RIGHTPADDING",(0,0),(-1,-1),4),
                              ("TOPPADDING",(0,0),(-1,-1),3),("BOTTOMPADDING",(0,0),(-1,-1),3)]))
    S += [Spacer(1, 2*mm), demo]

S += [Spacer(1, 3.5*mm), Paragraph("一、三档阶梯对照与混淆矩阵（同一锁死测试集，阈值 t=0.30）", H1)]
S += [Paragraph("绝对口径（391 条，测试集 117 条 / 正例 36 条）：", H2)]
S += [tbl([
    ["档位", "Precision", "Recall", "Macro-F1", "Accuracy", "AUC", "TP/FP/FN/TN"],
    ["档1 最笨基线（多数类）", "0.0%", "0.0%", "0.409", "69.2%", "0.500", "0/0/36/81"],
    ["档2 仅上下文", "0.0%", "0.0%", "0.409", "69.2%", "0.612", "0/0/36/81"],
    ["档3 上下文+文本", "40.5% (30/74)", "83.3% (30/36)", "0.571", "57.3%", "0.768", "30/44/6/37"],
], [46*mm, 24*mm, 26*mm, 17*mm, 17*mm, 14*mm, W-144*mm], fontsize=7.9)]
S += [Paragraph("文本真实增益 +0.162（Macro-F1 0.409→0.571）；5 折 GroupKFold（按账号）档3 Macro-F1 = 0.371 ± 0.100。", SMALL)]
S += [Spacer(1, 2*mm), Paragraph("相对口径（193 条可打标子集，测试集 58 条 / 正例 21 条）：", H2)]
S += [tbl([
    ["档位", "Precision", "Recall", "Macro-F1", "Accuracy", "AUC", "TP/FP/FN/TN"],
    ["档1 最笨基线", "0.0%", "0.0%", "0.389", "63.8%", "0.500", "0/0/21/37"],
    ["档2 仅上下文", "0.0%", "0.0%", "0.389", "63.8%", "0.521", "0/0/21/37"],
    ["档3 上下文+文本", "33.3% (2/6)", "9.5% (2/21)", "0.445", "60.3%", "0.434", "2/4/19/33"],
], [46*mm, 24*mm, 26*mm, 17*mm, 17*mm, 14*mm, W-144*mm], fontsize=7.9)]
S += [Paragraph("诚实负结果：相对口径下标题文本难以预测「某条是否超出自己账号历史」（AUC 0.434），不夸大。", SMALL)]

S += [Spacer(1, 4*mm), Paragraph("阈值取舍与岗位代价（绝对口径档3，锁死测试集）", H2)]
S += [tbl([
    ["阈值", "Precision", "Recall", "FP(白做脚本)", "FN(漏真爆款)", "Macro-F1"],
    ["0.20", "34.0%", "94.4%", "66", "2", "0.403"],
    ["0.30（锁定）", "40.5%", "83.3%", "44", "6", "0.571"],
    ["0.40", "63.9%", "63.9%", "13", "13", "0.739"],
    ["0.50", "80.0%", "22.2%", "2", "28", "0.594"],
], [26*mm, 24*mm, 22*mm, 30*mm, 30*mm, W-132*mm], fontsize=8.1)]
S += [Paragraph("剪辑实习生人力有限：多报 = 白做一条脚本(FP)，漏报 = 错失高传播选题(FN)。锁定 t=0.30 优先保 Recall 83.3%（只漏 6 条）；本版 Macro-F1 最高实际在 t=0.40（0.739），若核实人力紧张可上调；最终立项须编辑人工拍板。", SMALL)]

S += [PageBreak()]
S += [Paragraph("二、分组误差审计（账号体量维度）", H1)]
S += [tbl([
    ["口径", "子群体", "样本数", "误报率 FP", "漏报率 FN", "Macro-F1"],
    ["绝对口径", "官方号 UP_c1f978", "45", "100.0% (20/20)", "8.0% (2/25)", "0.338"],
    ["绝对口径", "其他账号(玩家/同人)", "72", "39.3% (24/61)", "36.4% (4/11)", "0.529"],
    ["相对口径", "官方号 UP_c1f978", "38", "9.5% (2/21)", "94.1% (16/17)", "0.389"],
    ["相对口径", "其他账号", "20", "12.5% (2/16)", "75.0% (3/4)", "0.567"],
], [20*mm, 44*mm, 16*mm, 34*mm, 34*mm, W-148*mm], fontsize=8.0)]
S += [Paragraph("结论：官方号常规 CG/式神鉴赏在绝对口径下 20/20 全误报，是系统性偏差来源，必须编辑人工把关；这正是本轮把官号从 45% 压到 25.6%、补入 171 条同人二创/玩家自制的原因。相对口径下两类账号均高漏报，说明文本难以预测「超常发挥」。", SMALL)]

S += [Spacer(1, 4*mm), Paragraph("三、典型错例与边界清单", H1)]
S += [Paragraph("已抽查归类 20 条误报/漏报（19 FP + 1 FN，详见 data/评测结果_20条错因归类.csv），错因分四类：① 官方号常规更新命中高频通用词（误报主力）；② 攻略/氪金/数值类题材在训练集稀少、未学到稳定词条（漏报，如 BV-0037「开局氪3w6」）；③ 新账号泛化词误触发；④ 个别高似然比词但整体传播未达爆款。", BODY)]
S += [Paragraph("没采到的混杂因素：投流预算、封面点击率、当期热点撞车、视频时长/完播率、剪辑节奏、BGM、评论区舆情走向。平台采样偏差：仅 B 站单一平台、幸存者偏差（删帖/限流/扑街帖难采全），跨账号体量不均（虽已均衡重采）。必须留给编辑人工拍板的底线：新闻公共价值、事实可得性（「不要把投诉当已证实事实」）、伦理底线、是否立项或跟进核实；模型输出仅作「历史相似传播信号」，不得当作因果规律。", BODY)]

S += [Spacer(1, 4*mm), Paragraph("四、数据测验表：考卷 → 我的答案 → AI 作答 → 独立判卷", H1)]
S += [Paragraph(
    "按 12/31 与老师讨论后的口径重做（分类器本身未改动）。① 我先给出答案并密封："
    "数据测验表/02_我的答案_密封.csv（2026-12-30 21:34–21:37 独立盲判的 20 条答案，带时间戳凭证）；"
    "② AI 只看题面独立作答：数据测验表/01_考卷_给AI作答.csv 只有题号/标题/简介前80字/账号历史档/发布季度，"
    "由 04_AI答题程序.py 只读考卷调用分类器生成 03_AI作答_分类器.csv（程序不读我的答案）；"
    "③ 另一个程序判卷：05_判卷程序.py（不调用分类器）读 01/02/03 与真实数据真值，"
    "写出 06_逐条判卷表.csv、07_最终准确率汇总.csv、08_测验报告.txt。", BODY)]
S += [tbl([
    ["答案方（20 题，真值 11 爆 / 9 非）", "判「爆」数", "对真值正确率", "明细"],
    ["真值：真实数据热度分序前 20%", "11 / 20", "—", "点赞+评论+收藏归一化求和取前 20%"],
    ["我的答案（考前独立盲判，密封）", "5 / 20", "60.0%（12/20）", "TP=4 FP=1 FN=7 TN=8"],
    ["AI 作答（分类器，未看我的答案）", "16 / 20", "75.0%（15/20）", "TP=11 FP=5 FN=0 TN=4"],
], [62*mm, 22*mm, 34*mm, W-118*mm], fontsize=8.0)]
S += [Paragraph(
    "以「我的答案」为标准答案判 AI：一致 7/20 = 35.0%（一致判爆 4、一致判非 3、我判非 AI 判爆 12、我判爆 AI 判非 1（M14）；Cohen's κ = 0.000）。"
    "以真实数据真值为标准：AI 75.0% vs 我的答案 60.0%（+15.0 个百分点）——AI 把 11 个真爆款全部命中（Recall 100%），"
    "5 条误报（M01/M07/M12/M18/M19）全落在 0.30~0.39 临界带；我的盲判漏 7 条真爆款（M02/M04/M06/M08/M13/M16/M20）、误 1 条（M14）。"
    "松紧差异：我只报 5 条（保守），分类器报 16 条（宽松），故「以我的答案为标准」一致率只有 35%。", BODY)]
S += [Paragraph(
    "诚实口径：AI 作答用与在线演示同口径的 爆款概率分类器.py（391 条全量词表，含这 20 题词条统计）；"
    "无泄漏的锁死测试集评测见 run_eval.py（117 条：Precision 40.5% / Recall 83.3% / Macro-F1 0.571 / AUC 0.768）。"
    "复现：python 数据测验表/04_AI答题程序.py && python 数据测验表/05_判卷程序.py。旧版步骤二「看模型建议后重判」记录仅留 data/ 备查，不再作为分类器成绩。", SMALL)]

S += [PageBreak()]
S += [Paragraph("五、数据测验表原始凭证（我的答案填写时间戳截图）", H1)]
S += [Paragraph("以下 2 张为本人 2026-12-30 在 WPS 填表过程中的实时截图，含 Windows 任务栏系统时间，证明「我的答案」"
                "（02_我的答案_密封.csv）是在未看任何模型输出 / 真值之前独立填完并固化的；其余旧版步骤二截图与说明保留在 "
                "data/盲测原始凭证/，仅作历史留痕。", SMALL)]
shots = [
    ("01_步骤一_213417.png", "21:34　我的答案填写中：人工独立判断 + 耗时逐条填，右侧模型/说明列全空"),
    ("02_步骤一_213735.png", "21:37　我的答案填完：20 条判断与耗时全部写完，未看模型建议"),
]
for fn, cap in shots:
    p = SHOTS / fn
    im = PILImage.open(p)
    w, h = im.size
    target_w = W - 10*mm
    draw_w = min(target_w, 168*mm)
    draw_h = draw_w * h / w
    if draw_h > 82*mm:
        draw_h = 82*mm
        draw_w = draw_h * w / h
    S += [KeepTogether([Paragraph(cap, SMALL), Image(str(p), width=draw_w, height=draw_h), Spacer(1, 3*mm)])]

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

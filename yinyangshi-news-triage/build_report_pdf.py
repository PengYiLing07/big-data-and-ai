# -*- coding: utf-8 -*-
"""生成《评测与审计报告》PDF（重证据轻篇幅，汇集阶梯对照/混淆矩阵/分组审计/20条盲测凭证/边界清单）"""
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

S += [Spacer(1, 4*mm), Paragraph("四、20 条纯人工 vs 模型辅助盲测（原始凭证见下页）", H1)]
S += [tbl([
    ["口径", "准确率", "耗时"],
    ["纯人工独立判断（步骤一）", "60.0% (12/20)", "平均 4.7 秒/条，合计 93 秒"],
    ["看模型建议后重判（步骤二）", "80.0% (16/20)", "未单独计时，不臆造"],
    ["变化", "+20.0 个百分点", "真值 11 爆 / 9 非，阈值 ≥0.30"],
], [64*mm, 36*mm, W-100*mm], fontsize=8.3)]
S += [Paragraph("10 条判断发生改变：人工纠偏 7 条（M02/M04/M06/M08/M14/M16/M20，原本判错、看模型改对），盲信偏差 3 条（M12/M18/M19，原本判对、因模型概率刚过 0.30 阈值跟改而改错）。M01(0.3067)、M07(0.3280) 坚持原判 0 且真值 0，既非盲信偏差也非人工纠偏。代价解读：模型补回 7 条漏判（多为官号 CG/联动 PV），也诱导 3 条临界带盲信改错，故临界区间必须人工复核。", BODY)]
S += [Paragraph("诚信口径：判断 1/0 与耗时均由本人填写；说明列措辞经本人授权按真值校准为客观事实描述，待本人抽看确认。步骤一带时间戳原始凭证：data/盲测步骤一_原始凭证_20261230.txt。", SMALL)]

S += [PageBreak()]
S += [Paragraph("五、20 条盲测原始打分凭证（带系统时间戳截图）", H1)]
S += [Paragraph("以下 6 张为本人 2026-12-30 WPS 填表实时截图，含 Windows 任务栏系统时间，证明「先纯人工独立判断 → 再看模型建议重判」的先后顺序，防止事后补编。完整说明见 data/盲测原始凭证/凭证说明.txt。", SMALL)]
shots = [
    ("01_步骤一_213417.png", "21:34　步骤一进行中：绿色列逐条填写，橙色/说明列全空"),
    ("02_步骤一_213735.png", "21:37　步骤一完成：20 条人工判断与耗时填完，未看模型建议"),
    ("03_步骤二_214500.png", "21:44　步骤二开始：看模型建议后填橙色重判列"),
    ("04_步骤二_214508.png", "21:45　步骤二：重判 1/0 下拉选择过程"),
    ("05_步骤二_214811.png", "21:48　步骤二：重判列与说明列填写中"),
    ("06_步骤二_215216.png", "21:52　步骤二收尾：说明列填写完成"),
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

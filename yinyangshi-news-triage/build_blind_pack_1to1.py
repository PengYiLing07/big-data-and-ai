# -*- coding: utf-8 -*-
"""【2026-12-31】按 1:1 平衡版数据表重抽 20 条盲测包（10 爆 / 10 非），并生成
参照「第1轮纯人工 / 第2轮模型辅助」两轮格式的盲测卷 Excel。

输入：data/bilibili_videos_balance156.csv（156 条 1:1，含切分）
      data/bilibili_videos.csv（391 条底表，用于算「账号此前历史档」）
      data/bilibili_videos_balance156_模型分数.csv? 无 → 用重训后的分类器现算（爆款概率分类器.py）
输出：
  data/盲测包_20条_1比1匿名样本.csv        只含题面（不含标签/概率）
  data/盲测包_20条_1比1_模型分数_第1轮后再看.csv  含模型概率（第1轮做完截图后才可看）
  data/盲测包_20条_1比1_真值密钥.csv       含真值（判卷用，切勿提前看）
  数据表/盲测卷_20条_1比1_两轮.xlsx        第1轮可见 + 第2轮隐藏（取消隐藏须先在表格里确认第1轮已截图）
"""
import csv
import random
from pathlib import Path

import openpyxl
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.workbook.protection import WorkbookProtection

import 爆款概率分类器 as CLF

BASE = Path(__file__).parent
SRC = BASE / "data" / "bilibili_videos_balance156.csv"
RAW = BASE / "data" / "bilibili_videos.csv"
OUT_PACK = BASE / "data" / "盲测包_20条_1比1匿名样本.csv"
OUT_SCORE = BASE / "data" / "盲测包_20条_1比1_模型分数_第1轮后再看.csv"
OUT_KEY = BASE / "data" / "盲测包_20条_1比1_真值密钥.csv"
OUT_XLSX = BASE / "数据表" / "盲测卷_20条_1比1_两轮.xlsx"
SEED = 20261231
Q_COLS = ["匿名编号", "标题", "简介(前80字)", "账号此前历史档", "发布季度"]


def load_all():
    bal = list(csv.DictReader(SRC.open(encoding="utf-8-sig")))
    raw = list(csv.DictReader(RAW.open(encoding="utf-8-sig")))
    return bal, raw


def has_history(r, raw):
    """账号此前历史档：同 UP主代号 的严格更早作品（按发布日期）是否存在。"""
    return any(x["UP主代号"] == r["UP主代号"] and x["发布日期"][:10] < r["发布日期"][:10] for x in raw)


def main():
    bal, raw = load_all()
    test = [r for r in bal if r["切分"] == "test_locked"]
    hot = sorted([r for r in test if int(r["爆款标签(1爆/0非)"]) == 1], key=lambda r: r["稳定编号"])
    cold = sorted([r for r in test if int(r["爆款标签(1爆/0非)"]) == 0], key=lambda r: r["稳定编号"])
    assert len(hot) >= 10 and len(cold) >= 10, (len(hot), len(cold))
    rnd = random.Random(SEED)
    pick = rnd.sample(hot, 10) + rnd.sample(cold, 10)
    rnd.shuffle(pick)  # 打散题号顺序，避免前 10 题全是爆款

    t = CLF.Trainer(CLF.load_rows())
    pack, scores, key = [], [], []
    for i, r in enumerate(pick, 1):
        mid = f"M{i:02d}"
        p, _, _ = t.prob(r["标题"], r["简介"])
        month = int(r["发布日期"][5:7])
        q = f"Q{(month - 1) // 3 + 1}"
        hist = "有历史" if has_history(r, raw) else "无历史"
        pack.append([mid, r["标题"], r["简介"][:80].replace("\n", " "), hist, q])
        scores.append([mid, round(p, 4), 1 if p >= CLF.THRESHOLD else 0])
        key.append([mid, r["样本编号"], r["稳定编号"], r["bvid"], int(r["爆款标签(1爆/0非)"]),
                    r["切分"], int(r["热度排名"]), r["热度分序"], r["标题"]])

    with OUT_PACK.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f); w.writerow(Q_COLS); w.writerows(pack)
    with OUT_SCORE.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f); w.writerow(["匿名编号", "模型概率", f"模型建议(≥{CLF.THRESHOLD:.2f}=1)"]); w.writerows(scores)
    with OUT_KEY.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f); w.writerow(["匿名编号", "样本编号", "稳定编号", "bvid", "爆款标签(1爆/0非)", "切分",
                                       "热度排名", "热度分序", "标题"]); w.writerows(key)

    # ---------- Excel 两轮盲测卷 ----------
    BLUE, GREEN, ORANGE = "4472C4", "548235", "C55A11"
    F_TITLE, F_Q, F_S1, F_S2, F_QD = "1F3864", "FFF2CC", "E2EFDA", "FCE4D6", "EAF0F6"
    thin = Side(style="thin", color="BFBFBF"); BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)

    def band(ws, row, text, fill, fc="1F3864", h=44, size=11, ncol=8):
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=ncol)
        c = ws.cell(row, 1, text); c.fill = PatternFill("solid", fgColor=fill)
        c.font = Font(name="微软雅黑", bold=True, size=size, color=fc)
        c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True, indent=1)
        for col in range(1, ncol + 1):
            ws.cell(row, col).border = BORDER
        ws.row_dimensions[row].height = h

    def head(ws, row, names, colors):
        for c, (nm, rgb) in enumerate(zip(names, colors), 1):
            cell = ws.cell(row, c, nm); cell.fill = PatternFill("solid", fgColor=rgb)
            cell.font = Font(name="微软雅黑", bold=True, size=10, color="FFFFFF")
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True); cell.border = BORDER
        ws.row_dimensions[row].height = 40

    wb = openpyxl.Workbook()
    # ---- 第1轮 ----
    ws = wb.active; ws.title = "第1轮 纯人工"
    band(ws, 1, "第1轮｜纯人工盲测（只看这张，20 条；1:1 平衡题包：10 爆 + 10 非）", F_TITLE, "FFFFFF", 30, 13)
    band(ws, 2, "规则：只凭下面 4 列信息（标题 / 简介前80字 / 账号此前历史档 / 发布季度），判断这条视频「发布后 4 周内热度会不会进入历史前 20%（爆款）」。逐条在「你判断」列填 1（会爆）或 0（不会爆），置信度 1—5，一句话理由可留空。",
         F_Q, "7F6000", 46)
    band(ws, 3, "禁止：去 B 站搜索这条视频、看它的点赞数、打开「第2轮 模型辅助」工作表、打开 data/盲测包_20条_1比1_模型分数_第1轮后再看.csv 或 真值密钥；一旦提前看到，本轮作废。", F_S1, "833C0C", 36)
    band(ws, 4, "填写：填完 20 条并截图留证（含 Windows 任务栏时间）后，再点「第2轮 模型辅助」（当前隐藏：右键任一 Tab → 取消隐藏）。 开始时间记得填。", F_S2, "375623", 36)
    ws.cell(6, 1, "开始时间（时:分，如 21:40）").font = Font(name="微软雅黑", bold=True, size=10)
    ws.merge_cells("A6:C6")
    ws.cell(7, 1, "结束时间（时:分）").font = Font(name="微软雅黑", bold=True, size=10)
    ws.merge_cells("A7:C7")
    for r in (6, 7):
        ws.cell(r, 4, None).border = BORDER
        ws.cell(r, 4).fill = PatternFill("solid", fgColor="FFF2CC")
    h1 = Q_COLS + ["你判断（1=爆款/0=非爆款）", "置信度(1-5)", "一句话理由（可空）"]
    head(ws, 9, h1, [BLUE] * 5 + [GREEN, GREEN, GREEN])
    notes = {6: "只看左边 4 列，凭直觉判断这条会不会成为爆款：会填 1，不会填 0。判完 20 条并截图前不要打开第2轮表。",
             7: "你对这条判断的把握：1=完全瞎猜 ～ 5=非常有把握。",
             8: "一句话说明理由（可空）。"}
    for col, txt in notes.items():
        cm = Comment(txt, "盲测指引"); cm.width, cm.height = 280, 90
        ws.cell(9, col).comment = cm
    for i, r in enumerate(pack):
        row = 10 + i
        for c, v in enumerate(r, 1):
            cell = ws.cell(row, c, v); cell.font = Font(name="微软雅黑", size=10)
            cell.fill = PatternFill("solid", fgColor=F_QD)
            cell.alignment = Alignment(vertical="center", wrap_text=True, horizontal="center" if c in (1, 4, 5) else "left")
            cell.border = BORDER
        for c in range(6, 9):
            cell = ws.cell(row, c); cell.border = BORDER
            cell.alignment = Alignment(vertical="center", horizontal="center")
    for col, w in zip("ABCDEFGH", [8, 40, 34, 12, 8, 14, 9, 22]):
        ws.column_dimensions[col].width = w
    ws.freeze_panes = "A10"

    # ---- 第2轮（隐藏） ----
    ws2 = wb.create_sheet("第2轮 模型辅助")
    band(ws2, 1, "第2轮｜看模型分数后重判（同一批 20 条）", F_TITLE, "FFFFFF", 30, 13, 10)
    band(ws2, 2, f"现在可以看「模型分数」与「模型建议」了（重训后分类器阈值 0.50：分数 ≥ 0.50 判爆款 = 1）。模型分数来自 1:1 平衡版 156 条数据重训的分类器（爆款概率分类器.py），只在第1轮已填完并截图后才可看。",
         F_Q, "7F6000", 46, 10)
    band(ws2, 3, "要求：重判以你的判断为准，模型只是参考——你可以改判，也可以不改。改判了就在「若改判，一句话理由」写依据；没改判就留空（不要写第1轮的理由）。",
         F_S2, "375623", 36, 10)
    band(ws2, 4, "注意：本表默认隐藏，需右键任一工作表标签 →「取消隐藏」。第2轮填完后再截图（含时间）。", "EAE4D6", "7F6000", 30, 10)
    ws2.cell(6, 1, "开始时间（时:分）").font = Font(name="微软雅黑", bold=True, size=10); ws2.merge_cells("A6:C6")
    ws2.cell(7, 1, "结束时间（时:分）").font = Font(name="微软雅黑", bold=True, size=10); ws2.merge_cells("A7:C7")
    h2 = Q_COLS + ["模型分数", "模型建议(≥0.50=1)", "你判断（重判 1/0）", "是否改判（是/否）", "若改判，一句话理由"]
    head(ws2, 9, h2, [BLUE] * 5 + ["7030A0", "7030A0", GREEN, ORANGE, ORANGE])
    for i, (r, s) in enumerate(zip(pack, scores)):
        row = 10 + i
        vals = r + [s[1], s[2]]
        for c, v in enumerate(vals, 1):
            cell = ws2.cell(row, c, v); cell.font = Font(name="微软雅黑", size=10); cell.border = BORDER
            cell.fill = PatternFill("solid", fgColor=F_QD if c <= 5 else ("EDE3F5" if c <= 7 else "FFFFFF"))
            cell.alignment = Alignment(vertical="center", wrap_text=True, horizontal="center" if c in (1, 4, 5, 6, 7) else "left")
        for c in range(8, 11):
            cell = ws2.cell(row, c); cell.border = BORDER
            cell.alignment = Alignment(vertical="center", horizontal="center")
    for col, w in zip("ABCDEFGHIJ", [8, 38, 30, 12, 8, 9, 13, 13, 13, 24]):
        ws2.column_dimensions[col].width = w
    ws2.freeze_panes = "A10"
    ws2.sheet_state = "hidden"

    # ---- 填写说明 ----
    ws3 = wb.create_sheet("填写说明")
    lines = [
        ("20 条盲测卷（1:1 平衡题包）· 填写说明", True),
        ("", False),
        ("【题包来源】从 156 条 1:1 平衡数据表的锁死测试集（test_locked，31 条：16 爆 + 15 非）里，按 10 爆 + 10 非 随机抽 20 条（种子 20261231），打散顺序后编为 M01–M20。", False),
        ("【你要回答的只有一个问题】只看题目 4 列信息，判断这条视频发布后热度会不会进入历史前 20%（爆款）：会=1，不会=0。", False),
        ("【第1轮 · 纯人工】在「第1轮 纯人工」表填：你判断(1/0)、置信度(1-5)、一句话理由（可空，开始/结束时间也要填）。20 条全部填完并截图（含任务栏时间）之前，不要打开第2轮表，也不要看「模型分数」「真值密钥」两个 CSV。", False),
        ("【第2轮 · 模型辅助】第1轮截图后：右键任一 Sheet 标签 → 取消隐藏 → 打开「第2轮 模型辅助」。看模型分数后逐条重判：你判断(1/0)、是否改判(是/否)、若改判一句话理由（没改判留空）。填完再截图。", False),
        ("【模型分数来自哪】重训后的爆款概率分类器（156 条 1:1 平衡版），模型建议阈值 0.50（平衡样本基率 50%）。", False),
        ("【本表不含什么】不含真实标签（真值在 data/盲测包_20条_1比1_真值密钥.csv，判卷用，切勿提前开）。", False),
        ("【和上一版 20 条的区别】上一版 20 条（M01–M20 旧题）作废，本卷为新题包（同编号规则 M01–M20，但题目内容已换），旧 数据测验表/ 记录留档不删。", False),
        ("【提交前自查】能出示带时间戳的第1轮截图吗？第2轮是否在截图之后填的？置信度是否都填了 1–5？", False),
    ]
    for i, (t, b) in enumerate(lines, 1):
        ws3.cell(i, 1, t).font = Font(name="微软雅黑", size=13 if b else 10, bold=b, color="1F3864")
        ws3.cell(i, 1).alignment = Alignment(wrap_text=True, vertical="top")
    ws3.column_dimensions["A"].width = 150

    OUT_XLSX.parent.mkdir(exist_ok=True)
    wb.save(OUT_XLSX)
    from collections import Counter
    print("盲测 20 条：", len(pack), "| 真值分布：", Counter(k[4] for k in key), "| 题号顺序（真值）:", "".join(str(k[4]) for k in key))
    print("模型判爆：", sum(s[2] for s in scores), "/20")
    print("写出：", OUT_PACK.name, OUT_SCORE.name, OUT_KEY.name, "|", OUT_XLSX, OUT_XLSX.stat().st_size, "字节")


if __name__ == "__main__":
    main()

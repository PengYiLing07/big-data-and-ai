# -*- coding: utf-8 -*-
"""生成 20 条盲测判断 Excel 表，把「要判断的问题」醒目标注出来。

题目数据来自 data/盲测包_20条匿名样本.csv（与真源、算分脚本同口径），
不含真实标签与模型概率；填写列全空，供本人逐条判断。
"""
import csv
from pathlib import Path

import openpyxl
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

BASE = Path(__file__).parent
PACK = BASE / "data" / "盲测包_20条匿名样本.csv"
OUT = BASE / "data" / "盲测判断表_20条_本人填写.xlsx"

# 只读题目列，绝不引入标签/概率
Q_COLS = ["匿名编号", "标题", "简介(前80字)", "账号此前历史档", "发布季度"]
HEADERS = Q_COLS + [
    "人工独立判断(1爆/0非)",
    "耗时(秒)",
    "看模型建议后重判(1/0)",
    "盲信偏差或纠偏说明",
]

BLUE = "4472C4"
GREEN = "548235"
ORANGE = "C55A11"
F_TITLE = "1F3864"
F_QUESTION = "FFF2CC"
F_STEP1 = "E2EFDA"
F_STEP2 = "FCE4D6"
F_QDATA = "EAF0F6"

thin = Side(style="thin", color="BFBFBF")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)


def band(ws, row, text, fill_rgb, font_color="1F3864", height=46, size=11):
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=9)
    c = ws.cell(row, 1, text)
    c.fill = PatternFill("solid", fgColor=fill_rgb)
    c.font = Font(name="微软雅黑", bold=True, size=size, color=font_color)
    c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True, indent=1)
    for col in range(1, 10):
        ws.cell(row, col).border = BORDER
    ws.row_dimensions[row].height = height


def main():
    with PACK.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 20, f"盲测包应为 20 条，实得 {len(rows)}"

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "盲测判断表"
    ws.sheet_view.showGridLines = True

    # 行1：总标题
    band(ws, 1, "阴阳师视频选题 · 20 条盲测判断表（先纯人工，后看模型）",
         F_TITLE, font_color="FFFFFF", height=30, size=14)

    # 行2：核心问题（最醒目）
    band(ws, 2,
         "【你要判断的核心问题】只看「标题 / 简介(前80字) / 账号此前历史档 / 发布季度」，"
         "凭你作为阴阳师玩家 + 剪辑实习生的直觉回答：这条选题发布后，会不会成为高传播（爆款）作品？"
         "会 → 填 1；不会 → 填 0。",
         F_QUESTION, font_color="7F6000", height=54, size=11)

    # 行3：步骤一提问
    band(ws, 3,
         "【步骤一 · 现在就答这个问题】逐条在绿色「人工独立判断」列填 1 或 0，并在「耗时(秒)」列如实记时。"
         "20 条全部判完并截图留证之前，绝对不要看模型建议或评测结果。",
         F_STEP1, font_color="375623", height=44, size=10.5)

    # 行4：步骤二提问
    band(ws, 4,
         "【步骤二 · 截图后再答这个问题】打开「盲测包_模型建议对照_步骤一完成后再打开.csv」，"
         "在橙色「看模型建议后重判」列填 1 或 0，并在「盲信偏差或纠偏说明」列至少写 1 例"
         "（写编号 + 模型概率 + 理由：原本判对却跟模型改错＝盲信偏差；模型判错经你修正＝人工纠偏）。",
         F_STEP2, font_color="833C0C", height=54, size=10.5)

    # 行5：表头
    header_colors = [BLUE] * 5 + [GREEN, GREEN, ORANGE, ORANGE]
    for c, (name, rgb) in enumerate(zip(HEADERS, header_colors), 1):
        cell = ws.cell(5, c, name)
        cell.fill = PatternFill("solid", fgColor=rgb)
        cell.font = Font(name="微软雅黑", bold=True, size=10, color="FFFFFF")
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER
    ws.row_dimensions[5].height = 42

    # 表头批注：把每一列「要回答的问题」写成问句
    notes = {
        6: "问题①（步骤一）：只看左边4列信息，凭直觉判断这条选题会不会成为爆款？会填1，不会填0。先看模型会污染结果。",
        7: "问题②（步骤一）：判断这一条用了多少秒？手机计时如实填数字，不用凑数。",
        8: "问题③（步骤二）：看完模型建议概率（≥30%视为模型判1）后，你还坚持原判断吗？最终判断填1或0。",
        9: "问题④（步骤二）：至少写 1 例——盲信偏差（原本判对，跟模型改错）或人工纠偏（模型判错，你改对），格式：编号+模型概率+理由。",
    }
    for col, txt in notes.items():
        cm = Comment(txt, "盲测指引")
        cm.width, cm.height = 320, 110
        ws.cell(5, col).comment = cm

    # 行6~25：20 条题目 + 4 个空白填写列
    for i, r in enumerate(rows):
        row = 6 + i
        for c, key in enumerate(Q_COLS, 1):
            v = r.get(key, "")
            if key == "简介(前80字)":
                v = v[:80]
            cell = ws.cell(row, c, v)
            cell.fill = PatternFill("solid", fgColor=F_QDATA)
            cell.alignment = Alignment(vertical="center", wrap_text=True,
                                       horizontal="center" if c in (1, 4, 5) else "left")
        for c in range(6, 10):
            cell = ws.cell(row, c, None)
            cell.fill = PatternFill("solid", fgColor=(F_STEP1 if c in (6, 7) else F_STEP2))
            cell.alignment = Alignment(vertical="center", horizontal="center", wrap_text=True)
        for c in range(1, 10):
            ws.cell(row, c).border = BORDER
            ws.cell(row, c).font = Font(name="微软雅黑", size=10)
        ws.row_dimensions[row].height = 44

    # 下拉 1/0
    for rng in ("F6:F25", "H6:H25"):
        dv = DataValidation(type="list", formula1='"1,0"', allow_blank=True)
        dv.error = "只能填 1（会爆）或 0（不会）"
        dv.errorTitle = "填写不规范"
        dv.showErrorMessage = True
        ws.add_data_validation(dv)
        dv.add(rng)

    widths = {"A": 10, "B": 46, "C": 52, "D": 14, "E": 10,
              "F": 17, "G": 11, "H": 18, "I": 32}
    for col, w in widths.items():
        ws.column_dimensions[col].width = w
    ws.freeze_panes = "C6"
    ws.auto_filter.ref = "A5:I25"
    ws.print_title_rows = "1:5"

    # 填写说明 sheet
    ins = wb.create_sheet("填写说明")
    ins.column_dimensions["A"].width = 108
    lines = [
        "20 条纯人工 vs 模型辅助盲测 · 填写说明",
        "",
        "【你要回答的只有一个问题】只看题目信息，判断这条选题发布后会不会成为爆款（高传播）作品：会＝1，不会＝0。",
        "【重要】本表只含题目，不含真实标签、不含模型概率。真值与模型概率在另处，步骤一完成后才能看。",
        "",
        "步骤一 · 纯人工独立判断（先不要看任何模型输出）",
        "1. 只看「标题 / 简介前80字 / 账号此前历史档 / 发布季度」，凭你作为阴阳师玩家与剪辑实习生的直觉，",
        "   逐条回答『这条会不会成为高传播作品』，在绿色「人工独立判断(1爆/0非)」列填 1=会爆、0=不会。",
        "2. 手机计时，如实填「耗时(秒)」，不用凑数。",
        "3. 此阶段绝对不要打开「盲测包_模型建议对照_步骤一完成后再打开.csv」，也不要看评测结果文件。",
        "4. 填完截图留存带时间戳的原始凭证（腾讯文档历史记录 / Excel 带任务栏时钟 / 手写拍照，三选一）。",
        "",
        "步骤二 · 再看模型建议重判",
        "5. 20 条全部独立判完并截图后，才打开「盲测包_模型建议对照_步骤一完成后再打开.csv」。",
        "6. 对照模型建议概率（≥30% 视为模型建议判 1），回答『看了模型建议后我最终判 1 还是 0』，填橙色列。",
        "7. 至少写 1 例「盲信偏差」或「人工纠偏」到「盲信偏差或纠偏说明」：写编号 + 模型概率 + 理由。",
        "   - 盲信偏差：原本判对，跟模型反而判错；  人工纠偏：模型判错，你坚持/修正为正确判断。",
        "8. 再截图留存带时间戳凭证。",
        "",
        "步骤三 · 交给我一键算分",
        "9. 把填好的本 Excel 发我，我把 4 列同步进盲测包后跑「盲测算分.py」，用真实标签算纯人工 vs",
        "   重判的准确率、耗时变化，自动找出盲信/纠偏案例，填进 MODEL_CARD.md 第 5 节与作业说明；",
        "   本表不做任何代判、不代填凭证。",
        "",
        "提交前自查：能否出示带时间戳原始截图？能否说出至少 1 例模型带偏我 / 我纠正模型？耗时是否如实？",
    ]
    for i, line in enumerate(lines, 1):
        c = ins.cell(i, 1, line)
        c.font = Font(name="微软雅黑", size=11,
                      bold=(i == 1 or line.startswith(("【", "步骤", "提交前"))),
                      color=("1F3864" if i == 1 else "000000"))
        c.alignment = Alignment(vertical="center", wrap_text=True)
        ins.row_dimensions[i].height = 24 if line else 12

    wb.save(OUT)
    print(f"已生成 {OUT.name}：20 条题目、4 个空白填写列、顶部问题横幅 + 列批注")


if __name__ == "__main__":
    main()

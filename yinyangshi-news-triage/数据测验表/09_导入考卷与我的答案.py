# -*- coding: utf-8 -*-
"""数据测验表 · 09 导入脚本：从两轮盲测卷 Excel 生成 01 考卷 + 02 我的答案（密封）

读取：
  数据表/盲测卷_20条_1比1_两轮.xlsx   （第1轮 纯人工 / 第2轮 模型辅助）
写出：
  01_考卷_给AI作答.csv          （只有题面，供 AI 作答）
  02_我的答案_密封.csv          （我的第1轮/第2轮答案、置信度、理由、是否改判、时间）

两处本人确认的笔误更正（2026-12-31 17:45 本人确认）：
  M08 第1轮 0 → 1（理由「活动福利，玩家比较关心」+置信度 5，第2轮判 1 且「改判=否」）
  M19 第1轮 0 → 1（本人指出填错；第2轮判 1 且「改判=否」）
原始截图状态另存 数据表/留存_第2轮已填原始快照_20261231_1744.xlsx / 留存_第1轮已填快照_20261231_1725.xlsx
"""
import csv
from pathlib import Path

import openpyxl

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
# 仓库里在 数据表/，提交包里在 盲测原始凭证/ —— 两处都找
_X1 = ROOT / "数据表" / "盲测卷_20条_1比1_两轮.xlsx"
_X2 = ROOT / "盲测原始凭证" / "20条盲测卷_两轮（我填的原始卷）.xlsx"
XLSX = _X1 if _X1.exists() else _X2

FIX = {"M08": (1, "第1轮笔误 0→1（本人 2026-12-31 确认）"),
       "M19": (1, "第1轮笔误 0→1（本人 2026-12-31 确认）")}


def main():
    wb = openpyxl.load_workbook(XLSX, data_only=True)
    ws1 = wb["第1轮 纯人工"]
    ws2 = wb["第2轮 模型辅助"]

    # 起止时间：表内已填则用表内值；未填则按本人 17:15/17:25 与 17:33/17:44 的任务栏截图补记
    t1 = f"2026-12-31 {ws1['D6'].value or '17:15'}–{ws1['D7'].value or '17:25'}"
    t2 = f"2026-12-31 {ws2['D6'].value or '17:33'}–{ws2['D7'].value or '17:44'}"

    exam_rows, mine_rows = [], []
    for r in range(10, 30):
        mid = str(ws1.cell(r, 1).value).strip()
        title = str(ws1.cell(r, 2).value).strip()
        desc = str(ws1.cell(r, 3).value).strip()
        hist = str(ws1.cell(r, 4).value).strip()
        quarter = str(ws1.cell(r, 5).value).strip()
        y1 = int(ws1.cell(r, 6).value)
        conf = int(ws1.cell(r, 7).value)
        why1 = (ws1.cell(r, 8).value or "").strip()

        y2 = int(ws2.cell(r, 8).value) if ws2.cell(r, 8).value is not None else y1
        changed = str(ws2.cell(r, 9).value or "").strip()
        why2 = str(ws2.cell(r, 10).value or "").strip()

        note = ""
        if mid in FIX:
            y1 = FIX[mid][0]
            note = FIX[mid][1]

        exam_rows.append({"题号": mid, "标题": title, "简介(前80字)": desc,
                          "账号此前历史档": hist, "发布季度": quarter})
        mine_rows.append({
            "题号": mid,
            "我的答案(1爆/0非)": y1,
            "第1轮置信度(1-5)": conf,
            "第1轮一句话理由": why1,
            "第2轮重判(1爆/0非)": y2,
            "是否改判": changed if changed else ("是" if y2 != y1 else "否"),
            "改判理由": why2,
            "第1轮作答方式": "本人独立盲判（纯人工，只看题面四列，未看任何模型分数）",
            "第1轮作答时间": t1,
            "第2轮作答方式": "看完分类器概率与建议后重判（阈值 0.50）",
            "第2轮作答时间": t2,
            "更正备注": note,
        })

    with (BASE / "01_考卷_给AI作答.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(exam_rows[0].keys()))
        w.writeheader()
        w.writerows(exam_rows)
    with (BASE / "02_我的答案_密封.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(mine_rows[0].keys()))
        w.writeheader()
        w.writerows(mine_rows)

    print(f"01 考卷 {len(exam_rows)} 行；02 我的答案 {len(mine_rows)} 行")
    print("第1轮判爆:", sum(x["我的答案(1爆/0非)"] for x in mine_rows),
          "第2轮判爆:", sum(x["第2轮重判(1爆/0非)"] for x in mine_rows))
    print("改判:", [x["题号"] for x in mine_rows if x["是否改判"] == "是"])


if __name__ == "__main__":
    main()

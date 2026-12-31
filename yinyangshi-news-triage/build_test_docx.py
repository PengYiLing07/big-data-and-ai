# -*- coding: utf-8 -*-
"""生成《数据测验表_最终结果》Word 版（20 题 1:1 平衡题包：考卷 → 我的两轮答案 → AI 作答 → 独立判卷）。

数据全部由 数据测验表/05_判卷程序.py 写到 06/07/08；
本脚本只读 06_逐条判卷表.csv / 07_最终准确率汇总.csv，排版成 docx，不手写核心数字。
"""
import csv
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

BASE = Path(__file__).resolve().parent
DT = BASE / "数据测验表"
OUT = DT / "数据测验表_最终结果.docx"

NAVY = RGBColor(0x0F, 0x3D, 0x5E)
GRAY = RGBColor(0x4B, 0x55, 0x63)


def set_font(run, size=10.5, bold=False, color=None):
    run.font.name = "微软雅黑"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
    run.font.size = Pt(size)
    run.font.bold = bold
    if color is not None:
        run.font.color.rgb = color


def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hexcolor)
    tcPr.append(shd)


def table(doc, header, rows, widths, size=8.5):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, h in enumerate(header):
        c = t.rows[0].cells[j]
        c.text = ""
        set_font(c.paragraphs[0].add_run(str(h)), size, True, RGBColor(0xFF, 0xFF, 0xFF))
        shade(c, "0F3D5E")
    for r in rows:
        cells = t.add_row().cells
        for j, v in enumerate(r):
            cells[j].text = ""
            set_font(cells[j].paragraphs[0].add_run(str(v)), size)
    for row in t.rows:
        for j, w in enumerate(widths):
            row.cells[j].width = Cm(w)
    return t


def cut(s, n):
    return s if len(s) <= n else s[:n] + "…"


def main():
    items = list(csv.DictReader((DT / "06_逐条判卷表.csv").open(encoding="utf-8-sig")))
    summary = list(csv.DictReader((DT / "07_最终准确率汇总.csv").open(encoding="utf-8-sig")))
    S = {r["指标"]: r["结果"] for r in summary}

    doc = Document()
    sec = doc.sections[0]
    sec.left_margin = sec.right_margin = Cm(1.6)
    sec.top_margin = sec.bottom_margin = Cm(1.5)

    p = doc.add_paragraph()
    set_font(p.add_run("数据测验表：考卷 → 我的两轮答案 → AI 作答 → 独立判卷"), 17, True, NAVY)
    p = doc.add_paragraph()
    set_font(p.add_run("《大数据与人工智能》分类器建模与评测 · 2026-12-31 · 1:1 平衡题包（10 爆 + 10 非）· 分类器本体未改动"), 9, False, GRAY)

    p = doc.add_paragraph()
    set_font(p.add_run(
        "分工：① 我先在 20 题盲测卷上做第1轮纯人工盲判（2026-12-31 17:15–17:25，未看任何模型分数，密封），"
        "再由本人看模型分数做第2轮重判（17:33–17:44）→ 02_我的答案_密封.csv；"
        "② AI 只看 20 题题面（01_考卷_给AI作答.csv，题号/标题/简介前80字/账号历史档/发布季度，无答案无概率），"
        "由 04_AI答题程序.py 只读考卷调 156 条 1:1 平衡版分类器（阈值 0.50）作答 → 03_AI作答_分类器.csv，程序不读我的答案；"
        "③ 另一个程序判卷：05_判卷程序.py（不调用分类器、不改数据）读 01/02/03 + 真值密钥（data/盲测包_20条_1比1_真值密钥.csv），"
        "写出 06/07/08。"), 10)

    p = doc.add_paragraph()
    set_font(p.add_run(
        "更正记录（本人 2026-12-31 17:45 确认）：第1轮 M08、M19 两题笔误，均 0 → 1；原始截图状态另存 数据表/留存_第2轮已填原始快照_20261231_1744.xlsx。"), 9, False, GRAY)

    p = doc.add_paragraph()
    set_font(p.add_run("一、最终结果（20 题，真值 10 爆 / 10 非，种子 20261231）"), 12.5, True, NAVY)

    table(doc,
          ["指标", "结果", "说明"],
          [[r["指标"], r["结果"], r["说明"]] for r in summary],
          [4.6, 3.2, 10.0], 8)

    p = doc.add_paragraph()
    set_font(p.add_run("二、20 题逐条判卷表（真值 / 第1轮 / 第2轮 / AI）"), 12.5, True, NAVY)

    table(doc,
          ["题号", "标题", "真值", "第1轮", "第2轮", "AI概率", "AI判断", "答错方(对真值)"],
          [[r["题号"], cut(r["标题"], 24), r["真值(1爆/0非)"],
            f'{r["我的第1轮答案"]}({r["第1轮对真值"]})',
            f'{r["我的第2轮答案"]}({r["第2轮对真值"]})',
            r["AI概率"], f'{r["AI判断(1爆/0非)"]}({r["AI对真值"]})',
            r["答错方（对真值）"]] for r in items],
          [0.9, 6.0, 0.9, 1.2, 1.2, 1.1, 1.2, 4.2], 8)

    k1 = S["AI 与我的第1轮 Cohen's κ"]
    k2 = S["AI 与我的第2轮 Cohen's κ"]
    p = doc.add_paragraph()
    set_font(p.add_run("三、结论"), 12.5, True, NAVY)
    for line in [
        f"我的第1轮（纯人工、密封、未看模型分数）：判爆 {S['我的第1轮（纯人工盲判，密封）：判爆数']}，对真值 {S['我的第1轮：对真值正确率']}（{summary[3]['说明']}）。",
        f"我的第2轮（看模型分数后重判）：判爆 {S['我的第2轮（看模型分数后重判）：判爆数']}，对真值 {S['我的第2轮：对真值正确率']}；第2轮改判 {S['第2轮改判情况']}。",
        f"AI 只读考卷作答：判爆 {S['AI作答：判爆数']}，对真值 {S['AI作答：对真值正确率']}；精确率 {S['AI作答：对真值精确率']}、召回率 {S['AI作答：对真值召回率']}、F1 {S['AI作答：对真值 F1']}、AUC {S['AI作答：对真值 AUC']}。",
        f"一致率：以第1轮为准则 AI 一致 {S['以我的第1轮为准则：AI 一致率']}（κ={k1}）；以第2轮为准则一致 {S['以我的第2轮为准则：AI 一致率']}（κ={k2}）。",
        "口径诚实标注：这 20 题取自训练分类器那 156 条平衡表的锁死测试集（词表含这 20 题统计），且第2轮本人看过模型分数，故 65.0% 属「与在线演示同口径」的卷面成绩，不是无泄漏泛化成绩；无泄漏成绩看 爆款概率分类器.py --eval（留一法 准确率 53.2% / AUC 0.659）。",
    ]:
        p = doc.add_paragraph()
        set_font(p.add_run("· " + line), 10)

    p = doc.add_paragraph()
    set_font(p.add_run("复现：python 数据测验表/09_导入考卷与我的答案.py → 04_AI答题程序.py → 05_判卷程序.py → python build_test_docx.py"), 9, False, GRAY)

    doc.save(OUT)
    print("已生成", OUT, OUT.stat().st_size, "字节")


if __name__ == "__main__":
    main()

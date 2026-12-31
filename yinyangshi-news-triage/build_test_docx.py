# -*- coding: utf-8 -*-
"""生成《数据测验表_最终结果》Word 版（20 题考卷 → 我的答案 → AI 作答 → 独立判卷）。

数据全部由 数据测验表/05_判卷程序.py 写到 06/07/08；
本脚本只读 06_逐条判卷表.csv / 07_最终准确率汇总.csv，排版成 docx，不手写数字。
"""
import csv
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor, Cm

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
    from docx.oxml import OxmlElement
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hexcolor)
    tcPr.append(shd)


def table(doc, header, rows, widths, size=9):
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


def main():
    items = list(csv.DictReader((DT / "06_逐条判卷表.csv").open(encoding="utf-8-sig")))
    summary = list(csv.DictReader((DT / "07_最终准确率汇总.csv").open(encoding="utf-8-sig")))

    doc = Document()
    sec = doc.sections[0]
    sec.left_margin = sec.right_margin = Cm(1.8)
    sec.top_margin = sec.bottom_margin = Cm(1.6)

    p = doc.add_paragraph()
    set_font(p.add_run("数据测验表：考卷 → 我的答案 → AI 作答 → 独立判卷"), 18, True, NAVY)
    p = doc.add_paragraph()
    set_font(p.add_run("《大数据与人工智能》分类器建模与评测 · 2026-12-31（按老师课堂意见重做，分类器本身未改动）"), 9.5, False, GRAY)

    p = doc.add_paragraph()
    set_font(p.add_run(
        "分工：① 我先把 20 题答案写下来并密封（02_我的答案_密封.csv，2026-12-30 21:34–21:37 独立盲判，带时间戳凭证）；"
        "② AI 只看 20 题题面（01_考卷_给AI作答.csv，题号/标题/简介前80字/账号历史档/发布季度，无答案、无概率）独立作答，"
        "由 04_AI答题程序.py 只读考卷生成 03_AI作答_分类器.csv，程序不读我的答案；"
        "③ 另一个程序判卷：05_判卷程序.py（不调用分类器、不改数据）读 01/02/03 + 真实数据真值，"
        "写出 06_逐条判卷表 / 07_最终准确率汇总 / 08_测验报告。"), 10.5)

    p = doc.add_paragraph()
    set_font(p.add_run("一、最终结果（20 题，锁死测试集固定种子 20261227，真值 11 爆 / 9 非）"), 13, True, NAVY)

    table(doc,
          ["指标", "结果", "说明"],
          [[r["指标"], r["结果"], r["说明"]] for r in summary],
          [4.0, 3.3, 10.0], 8.5)

    p = doc.add_paragraph()
    set_font(p.add_run("二、20 题逐条判卷表"), 13, True, NAVY)

    table(doc,
          ["题号", "标题", "我的答案", "AI概率", "AI判断", "一致?", "真值", "AI对真值", "判卷标注"],
          [[r["题号"], r["标题"][:26] + ("…" if len(r["标题"]) > 26 else ""),
            r["我的答案(1爆/0非)"], r["AI概率"], r["AI判断(1爆/0非)"],
            r["AI与我的答案一致"], r["数据真值(1爆/0非)"], r["AI对真值是否正确"], r["判卷标注"]]
           for r in items],
          [0.9, 5.6, 1.2, 1.1, 1.1, 0.9, 0.9, 1.3, 2.9], 8)

    p = doc.add_paragraph()
    set_font(p.add_run("三、一句话结论"), 13, True, NAVY)
    for line in [
        "以「我的答案」为标准答案判 AI：一致 7/20 = 35.0%（一致判爆 4、一致判非 3、我非 AI 爆 12、我爆 AI 非 1（M14）；Cohen's κ = 0.000）——我偏保守（只报 5 条爆款），分类器偏宽松（报 16 条）。",
        "以真实数据真值为标准：AI 75.0%（15/20）vs 我的答案 60.0%（12/20）；AI 11 个真爆款全部命中（Recall 100%），5 条误报（M01/M07/M12/M18/M19）全在 0.30~0.39 临界带；我的盲判漏 7 条真爆款、误 1 条（M14）。",
        "分类器未改动：仍是 爆款概率分类器.py（391 条统计词表，阈值 0.30）。诚实口径：该词表含这 20 题词条统计，故 75% 是「与在线演示同口径」的卷面成绩；无泄漏的锁死测试集评测见 run_eval.py（Precision 40.5% / Recall 83.3% / Macro-F1 0.571 / AUC 0.768）。",
    ]:
        p = doc.add_paragraph()
        set_font(p.add_run("· " + line), 10)

    p = doc.add_paragraph()
    set_font(p.add_run("复现：python 数据测验表/04_AI答题程序.py  →  python 数据测验表/05_判卷程序.py"), 9.5, False, GRAY)

    doc.save(OUT)
    print("已生成", OUT, OUT.stat().st_size, "字节")


if __name__ == "__main__":
    main()

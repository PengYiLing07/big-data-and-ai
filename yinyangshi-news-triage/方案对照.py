# -*- coding: utf-8 -*-
"""方案对照：同一批 60 条未用于改 prompt 的评论上，并列「AI 底稿 / 大模型分诊 / 朴素贝叶斯分类器」。

老师口径：「机器学习分类方案仅作对照，以大语言模型版为准」。
本脚本把两条技术路线放在同一批对照评论上，输出：
  - data/方案对照_分类器vs大模型.csv：逐条三方案标注 + 两两是否一致
  - data/方案对照简报.txt：两两一致率、混淆矩阵、分歧条目与诚实口径

【诚实口径（必读）】
  这 60 条来自 348 条训练主表（data/标注结果_多平台350条.csv），分类器是在同一批数据上训练的，
  因此「分类器 vs 底稿」的高一致率是「训练集内记忆」，不是泛化成绩，不能当分类器表现交。
  分类器的真实泛化表现看 新闻价值分类器.py --eval（分层 5 折交叉验证，准确率 80.5% / AUC 0.665）。
  本对照的价值在于展示「机器学习方案」与「大模型方案」在同一批材料上的输出形态与分歧，
  呼应老师「机器学习方案仅作对照」，而非给两者排名。

纯标准库，UTF-8 带 BOM 输出（WPS 打开中文不乱码）。
"""
import csv
from collections import Counter
from pathlib import Path

import 新闻价值分类器 as clf

DATA = Path(__file__).parent / "data"
TPL = DATA / "对照核验_模板.csv"
OUT_CSV = DATA / "方案对照_分类器vs大模型.csv"
OUT_TXT = DATA / "方案对照简报.txt"


def agree_rate(pairs):
    return sum(1 for a, b in pairs if a == b) / len(pairs) if pairs else 0.0


def confusion(pairs):
    """以「有」为正类，pairs=(基准, 对照)。"""
    tp = sum(1 for a, b in pairs if a == "有" and b == "有")
    fp = sum(1 for a, b in pairs if a == "无" and b == "有")
    fn = sum(1 for a, b in pairs if a == "有" and b == "无")
    tn = sum(1 for a, b in pairs if a == "无" and b == "无")
    return tp, fp, fn, tn


def main():
    with TPL.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    model = clf.NBClassifier(clf.load_rows())

    out = []
    for r in rows:
        lab, p, ev = model.predict(r["脱敏正文"])
        base = r["本人标注"].strip()
        llm = r["大模型输出"].strip()
        sig = "、".join(w for w, _ in ev if w in clf.SIGNAL_WORDS) or "无"
        out.append({
            "稳定编号": r["稳定编号"],
            "脱敏正文": r["脱敏正文"],
            "AI辅助底稿": base,
            "大模型分诊": llm,
            "朴素贝叶斯分类器": lab,
            "分类器P(有)": f"{p:.1%}",
            "命中信号词": sig,
            "底稿=大模型": "是" if base == llm else "否",
            "底稿=分类器": "是" if base == lab else "否",
            "大模型=分类器": "是" if llm == lab else "否",
            "三方案一致": "是" if base == llm == lab else "否",
        })

    fields = list(out[0].keys())
    with OUT_CSV.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(out)

    p_base_llm = [(r["AI辅助底稿"], r["大模型分诊"]) for r in out]
    p_base_clf = [(r["AI辅助底稿"], r["朴素贝叶斯分类器"]) for r in out]
    p_llm_clf = [(r["大模型分诊"], r["朴素贝叶斯分类器"]) for r in out]

    lines = []
    A = lines.append
    A("=" * 72)
    A("《阴阳师》评论新闻价值分诊 · 方案对照简报（机器学习 vs 大模型）")
    A("=" * 72)
    A(f"对照材料：{len(out)} 条未用于改 prompt 的评论（判「有」20 / 判「无」40，种子 20261224）")
    A("三方案：① AI 辅助底稿（标注人字段如实记为待本人复核） ② 大模型分诊（按 分诊prompt.txt 逐条输出）")
    A("         ③ 朴素贝叶斯分类器（新闻价值分类器.py，348 条主表训练）")
    A("")
    for name, pairs in [("底稿 vs 大模型", p_base_llm),
                        ("底稿 vs 分类器", p_base_clf),
                        ("大模型 vs 分类器", p_llm_clf)]:
        tp, fp, fn, tn = confusion(pairs)
        A(f"· {name}：一致率 {agree_rate(pairs):.1%}　"
          f"TP={tp} FP={fp} FN={fn} TN={tn}")
    same3 = sum(1 for r in out if r["三方案一致"] == "是")
    A(f"· 三方案完全一致：{same3}/{len(out)}（{same3/len(out):.1%}）")
    A("")
    A("-" * 72)
    A("【诚实口径（必读）】")
    A("-" * 72)
    A("1. 这 60 条全部来自 348 条训练主表，「底稿 vs 分类器」的高一致率是训练集内记忆，")
    A("   不是泛化成绩，不能当分类器表现写进作业。分类器真实泛化表现看：")
    A("   python 新闻价值分类器.py --eval（分层 5 折交叉验证：准确率 80.5% / ")
    A("   精确率 37.3% / 召回率 41.5% / F1 39.3% / AUC 0.665）。")
    A("2. 老师口径「机器学习分类方案仅作对照，以大语言模型版为准」：本对照展示两路线")
    A("   在同一批材料上的输出形态与分歧，不给两者排名、不替代人工核实。")
    A("3. 「AI 辅助底稿」与「大模型输出」均为 AI 辅助产物，非学生本人独立标注；")
    A("   单人口径下不计算两人一致率，红线「有跟进价值 ≠ 已证实事实」不变。")
    A("")
    A("-" * 72)
    A("三方案分歧条目（底稿 / 大模型 / 分类器 不全一致）")
    A("-" * 72)
    diff = [r for r in out if r["三方案一致"] == "否"]
    A(f"共 {len(diff)} 条：")
    for r in diff:
        A(f"  [{r['稳定编号']}] 底稿={r['AI辅助底稿']} / 大模型={r['大模型分诊']} / "
          f"分类器={r['朴素贝叶斯分类器']}({r['分类器P(有)']})")
        A(f"     {r['脱敏正文'].replace(chr(10), ' ')[:100]}")
    A("")
    A("【复现】python 方案对照.py")
    A("【逐条明细】data/方案对照_分类器vs大模型.csv")

    OUT_TXT.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    print(f"\n已写入 {OUT_CSV.name} 与 {OUT_TXT.name}")


if __name__ == "__main__":
    main()

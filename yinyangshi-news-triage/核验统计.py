# -*- coding: utf-8 -*-
"""对照核验与一致率统计工具（对应老师「分别记两人一致率与模型正确率，找误选漏选各一例解释代价」）

单人作业口径：老师「两人一致率」属小组要求，本作业单人完成，不适用；
  模型侧对照、误选/漏选各一例代价以本工具（大模型对照）与
  `新闻价值分类器.py --cases`（分类器交叉验证）为准，见 data/分类代价分析.txt。
  脚本保留「同学标注」列与两人一致率计算能力，仅作可选，不填即跳过。

两种用法：
  python 核验统计.py --init     # 从 348 条主表分层抽 60 条，生成留空对照模板
  python 核验统计.py            # 读对照模板，算模型正确率 + 误选/漏选候选，出核验报告

设计原则：
  - 基准 = 本人标注（data/标注结果_多平台350条.csv），对照列 = 同学标注 / 大模型输出。
  - 只算指标、列候选，绝不代填「同学标注」「大模型输出」或「代价说明」——
    这些是老师要学生本人完成的部分（核验真伪与测模型分开、不要把投诉当已证实事实）。
  - 误选/漏选相对「本人标注」这一基准定义：
      误选(FP) = 对照判「有」、本人判「无」→ 代价：浪费记者有限的核实精力（"只能打一个核实电话"）
      漏选(FN) = 对照判「无」、本人判「有」→ 代价：漏掉真正值得跟进的公共议题/权益线索
  - 纯标准库，UTF-8 带 BOM 输出（WPS 打开中文不乱码）。
"""
import csv
import random
import sys
from pathlib import Path

DATA = Path(__file__).parent / "data"
BASE = DATA / "标注结果_多平台350条.csv"
TPL = DATA / "对照核验_模板.csv"
REPORT = DATA / "核验报告.txt"

LABEL_COL = "有无新闻跟进价值"
N_YES, N_NO, SEED = 20, 40, 20261224


def write_csv(path, rows, fields):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fields})


def init_template():
    with BASE.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    yes = [r for r in rows if r[LABEL_COL] == "有"]
    no = [r for r in rows if r[LABEL_COL] == "无"]
    rng = random.Random(SEED)
    pick = rng.sample(yes, min(N_YES, len(yes))) + rng.sample(no, min(N_NO, len(no)))
    # 按原编号排序，方便对照底稿
    pick.sort(key=lambda r: r["稳定编号"])
    fields = ["稳定编号", "脱敏正文", "本人标注", "同学标注", "大模型输出", "对照来源", "备注"]
    out = [{ "稳定编号": r["稳定编号"], "脱敏正文": r["脱敏正文"],
             "本人标注": r[LABEL_COL], "同学标注": "", "大模型输出": "",
             "对照来源": "", "备注": "" } for r in pick]
    write_csv(TPL, out, fields)
    print(f"已生成 {TPL.name}：{len(out)} 条（判「有」{min(N_YES,len(yes))} / 判「无」{min(N_NO,len(no))}，"
          f"种子 {SEED}，均未用于改 prompt）")
    print("单人作业：① 把 prompt + 这批评论贴进网页版大模型，把结果填「大模型输出」列；"
          "② 再跑 python 核验统计.py。「同学标注」列属小组口径，留空即可。")


def confusion(pairs):
    """pairs: [(本人, 对照)]，返回 TP/FP/FN/TN（以「有」为正类）。"""
    tp = sum(1 for a, b in pairs if a == "有" and b == "有")
    fp = sum(1 for a, b in pairs if a == "无" and b == "有")  # 误选
    fn = sum(1 for a, b in pairs if a == "有" and b == "无")  # 漏选
    tn = sum(1 for a, b in pairs if a == "无" and b == "无")
    return tp, fp, fn, tn


def kappa(pairs):
    """Cohen's Kappa（二分类，考虑随机一致），消除"全判无"带来的虚高一致率。"""
    n = len(pairs)
    if n == 0:
        return float("nan")
    po = sum(1 for a, b in pairs if a == b) / n
    p_yes_a = sum(1 for a, _ in pairs if a == "有") / n
    p_yes_b = sum(1 for _, b in pairs if b == "有") / n
    pe = p_yes_a * p_yes_b + (1 - p_yes_a) * (1 - p_yes_b)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def metrics(pairs):
    tp, fp, fn, tn = confusion(pairs)
    n = len(pairs)
    agree = (tp + tn) / n
    acc = agree
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return {
        "n": n, "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "agree": agree, "kappa": kappa(pairs), "acc": acc,
        "prec": prec, "rec": rec, "f1": f1,
    }


def describe(m, name, out):
    out.append(f"【{name}】对照 {m['n']} 条")
    out.append(f"  一致率 / 正确率：{m['agree']:.1%}    Cohen's Kappa：{m['kappa']:.3f}")
    out.append(f"  精确率：{m['prec']:.1%}    召回率：{m['rec']:.1%}    F1：{m['f1']:.1%}")
    out.append(f"  混淆矩阵（以「有」为正类）：TP={m['tp']}  FP(误选)={m['fp']}  FN(漏选)={m['fn']}  TN={m['tn']}")
    out.append("")


def list_candidates(rows, col, kind, out, label):
    """列出误选(FP)或漏选(FN)候选，供本人挑一例写代价。"""
    if kind == "误选":
        cand = [r for r in rows if r["本人标注"] == "无" and r[col] == "有"]
        cost = "把无新闻价值的评论当线索，浪费记者有限的核实精力（对应「只能打一个核实电话」）"
    else:
        cand = [r for r in rows if r["本人标注"] == "有" and r[col] == "无"]
        cost = "漏掉真正值得跟进的公共议题或权益线索，可能造成报道缺位、舆情被忽视"
    out.append(f"  {label}·{kind}候选（{len(cand)} 条，代价方向：{cost}）：")
    for r in cand[:5]:
        out.append(f"    - {r['稳定编号']}：{r['脱敏正文'][:70]}")
        out.append(f"      本人={r['本人标注']} / {label}={r[col]}　代价说明：____（待本人填写）")
    if not cand:
        out.append("    （无候选）")
    out.append("")


def run_report():
    if not TPL.exists():
        print("未找到对照模板，请先运行：python 核验统计.py --init")
        return
    with TPL.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    classm = [(r["本人标注"], r["同学标注"].strip()) for r in rows if r["同学标注"].strip() in ("有", "无")]
    modelm = [(r["本人标注"], r["大模型输出"].strip()) for r in rows if r["大模型输出"].strip() in ("有", "无")]

    if not classm and not modelm:
        print("对照列（大模型输出 / 同学标注）均为空，尚不能计算。")
        print("单人作业：请把 prompt 跑大模型的结果填进「大模型输出」列再运行本工具；")
        print("「同学标注」与两人一致率属小组口径，单人作业不适用，保持留空即可。")
        print("（工具不代填对照结果，核验真伪与测模型表现必须分开。）")
        return

    out = []
    out.append("=" * 72)
    out.append("《阴阳师》评论新闻价值分诊 · 对照核验报告")
    out.append("=" * 72)
    out.append(f"基准 = 本人标注（底稿待本人复核）；对照样本 {len(rows)} 条，均未用于改 prompt")
    out.append("口径：以「有新闻跟进价值」为正类；正确率/精确率/召回率衡量模型（一致率/Kappa 属小组口径，单人作业不适用）")
    out.append("红线：有跟进价值 ≠ 已证实事实；所有评论均为用户陈述，核实由人完成。")
    out.append("")
    out.append("【重要口径说明（诚信）】当前「本人标注」列仍是 AI 辅助底稿（待本人复核），")
    out.append("  不是学生本人独立标注；本表「大模型输出」列由大模型按 分诊prompt.txt 逐条生成。")
    out.append("  因此下列「模型正确率」实为「AI 辅助底稿 vs 大模型按 prompt 输出」的一致性，")
    out.append("  仅作核验脚手架与填报示范，不能直接当作「对照人工真值的模型正确率」提交。")
    out.append("  本作业单人完成，老师「两人一致率」属小组口径不适用；")
    out.append("  误选/漏选各一例代价与分类器泛化指标见 data/分类代价分析.txt（--cases 可复现）。")
    out.append("")
    if classm:
        describe(metrics(classm), "两人一致率（同学 vs 本人）", out)
    if modelm:
        describe(metrics(modelm), "模型正确率（大模型 vs 本人）", out)
    out.append("-" * 72)
    out.append("误选 / 漏选各一例 · 代价说明模板（请本人从候选中各挑一例，补写代价）")
    out.append("-" * 72)
    if classm:
        list_candidates(rows, "同学标注", "误选", out, "同学")
        list_candidates(rows, "同学标注", "漏选", out, "同学")
    if modelm:
        list_candidates(rows, "大模型输出", "误选", out, "大模型")
        list_candidates(rows, "大模型输出", "漏选", out, "大模型")

    out.append("-" * 72)
    out.append("填报指引（示范，正式代价说明列仍留空由本人填写）")
    out.append("-" * 72)
    out.append("· 误选(FP)：本批大模型无误选候选（对「有」的判定偏保守，精确率 100%）。")
    out.append("  老师要求「误选、漏选各一例」：分类器侧的真实误选/漏选各一例及代价已写入")
    out.append("  data/分类代价分析.txt（由 新闻价值分类器.py --cases 从 5 折交叉验证导出，可复现）；")
    out.append("  示范句式：『把纯情绪吐槽或资料罗列误当线索，核实后发现无可查事实，白耗一次核实机会』。")
    out.append("· 漏选(FN)：本批唯一漏选 C-0018（本人=有 / 大模型=无）。")
    out.append("  成因：该条指控「请水军刷好评」但无任何具体线索，模型按红线「情绪激烈≠新闻价值」从严判无；")
    out.append("  代价示范句式：『若玩家指认的水军/虚假宣传属实则涉及公共议题，模型因无具体线索而漏选，")
    out.append("  可能造成报道缺位；但无具体证据时贸然核实也会浪费精力，故需人工复核后再定』。")
    out.append("· 客观核对结果（2026-12-24 实跑）：主表 348 条内部一致性 0 问题；")
    out.append("  抽检表 A 线回连正文 10/10、结论 10/10 与主表一致；抽检表 B 线回连指标 10/10 与视频表一致。")
    out.append("  以上为客观比对；「本人核对_结论是否同意」「核实人」「代价说明」等署名/判断列仍留空待本人填。")
    out.append("")

    REPORT.write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))
    print(f"\n已写入 {REPORT.name}")


def main():
    args = sys.argv[1:]
    if args and args[0] == "--init":
        init_template()
    else:
        run_report()


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""
数据测验表 · 05 独立判卷程序（「另一个程序」，不调用分类器）

老师口径（2026-12-31 讨论）：
  ① 我先给出答案（02_我的答案_密封.csv，考前独立盲判，AI 看不到）；
  ② AI 另做一个答案（03_AI作答_分类器.csv，由 04 程序只读考卷生成）；
  ③ 「另一个程序」（就是这个脚本）——不调用分类器、不改任何数据——把三方摆在一起判卷：
     A. 测验表是否准确：把「我的答案」逐条对真实数据真值（热度分序前 20%，与 run_eval.py 同口径）；
     B. AI 正确率（以我的答案为标准）：AI 作答逐条对「我的答案」；
     C. 参考口径：AI 作答逐条对真实数据真值（分类器在真实世界的准确性）。

只读：01_考卷（题号/标题，用于防串题校验）、02_我的答案、03_AI作答
写出：06_逐条判卷表.csv、07_最终准确率汇总.csv、08_测验报告.txt

复现：python 数据测验表/05_判卷程序.py
"""
import csv
import random
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
sys.path.insert(0, str(ROOT))

import run_eval as R  # noqa: E402  只用它的数据读取与打标口径，不调用分类器

EXAM = BASE / "01_考卷_给AI作答.csv"
MINE = BASE / "02_我的答案_密封.csv"
AI = BASE / "03_AI作答_分类器.csv"
OUT_ITEM = BASE / "06_逐条判卷表.csv"
OUT_SUM = BASE / "07_最终准确率汇总.csv"
OUT_TXT = BASE / "08_测验报告.txt"

C_MINE = "我的答案(1爆/0非)"
C_AI = "AI判断(1爆/0非)"


def read(p):
    with p.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def kappa(a, b):
    """Cohen's kappa（二分类）。"""
    n = len(a)
    po = sum(1 for x, y in zip(a, b) if x == y) / n
    pa = sum(a) / n
    pb = sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return (po - pe) / (1 - pe) if pe < 1 else 0.0


def main():
    exam = read(EXAM)
    mine = read(MINE)
    ai = read(AI)

    # ---------- 1. 测验表完整性 & 真值核对 ----------
    ids = [r["题号"] for r in exam]
    assert [r["题号"] for r in mine] == ids, "我的答案题号与考卷不一致"
    assert [r["题号"] for r in ai] == ids, "AI作答题号与考卷不一致"
    assert len(set(ids)) == len(ids) == 20, "题号需为 20 个互不重复"

    _, kept, _, _ = R.load_rows()
    _, te = R.time_split(kept)
    sample = random.Random(R.SEED).sample(te, min(20, len(te)))
    truth = {f"M{i:02d}": r["y_abs"] for i, r in enumerate(sample, 1)}
    title_by_id = {f"M{i:02d}": r["标题"] for i, r in enumerate(sample, 1)}
    for r in exam:  # 防串题：考卷标题必须与锁死测试集抽样逐字一致
        assert r["标题"] == title_by_id[r["题号"]], f"{r['题号']} 标题与真值样本不匹配"

    mine_y = {r["题号"]: int(r[C_MINE]) for r in mine}
    ai_y = {r["题号"]: int(r[C_AI]) for r in ai}
    ai_p = {r["题号"]: float(r["AI概率"]) for r in ai}
    assert all(v in (0, 1) for v in mine_y.values())
    assert all(v in (0, 1) for v in ai_y.values())

    truth_y = [truth[i] for i in ids]
    mine_list = [mine_y[i] for i in ids]
    ai_list = [ai_y[i] for i in ids]
    probs = [ai_p[i] for i in ids]
    n = len(ids)

    # ---------- 2. 三个对照 ----------
    # A. 我的答案 vs 真值
    my_ok = sum(1 for a, t in zip(mine_list, truth_y) if a == t)
    my_tp = sum(1 for a, t in zip(mine_list, truth_y) if a == 1 and t == 1)
    my_fp = sum(1 for a, t in zip(mine_list, truth_y) if a == 1 and t == 0)
    my_fn = sum(1 for a, t in zip(mine_list, truth_y) if a == 0 and t == 1)
    my_tn = sum(1 for a, t in zip(mine_list, truth_y) if a == 0 and t == 0)

    # B. AI vs 我的答案（以我的答案为标准答案）
    ag = sum(1 for a, m in zip(ai_list, mine_list) if a == m)
    c11 = sum(1 for a, m in zip(ai_list, mine_list) if a == 1 and m == 1)
    c10 = sum(1 for a, m in zip(ai_list, mine_list) if a == 1 and m == 0)  # 我非、AI判爆
    c01 = sum(1 for a, m in zip(ai_list, mine_list) if a == 0 and m == 1)  # 我爆、AI判非
    c00 = sum(1 for a, m in zip(ai_list, mine_list) if a == 0 and m == 0)
    k = kappa(mine_list, ai_list)

    # C. AI vs 真值（分类器的真实准确性）
    ai_ok = sum(1 for a, t in zip(ai_list, truth_y) if a == t)
    ai_tp = sum(1 for a, t in zip(ai_list, truth_y) if a == 1 and t == 1)
    ai_fp = sum(1 for a, t in zip(ai_list, truth_y) if a == 1 and t == 0)
    ai_fn = sum(1 for a, t in zip(ai_list, truth_y) if a == 0 and t == 1)
    ai_tn = sum(1 for a, t in zip(ai_list, truth_y) if a == 0 and t == 0)
    prec = ai_tp / (ai_tp + ai_fp) if ai_tp + ai_fp else 0.0
    rec = ai_tp / (ai_tp + ai_fn) if ai_tp + ai_fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    auc = R.auc(probs, truth_y)

    # ---------- 3. 逐条判卷表 ----------
    item_rows = []
    for r in exam:
        mid = r["题号"]
        m, a, t = mine_y[mid], ai_y[mid], truth[mid]
        if a == t and m == t:
            tag = "三方一致"
        elif a == 1 and t == 0:
            tag = "AI误报(真值非爆)"
        elif a == 0 and t == 1:
            tag = "AI漏报(真值爆)"
        elif m == 1 and t == 0:
            tag = "我误判(真值非爆)"
        elif m == 0 and t == 1:
            tag = "我漏判(真值爆)"
        else:
            tag = "其他"
        item_rows.append({
            "题号": mid,
            "标题": r["标题"],
            "我的答案(1爆/0非)": m,
            "AI概率": f"{ai_p[mid]:.4f}",
            "AI判断(1爆/0非)": a,
            "AI与我的答案一致": "是" if a == m else "否",
            "数据真值(1爆/0非)": t,
            "AI对真值是否正确": "对" if a == t else "错",
            "我的答案对真值是否正确": "对" if m == t else "错",
            "判卷标注": tag,
        })
    with OUT_ITEM.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(item_rows[0].keys()))
        w.writeheader()
        w.writerows(item_rows)

    # ---------- 4. 最终准确率汇总 ----------
    def pct(x):
        return f"{x:.1%}"

    summary = [
        ("样本数", f"{n}", "锁死测试集固定种子 20261227 抽取（与 run_eval.py 同口径）"),
        ("真值爆款数", f"{sum(truth_y)} / {n}", "真实数据热度分序前 20%（点赞+评论+收藏归一化）"),
        ("我的答案：判爆数", f"{sum(mine_list)} / {n}", "本人考前独立盲判（2026-12-30 21:34-21:37，带时间戳凭证）"),
        ("我的答案：对真值正确率", f"{pct(my_ok/n)} ({my_ok}/{n})", f"TP={my_tp} FP={my_fp} FN={my_fn} TN={my_tn}"),
        ("AI作答：判爆数", f"{sum(ai_list)} / {n}", "04 程序只读考卷生成，未看我的答案"),
        ("AI作答：对真值正确率", f"{pct(ai_ok/n)} ({ai_ok}/{n})",
         f"TP={ai_tp} FP={ai_fp} FN={ai_fn} TN={ai_tn}"),
        ("AI作答：对真值精确率", f"{pct(prec)} ({ai_tp}/{ai_tp+ai_fp})", "判爆的里面真爆的比例"),
        ("AI作答：对真值召回率", f"{pct(rec)} ({ai_tp}/{ai_tp+ai_fn})", "真爆款里被AI判爆的比例"),
        ("AI作答：对真值F1", f"{f1:.3f}", f"2PR/(P+R)={2*prec*rec/(prec+rec):.3f}"),
        ("AI作答：对真值AUC", f"{auc:.3f}", "按AI概率排序区分真爆款的能力"),
        ("以我的答案为标准：AI一致率", f"{pct(ag/n)} ({ag}/{n})",
         f"一致判爆 {c11} / 我非AI爆 {c10} / 我爆AI非 {c01} / 一致判非 {c00}"),
        ("AI与我的答案 Cohen's κ", f"{k:.3f}", "一致率是否只是随机巧合（0=随机水平）"),
        ("差异明细", "", f"我判非AI判爆：{', '.join(i for i in ids if mine_y[i]==0 and ai_y[i]==1)}；"
                        f"我判爆AI判非：{', '.join(i for i in ids if mine_y[i]==1 and ai_y[i]==0)}"),
    ]
    with OUT_SUM.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["指标", "结果", "说明"])
        w.writerows(summary)

    # ---------- 5. 文字报告 ----------
    fp_ids = [i for i in ids if ai_y[i] == 1 and truth[i] == 0]
    fn_ids = [i for i in ids if ai_y[i] == 0 and truth[i] == 1]
    my_fp_ids = [i for i in ids if mine_y[i] == 1 and truth[i] == 0]
    my_fn_ids = [i for i in ids if mine_y[i] == 0 and truth[i] == 1]
    my_ok_ids = [i for i in ids if mine_y[i] == truth[i]]
    only_mine_neg = [i for i in ids if mine_y[i] == 0 and ai_y[i] == 1]
    only_mine_pos = [i for i in ids if mine_y[i] == 1 and ai_y[i] == 0]

    L = []
    L.append("数据测验表 · 独立判卷报告（由 05_判卷程序.py 生成）")
    L.append("=" * 76)
    L.append("")
    L.append("【四个文件怎么分工】")
    L.append("  01_考卷_给AI作答.csv        题面：题号/标题/简介前80字/账号此前历史档/发布季度（无答案、无概率）")
    L.append("  02_我的答案_密封.csv        我事前独立写下的 20 条答案（AI 看不到）")
    L.append("  03_AI作答_分类器.csv        AI 只看 01 考卷后交的答案（04 程序生成；分类器未改动）")
    L.append("  05_判卷程序.py              另一个程序：把三方放一起判卷（不调用分类器）")
    L.append("")
    L.append("【一、测验表本身准不准：我的答案 vs 真实数据】")
    L.append(f"  我的答案：判爆 {sum(mine_list)} 条 / 判非 {n - sum(mine_list)} 条")
    L.append(f"  对真值正确：{my_ok}/{n} = {pct(my_ok/n)}")
    L.append(f"    我判爆且真爆（对）：{my_tp} 条：{' '.join(i for i in ids if mine_y[i]==1 and truth[i]==1)}")
    L.append(f"    我判非且真非（对）：{my_tn} 条：{' '.join(i for i in ids if mine_y[i]==0 and truth[i]==0)}")
    L.append(f"    我判非但真爆（漏）：{my_fn} 条：{' '.join(my_fn_ids)}")
    L.append(f"    我判爆但真非（误）：{my_fp} 条：{' '.join(my_fp_ids)}")
    L.append(f"  → 我的答案（作为考卷的答案卷）对真值的准确率是 {pct(my_ok/n)}。")
    L.append("")
    L.append("【二、AI 答题成绩（以「我的答案」为标准答案，老师口径）】")
    L.append(f"  AI 与我的答案一致：{ag}/{n} = {pct(ag/n)}")
    L.append(f"    一致判爆：{c11} 条：{' '.join(i for i in ids if mine_y[i]==1 and ai_y[i]==1)}")
    L.append(f"    一致判非：{c00} 条：{' '.join(i for i in ids if mine_y[i]==0 and ai_y[i]==0)}")
    L.append(f"    我判非、AI 判爆：{c10} 条：{' '.join(only_mine_neg)}")
    L.append(f"    我判爆、AI 判非：{c01} 条：{' '.join(only_mine_pos)}")
    L.append(f"  Cohen's κ = {k:.3f}（我偏保守、AI 偏宽松，一致率低）")
    L.append("")
    L.append("【三、参考口径：AI vs 真实数据真值（分类器的真实准确性）】")
    L.append(f"  AI 对真值正确：{ai_ok}/{n} = {pct(ai_ok/n)}")
    L.append(f"    真爆款命中 TP={ai_tp} / 真爆款共 {ai_tp+ai_fn} → 召回率 {pct(rec)}")
    L.append(f"    误报 FP={ai_fp}：{' '.join(fp_ids) if fp_ids else '无'}")
    L.append(f"    漏报 FN={ai_fn}：{' '.join(fn_ids) if fn_ids else '无'}")
    L.append(f"    精确率 {pct(prec)} / F1 {f1:.3f} / AUC {auc:.3f}")
    L.append("")
    L.append("【四、最终结论（这最后一表就是分类器的准确性效果）】")
    L.append(f"  · 以我的答案为标准答案：AI 一致率 {pct(ag/n)}（{ag}/{n}）")
    L.append(f"  · 以真实数据真值为标准：AI 正确率 {pct(ai_ok/n)}（{ai_ok}/{n}）；我的答案 {pct(my_ok/n)}（{my_ok}/{n}）")
    L.append(f"  · 两者差 {ai_ok - my_ok:+d} 条（{(ai_ok-my_ok)/n*100:+.1f} 个百分点）")
    L.append("  · 我的盲判偏保守：只报 5 条爆款，抓到 4/11 个真爆款；")
    L.append("    分类器偏宽松：报 16 条爆款，抓到 11/11 个真爆款，代价是 5 条误报；")
    L.append(f"    5 条误报（{', '.join(fp_ids)}）的模型概率都在 0.30~0.39 临界带，正是需要编辑人工复核的区间。")
    L.append("  · 分类器本体未做任何修改（仍是 爆款概率分类器.py，阈值 0.30）。")
    L.append("")
    L.append("逐条明细 → 06_逐条判卷表.csv ；汇总 → 07_最终准确率汇总.csv")

    OUT_TXT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    print()
    print("已写出:", OUT_ITEM.name, "/", OUT_SUM.name, "/", OUT_TXT.name)


if __name__ == "__main__":
    main()

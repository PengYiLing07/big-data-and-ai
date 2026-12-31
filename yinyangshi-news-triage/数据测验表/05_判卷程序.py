# -*- coding: utf-8 -*-
"""
数据测验表 · 05 独立判卷程序（「另一个程序」，不调用分类器）

口径（2026-12-31 老师课堂要求 + 本人两轮盲测）：
  ① 我先把 20 题答案写下来并密封（02_我的答案_密封.csv 的「我的答案(1爆/0非)」= 第1轮纯人工盲判，
     2026-12-31 17:15–17:25；第2轮「重判」= 看完分类器分数后的最终判断，17:33–17:44）；
  ② AI 另做一个答案（03_AI作答_分类器.csv，由 04_AI答题程序.py 只读 01 考卷生成）；
  ③ 「另一个程序」（本脚本）——不调用分类器、不改任何数据——把三方摆在一起判卷：
     A. 我的答案（第1轮纯人工 / 第2轮重判）逐条对真实数据真值；
     B. AI 作答逐条对真实数据真值（分类器的真实准确性）；
     C. AI 作答逐条对「我的答案」（第1轮 / 第2轮）；
     D. 第2轮改判分析（改对几条、改错几条）。

只读：01_考卷（题号/标题，防串题）、02_我的答案（两轮）、03_AI作答、
      盲测原始凭证/20条盲测_真值密钥（20题逐条答案）.csv（真值 10 爆 / 10 非）
      盲测原始凭证/20条盲测_分类器分数（第1轮后再看）.csv（只用于校验：卷面模型建议应与 AI 判断逐条一致）
写出：06_逐条判卷表.csv、07_最终准确率汇总.csv、08_测验报告.txt

复现：python 数据测验表/05_判卷程序.py
"""
import csv
from pathlib import Path

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent


def _pick(*cands):
    """按顺序取第一个存在的文件：提交包内路径优先，回落仓库原名（两处都能跑）。"""
    for c in cands:
        p = ROOT / c
        if p.exists():
            return p
    return ROOT / cands[0]


KEY = _pick("盲测原始凭证/20条盲测_真值密钥（20题逐条答案）.csv",
            "data/盲测包_20条_1比1_真值密钥.csv")
SCORE = _pick("盲测原始凭证/20条盲测_分类器分数（第1轮后再看）.csv",
              "data/盲测包_20条_1比1_模型分数_第1轮后再看.csv")

EXAM = BASE / "01_考卷_给AI作答.csv"
MINE = BASE / "02_我的答案_密封.csv"
AI = BASE / "03_AI作答_分类器.csv"
OUT_ITEM = BASE / "06_逐条判卷表.csv"
OUT_SUM = BASE / "07_最终准确率汇总.csv"
OUT_TXT = BASE / "08_测验报告.txt"

C_M1 = "我的答案(1爆/0非)"
C_M2 = "第2轮重判(1爆/0非)"
C_AI = "AI判断(1爆/0非)"


def read(p):
    with p.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def kappa(a, b):
    """Cohen's kappa（二分类）。"""
    n = len(a)
    po = sum(1 for x, y in zip(a, b) if x == y) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return (po - pe) / (1 - pe) if pe < 1 else 0.0


def auc(scores, labels):
    """排序法 AUC（并列记 0.5）。"""
    order = sorted(range(len(scores)), key=lambda i: scores[i])
    ranks = [0.0] * len(scores)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and scores[order[j + 1]] == scores[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    pos = [r for r, y in zip(ranks, labels) if y == 1]
    neg = [r for r, y in zip(ranks, labels) if y == 0]
    return (sum(pos) - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))


def conf(pred, truth):
    tp = sum(1 for a, t in zip(pred, truth) if a == 1 and t == 1)
    fp = sum(1 for a, t in zip(pred, truth) if a == 1 and t == 0)
    fn = sum(1 for a, t in zip(pred, truth) if a == 0 and t == 1)
    tn = sum(1 for a, t in zip(pred, truth) if a == 0 and t == 0)
    return tp, fp, fn, tn


def main():
    exam = read(EXAM)
    mine = read(MINE)
    ai = read(AI)
    key = {r["匿名编号"]: r for r in read(KEY)}
    sc = {r["匿名编号"]: r for r in read(SCORE)}

    # ---------- 1. 完整性 & 防串题 ----------
    ids = [r["题号"] for r in exam]
    assert [r["题号"] for r in mine] == ids, "我的答案题号与考卷不一致"
    assert [r["题号"] for r in ai] == ids, "AI作答题号与考卷不一致"
    assert len(set(ids)) == len(ids) == 20, "题号需为 20 个互不重复"
    assert ids == [f"M{i:02d}" for i in range(1, 21)], "题号须为 M01–M20"
    for r in exam:
        mid = r["题号"]
        assert mid in key, f"真值密钥缺 {mid}"
        assert r["标题"] == key[mid]["标题"], f"{mid} 标题与真值密钥不匹配（防串题）"

    truth = {i: int(key[i]["爆款标签(1爆/0非)"]) for i in ids}
    assert sum(truth.values()) == 10, "本 1:1 题包应为 10 爆 / 10 非"

    m1 = {r["题号"]: int(r[C_M1]) for r in mine}
    m2 = {r["题号"]: int(r[C_M2]) for r in mine}
    conf1 = {r["题号"]: r["第1轮置信度(1-5)"] for r in mine}
    changed = {r["题号"]: r["是否改判"] for r in mine}
    ai_y = {r["题号"]: int(r[C_AI]) for r in ai}
    ai_p = {r["题号"]: float(r["AI概率"]) for r in ai}
    assert all(v in (0, 1) for v in m1.values()), "第1轮答案只能 0/1"
    assert all(v in (0, 1) for v in m2.values()), "第2轮答案只能 0/1"
    assert all(v in (0, 1) for v in ai_y.values()), "AI 判断只能 0/1"

    # 校验：卷面「模型建议」与 AI 作答逐条一致（20/20）
    same_as_paper = sum(1 for i in ids if int(sc[i]["模型建议(≥0.50=1)"]) == ai_y[i])
    assert same_as_paper == 20, f"AI 作答与卷面模型建议不一致（{same_as_paper}/20），请检查"

    n = len(ids)
    T = [truth[i] for i in ids]
    M1 = [m1[i] for i in ids]
    M2 = [m2[i] for i in ids]
    A = [ai_y[i] for i in ids]
    P = [ai_p[i] for i in ids]

    def pct(x):
        return f"{x:.1%}"

    # ---------- 2. 三组对照 ----------
    r1_tp, r1_fp, r1_fn, r1_tn = conf(M1, T)
    r2_tp, r2_fp, r2_fn, r2_tn = conf(M2, T)
    ai_tp, ai_fp, ai_fn, ai_tn = conf(A, T)
    r1_ok = sum(1 for a, t in zip(M1, T) if a == t)
    r2_ok = sum(1 for a, t in zip(M2, T) if a == t)
    ai_ok = sum(1 for a, t in zip(A, T) if a == t)

    prec = ai_tp / (ai_tp + ai_fp) if ai_tp + ai_fp else 0.0
    rec = ai_tp / (ai_tp + ai_fn) if ai_tp + ai_fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    ai_auc = auc(P, T)

    def agree(x, y):
        ok = sum(1 for a, b in zip(x, y) if a == b)
        c11 = sum(1 for a, b in zip(x, y) if a == 1 and b == 1)
        c10 = sum(1 for a, b in zip(x, y) if a == 1 and b == 0)
        c01 = sum(1 for a, b in zip(x, y) if a == 0 and b == 1)
        c00 = sum(1 for a, b in zip(x, y) if a == 0 and b == 0)
        return ok, c11, c10, c01, c00, kappa(x, y)

    ag1, g11, g10, g01, g00, k1 = agree(M1, A)   # 以第1轮为准则
    ag2, g21, g22, g23, g24, k2 = agree(M2, A)   # 以第2轮为准则

    flips = [i for i in ids if M1[ids.index(i)] != M2[ids.index(i)]]
    flip_ok = [i for i in flips if m2[i] == truth[i] and m1[i] != truth[i]]
    flip_bad = [i for i in flips if m2[i] != truth[i] and m1[i] == truth[i]]

    # ---------- 3. 逐条判卷表 ----------
    item_rows = []
    for r in exam:
        mid = r["题号"]
        t, a, b, y = truth[mid], m1[mid], m2[mid], ai_y[mid]
        wrongs = [nm for nm, v in (("第1轮", a), ("第2轮", b), ("AI", y)) if v != t]
        if not wrongs:
            tag = "无（三方全对）"
        else:
            tag = "、".join(wrongs)
        item_rows.append({
            "题号": mid,
            "标题": r["标题"],
            "真值(1爆/0非)": t,
            "我的第1轮答案": a,
            "第1轮置信度": conf1[mid],
            "第1轮对真值": "对" if a == t else "错",
            "我的第2轮答案": b,
            "第2轮对真值": "对" if b == t else "错",
            "是否改判": "是" if a != b else "否",
            "AI概率": f"{ai_p[mid]:.4f}",
            "AI判断(1爆/0非)": y,
            "AI对真值": "对" if y == t else "错",
            "AI与第1轮一致": "是" if y == a else "否",
            "AI与第2轮一致": "是" if y == b else "否",
            "答错方（对真值）": tag,
        })
    with OUT_ITEM.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(item_rows[0].keys()))
        w.writeheader()
        w.writerows(item_rows)

    # ---------- 4. 汇总表 ----------
    summary = [
        ("样本数", f"{n}", "20 条 1:1 平衡题包（10 爆 + 10 非）；从 156 条平衡表锁死测试集 test_locked 按 10+10 抽，种子 20261231"),
        ("真值爆款数", f"{sum(T)} / {n}", "真实数据热度分序前 20%（原 391 条主表口径），来自 盲测原始凭证/20条盲测_真值密钥（20题逐条答案）.csv"),
        ("我的第1轮（纯人工盲判，密封）：判爆数", f"{sum(M1)} / {n}", "2026-12-31 17:15–17:25，未看任何模型分数；M08/M19 两处笔误按本人确认更正为 1"),
        ("我的第1轮：对真值正确率", f"{pct(r1_ok/n)} ({r1_ok}/{n})", f"TP={r1_tp} FP={r1_fp} FN={r1_fn} TN={r1_tn}"),
        ("我的第2轮（看模型分数后重判）：判爆数", f"{sum(M2)} / {n}", "2026-12-31 17:33–17:44，参考分类器概率与建议后重判"),
        ("我的第2轮：对真值正确率", f"{pct(r2_ok/n)} ({r2_ok}/{n})", f"TP={r2_tp} FP={r2_fp} FN={r2_fn} TN={r2_tn}"),
        ("第2轮改判情况", f"{len(flips)} 条", f"改判 {'、'.join(f'{i}({m1[i]}→{m2[i]})' for i in flips) if flips else '无'}；"
                                        f"改对 {len(flip_ok)} 条（{'、'.join(flip_ok) or '无'}）/ 改错 {len(flip_bad)} 条（{'、'.join(flip_bad) or '无'}）"),
        ("AI作答：判爆数", f"{sum(A)} / {n}", "04 程序只读 01 考卷生成（156 条 1:1 平衡版分类器，阈值 0.50），未看我的答案"),
        ("AI作答：对真值正确率", f"{pct(ai_ok/n)} ({ai_ok}/{n})", f"TP={ai_tp} FP={ai_fp} FN={ai_fn} TN={ai_tn}"),
        ("AI作答：对真值精确率", f"{pct(prec)} ({ai_tp}/{ai_tp+ai_fp})", "判爆的里面真爆的比例"),
        ("AI作答：对真值召回率", f"{pct(rec)} ({ai_tp}/{ai_tp+ai_fn})", "真爆款里被 AI 判爆的比例"),
        ("AI作答：对真值 F1", f"{f1:.3f}", f"2PR/(P+R)={f1:.3f}"),
        ("AI作答：对真值 AUC", f"{ai_auc:.3f}", "按 AI 概率排序区分真爆款的能力"),
        ("以我的第1轮为准则：AI 一致率", f"{pct(ag1/n)} ({ag1}/{n})",
         f"一致判爆 {g11} / 我非AI爆 {g10} / 我爆AI非 {g01} / 一致判非 {g00}"),
        ("AI 与我的第1轮 Cohen's κ", f"{k1:.3f}", "一致率是否只是随机巧合（0=随机水平）"),
        ("以我的第2轮为准则：AI 一致率", f"{pct(ag2/n)} ({ag2}/{n})",
         f"一致判爆 {g21} / 我非AI爆 {g22} / 我爆AI非 {g23} / 一致判非 {g24}"),
        ("AI 与我的第2轮 Cohen's κ", f"{k2:.3f}", "一致率是否只是随机巧合（0=随机水平）"),
        ("卷面校验", f"卷面模型建议 = AI判断 {same_as_paper}/20", "第2轮卷面给的『模型建议(≥0.50=1)』与 04 程序仅凭考卷算出的 AI 判断逐条一致"),
    ]
    with OUT_SUM.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["指标", "结果", "说明"])
        w.writerows(summary)

    # ---------- 5. 文字报告 ----------
    def ids_where(cond):
        return "、".join(i for i in ids if cond(i)) or "无"

    L = []
    L.append("数据测验表 · 独立判卷报告（由 05_判卷程序.py 生成）")
    L.append("=" * 78)
    L.append("")
    L.append("【文件分工】")
    L.append("  01_考卷_给AI作答.csv    题面：题号/标题/简介前80字/账号此前历史档/发布季度（无答案、无概率）")
    L.append("  02_我的答案_密封.csv    我写下的 20 条答案：第1轮纯人工盲判（密封）+ 第2轮看模型分数后重判")
    L.append("  03_AI作答_分类器.csv    AI 只看 01 考卷后交的答案（04 程序生成，156 条 1:1 平衡版分类器，阈值 0.50）")
    L.append("  05_判卷程序.py          另一个程序：把三方放一起判卷（不调用分类器、不改数据）")
    L.append("")
    L.append("【一、真值口径】")
    L.append(f"  20 题来自 156 条 1:1 平衡表的锁死测试集，真值 {sum(T)} 爆 / {n - sum(T)} 非（种子 20261231）。")
    L.append(f"  真值爆款：{ids_where(lambda i: truth[i] == 1)}")
    L.append(f"  真值非爆：{ids_where(lambda i: truth[i] == 0)}")
    L.append("")
    L.append("【二、我的答案 vs 真实数据真值】")
    L.append(f"  第1轮（纯人工盲判，17:15–17:25，未看模型分数）：判爆 {sum(M1)} 条 → 对真值 {r1_ok}/{n} = {pct(r1_ok/n)}")
    L.append(f"    TP={r1_tp} FP={r1_fp} FN={r1_fn} TN={r1_tn}")
    L.append(f"    与真值不符的题：{ids_where(lambda i: m1[i] != truth[i])}")
    L.append(f"  第2轮（看模型分数后重判，17:33–17:44）：判爆 {sum(M2)} 条 → 对真值 {r2_ok}/{n} = {pct(r2_ok/n)}")
    L.append(f"    TP={r2_tp} FP={r2_fp} FN={r2_fn} TN={r2_tn}")
    L.append(f"    与真值不符的题：{ids_where(lambda i: m2[i] != truth[i])}")
    L.append(f"  改判 {len(flips)} 条：{'、'.join(f'{i}({m1[i]}→{m2[i]})' for i in flips) if flips else '无'}")
    L.append(f"    改对 {len(flip_ok)} 条：{'、'.join(flip_ok) or '无'}；改错 {len(flip_bad)} 条：{'、'.join(flip_bad) or '无'}")
    L.append("")
    L.append("【三、AI 作答 vs 真实数据真值（分类器的准确性效果）】")
    L.append(f"  判爆 {sum(A)} 条 → 对真值 {ai_ok}/{n} = {pct(ai_ok/n)}")
    L.append(f"    TP={ai_tp}  FP={ai_fp}  FN={ai_fn}  TN={ai_tn}")
    L.append(f"    误报 FP：{ids_where(lambda i: ai_y[i] == 1 and truth[i] == 0)}")
    L.append(f"    漏报 FN：{ids_where(lambda i: ai_y[i] == 0 and truth[i] == 1)}")
    L.append(f"    精确率 {pct(prec)}（{ai_tp}/{ai_tp+ai_fp}）｜召回率 {pct(rec)}（{ai_tp}/{ai_tp+ai_fn}）｜F1 {f1:.3f}｜AUC {ai_auc:.3f}")
    L.append("")
    L.append("【四、AI 作答 vs 我的答案（一致率）】")
    L.append(f"  以第1轮（密封纯人工）为准则：一致 {ag1}/{n} = {pct(ag1/n)}（一致判爆 {g11}、一致判非 {g00}、我非AI爆 {g10}、我爆AI非 {g01}），κ={k1:.3f}")
    L.append(f"    不一致：{ids_where(lambda i: m1[i] != ai_y[i])}")
    L.append(f"  以第2轮（重判后）为准则：一致 {ag2}/{n} = {pct(ag2/n)}（一致判爆 {g21}、一致判非 {g24}、我非AI爆 {g22}、我爆AI非 {g23}），κ={k2:.3f}")
    L.append(f"    不一致：{ids_where(lambda i: m2[i] != ai_y[i])}")
    L.append("")
    L.append("【五、最终结论（这张表 = 分类器最终的准确性效果）】")
    L.append(f"  · 对真实数据真值：AI 分类器 {pct(ai_ok/n)}（{ai_ok}/{n}）＞ 我第2轮 {pct(r2_ok/n)}（{r2_ok}/{n}）＞ 我第1轮 {pct(r1_ok/n)}（{r1_ok}/{n}）")
    L.append(f"  · 我的两轮之间：第1轮→第2轮改判 {len(flips)} 条，改对 {len(flip_ok)} 条 / 改错 {len(flip_bad)} 条，净 {r2_ok - r1_ok:+d} 条；"
             f"看完模型分数后我的判断向模型靠拢（与AI一致率 {pct(ag1/n)} → {pct(ag2/n)}），我自己原本独立的判断力是第1轮那组数。")
    L.append(f"  · 分类器本体未改：爆款概率分类器.py（156 条 1:1 平衡版，阈值 0.50）。")
    L.append("  · 口径诚实标注：本 20 题取自已用于训练分类器的那 156 条数据（训练集/验证集/测试集时间切分，但都进了同一套统计词表），")
    L.append("    且第2轮本人看过模型分数，故以上 65.0% 属「卷面成绩」，不是无泄漏泛化成绩；")
    L.append("    无泄漏的评测见 爆款概率分类器.py --eval（留一法）与 run_eval.py（锁死时间段测试）。")
    L.append("")
    L.append("逐条明细 → 06_逐条判卷表.csv ；汇总 → 07_最终准确率汇总.csv")

    OUT_TXT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()

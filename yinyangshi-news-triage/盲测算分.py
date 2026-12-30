# -*- coding: utf-8 -*-
"""
20 条纯人工 vs 模型辅助盲测 · 一键算分（需本人先填完盲测包）

用法：
    python 盲测算分.py

前置：本人已按「盲测操作指引.md」独立填写 data/盲测包_20条匿名样本.csv 的
      「人工独立判断(1爆/0非)」「耗时(秒)」「看模型建议后重判(1/0)」
      「盲信偏差或纠偏说明」四列，并已留存带时间戳原始凭证。

说明：真实标签与模型建议概率仅在本脚本内关联计算，不写入盲测包，
      避免污染纯人工阶段。本脚本不做任何判断、不代填任何字段。
"""
import csv
import random
import statistics
from pathlib import Path

import run_eval as re_

BASE = Path(__file__).parent
PACK = BASE / "data" / "盲测包_20条匿名样本.csv"
SUGGEST = BASE / "data" / "盲测包_模型建议对照_步骤一完成后再打开.csv"
OUT = BASE / "data" / "盲测结果统计.txt"

C_HUMAN = "人工独立判断(1爆/0非)"
C_TIME = "耗时(秒)"
C_REJUDGE = "看模型建议后重判(1/0)"
C_NOTE = "盲信偏差或纠偏说明"


def main():
    pack = list(csv.DictReader(PACK.open(encoding="utf-8-sig")))
    sugg = {r["匿名编号"]: r for r in csv.DictReader(SUGGEST.open(encoding="utf-8-sig"))}

    # 复现盲测包 M01~M20 对应的真值（与 run_eval.py 完全同口径）
    _, kept, _, _ = re_.load_rows()
    _, te = re_.time_split(kept)
    truth = {f"M{i:02d}": r["y_abs"] for i, r in enumerate(
        random.Random(re_.SEED).sample(te, min(20, len(te))), 1)}

    # 校验填写完整性
    missing = []
    for r in pack:
        mid = r["匿名编号"]
        for c in (C_HUMAN, C_TIME, C_REJUDGE):
            v = (r.get(c) or "").strip()
            if v == "":
                missing.append(f"{mid}.{c}")
            elif c != C_TIME and v not in ("0", "1"):
                missing.append(f"{mid}.{c}=非0/1({v})")
    if missing:
        print("尚有未填或填写不规范，请补全后再算分：")
        print("  " + ", ".join(missing[:30]) + (" ..." if len(missing) > 30 else ""))
        return
    notes = [(r["匿名编号"], (r.get(C_NOTE) or "").strip()) for r in pack
             if (r.get(C_NOTE) or "").strip()]
    if not notes:
        print("提醒：还没填「盲信偏差或纠偏说明」，老师要求至少 1 例（盲信偏差或人工纠偏）。")
        print("      先补上再算分，或算分后补写也可以，但提交前必须至少 1 例。")

    # 逐条核算
    rows = []
    for r in pack:
        mid = r["匿名编号"]
        y = truth[mid]
        h = int(r[C_HUMAN])
        j = int(r[C_REJUDGE])
        sec = float(r[C_TIME])
        p = float(sugg[mid]["模型建议概率"])
        rows.append(dict(mid=mid, y=y, h=h, j=j, sec=sec, p=p,
                         note=(r.get(C_NOTE) or "").strip()))

    n = len(rows)
    acc_h = sum(1 for x in rows if x["h"] == x["y"]) / n
    acc_j = sum(1 for x in rows if x["j"] == x["y"]) / n
    t_h = statistics.mean(x["sec"] for x in rows)
    t_j = t_h  # 重判耗时由本人另记；此处先给人工阶段均值，见下方说明
    changed = [x for x in rows if x["h"] != x["j"]]

    lines = [
        "20 条纯人工 vs 模型辅助盲测 · 结果统计（由 盲测算分.py 依据本人填写自动生成）",
        "=" * 72,
        f"样本数：{n} 条（真值：{sum(x['y'] for x in rows)} 爆 / {n - sum(x['y'] for x in rows)} 非）",
        f"判定阈值：模型建议概率 ≥ 0.30 视为「模型建议判 1」",
        "",
        "【核心对比】",
        f"  纯人工独立判断准确率：{acc_h:.1%}（{sum(1 for x in rows if x['h']==x['y'])}/{n}）",
        f"  看模型建议后重判准确率：{acc_j:.1%}（{sum(1 for x in rows if x['j']==x['y'])}/{n}）",
        f"  准确率变化：{(acc_j-acc_h)*100:+.1f} 个百分点",
        f"  纯人工平均耗时：{t_h:.1f} 秒/条（合计 {sum(x['sec'] for x in rows):.0f} 秒）",
        "  注：重判阶段耗时若本人另有记录，请在下方「重判耗时」处补填均值与合计；",
        "      本脚本不臆造重判耗时，避免事后补编。",
        "",
        "【判断发生改变的样本（盲信偏差 / 人工纠偏 候选）】",
        f"  共 {len(changed)} 条：",
    ]
    for x in changed:
        if x["h"] == x["y"] and x["j"] != x["y"]:
            tag = "盲信偏差（原本判对，跟模型改错）"
        elif x["h"] != x["y"] and x["j"] == x["y"]:
            tag = "人工纠偏（原本判错，看模型后改对）"
        else:
            tag = "判断变动（两次均错或均对后改判）"
        lines.append(f"    {x['mid']}: 人工={x['h']} 重判={x['j']} 真值={x['y']} "
                     f"模型概率={x['p']:.4f}  -> {tag}")

    lines += [
        "",
        "【本人已写的盲信偏差/纠偏说明】",
    ]
    if notes:
        for mid, txt in notes:
            lines.append(f"    {mid}: {txt}")
    else:
        lines.append("    （尚未填写，提交前至少补 1 例）")

    lines += [
        "",
        "【逐条明细】",
        "  编号  人工  重判  真值  模型概率  人工耗时(秒)  是否改动",
    ]
    for x in rows:
        lines.append(f"  {x['mid']}    {x['h']}     {x['j']}     {x['y']}     "
                     f"{x['p']:.4f}    {x['sec']:>6.1f}      {'是' if x['h']!=x['j'] else '否'}")

    txt = "\n".join(lines) + "\n"
    OUT.write_text(txt, encoding="utf-8")
    print(txt)
    print(f"已写出 → {OUT.name}")


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""
数据测验表 · 04 AI 答题程序（只读考卷，不看「我的答案」）

职责：
  读取 01_考卷_给AI作答.csv（只有题面：题号 / 标题 / 简介前 80 字 / 账号历史档 / 发布季度），
  调用现行分类器 爆款概率分类器.py（未改动，与在线演示同一套 391 条统计词表），
  逐题输出「AI概率」与「AI判断(1爆/0非)」→ 写入 03_AI作答_分类器.csv。

「AI 不能知道我的答案」的落实（程序层面）：
  1. 本程序只打开 01_考卷_给AI作答.csv；完全不读取 02_我的答案_密封.csv。
  2. 读取考卷时校验表头：若出现「答案 / 判卷 / 概率 / 真值 / label」等列，直接报错停机。
  3. 分类器只吃「标题 + 简介前80字」（与在线页一致），教材里其他字段（点赞/评论/收藏）
     不入模型；它更不知道我在 02 里写了什么。

复现：
  python 数据测验表/04_AI答题程序.py
"""
import csv
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
sys.path.insert(0, str(ROOT))

import 爆款概率分类器 as CLF  # noqa: E402  现行分类器（未改动）

EXAM = BASE / "01_考卷_给AI作答.csv"
OUT = BASE / "03_AI作答_分类器.csv"
THRESHOLD = 0.30
FORBIDDEN = ("答案", "判卷", "概率", "真值", "label", "结果")


def main():
    rows = list(csv.DictReader(EXAM.open(encoding="utf-8-sig")))
    assert rows, "考卷为空"
    header = list(rows[0].keys())
    leak = [c for c in header if any(k in c for k in FORBIDDEN)]
    assert not leak, f"考卷表头出现疑似答案列，拒绝作答：{leak}"

    t = CLF.Trainer(CLF.load_rows())          # 与在线页同口径（391 条全量统计词表）
    out = []
    for r in rows:
        prob, _, _ = t.prob(r["标题"], r["简介(前80字)"])
        out.append({
            "题号": r["题号"],
            "AI概率": f"{prob:.4f}",
            "AI判断(1爆/0非)": "1" if prob >= THRESHOLD else "0",
            "判定阈值": f"{THRESHOLD:.2f}",
            "分类器": "爆款概率分类器.py（Trainer，391 条 B 站视频统计词表，未改动）",
            "输入": "01_考卷_给AI作答.csv（仅题面，未读取 02_我的答案）",
        })

    with OUT.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)

    print(f"已按考卷独立作答 {len(out)} 题 → {OUT.name}")
    print("（本程序未读取 02_我的答案_密封.csv）")
    for x in out:
        print(f"  {x['题号']}  概率 {x['AI概率']}  → 判 {x['AI判断(1爆/0非)']}")


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""把真实数据与爆款概率分类器参数导出为单文件 HTML 界面。

算法真源是 爆款概率分类器.py，本脚本只复用它的 Trainer / FEATURES / HOT_RATIO，
把拟合好的参数与 119 条真实视频、A 线标注统计内嵌进 ui_template.html，
保证界面算出的概率与命令行完全一致（零第三方依赖、离线可开）。
"""
import csv
import json
import math
from collections import Counter
from pathlib import Path

import 爆款概率分类器 as clf

HERE = Path(__file__).parent
DATA = HERE / "data"


def compute_eval(rows):
    """留一法验证，返回指标 dict（与 爆款概率分类器.py --eval 同口径）。"""
    scores, labels = [], []
    for i, r in enumerate(rows):
        train = rows[:i] + rows[i + 1:]
        t = clf.Trainer(train)
        p, _ = t.prob(r["标题"], r.get("简介", ""))
        scores.append(p)
        labels.append(r["is_hot"])
    thr = 0.20
    pred = [1 if s >= thr else 0 for s in scores]
    tp = sum(1 for p, y in zip(pred, labels) if p == 1 and y == 1)
    fp = sum(1 for p, y in zip(pred, labels) if p == 1 and y == 0)
    fn = sum(1 for p, y in zip(pred, labels) if p == 0 and y == 1)
    acc = (len(labels) - fp - fn) / len(labels)
    prec = tp / (tp + fp) if tp + fp else 0
    rec = tp / (tp + fn) if tp + fn else 0
    return {
        "n": len(rows), "hot": sum(labels), "thr": thr,
        "acc": acc, "prec": prec, "rec": rec, "auc": clf.auc(scores, labels),
    }


def main():
    rows = clf.load_rows()
    t = clf.Trainer(rows)
    bounds, metrics = clf.load_metric_bounds(rows)

    # 真实热度分序分布（与 report_metrics 同口径）
    real_scores = [clf.score_metrics(float(r["点赞量"]), float(r["评论数"]), float(r["收藏量"]),
                                     bounds, metrics) for r in rows]
    hot_cut = sorted(real_scores, reverse=True)[round(len(real_scores) * clf.HOT_RATIO) - 1]

    videos = [{
        "id": r["稳定编号"], "bvid": r["bvid"], "title": r["标题"], "summary": r["简介"],
        "like": int(r["点赞量"]), "comment": int(r["评论数"]), "fav": int(r["收藏量"]),
        "play": int(r["播放量"]), "coin": int(r["投币量"]), "share": int(r["分享数"]),
        "score": float(r["热度分序"]), "rank": int(r["热度排名"]),
        "date": r["发布日期"], "url": r["原视频URL"], "is_hot": r["is_hot"],
    } for r in rows]

    # A 线标注统计（四平台 350 条主表）
    with (DATA / "标注结果_多平台350条.csv").open(encoding="utf-8-sig") as f:
        anno = list(csv.DictReader(f))
    yes = [a for a in anno if a["有无新闻跟进价值"] == "有"]
    src_dist = dict(Counter(a["来源"] for a in anno))
    # 按判断理由中的主题归类
    themes = {}
    for a in yes:
        key = a["判断理由"].split("：")[-1].split("、")[0][:18] if "：" in a["判断理由"] else "其他"
        themes[key] = themes.get(key, 0) + 1
    top_yes = [{"id": a["稳定编号"], "text": a["脱敏正文"], "reason": a["判断理由"],
                "verify": a["待核实项"], "who": a["向谁核实"]} for a in yes[:12]]

    payload = {
        "meta": {
            "n": len(rows), "hot": len(t.hot), "base": t.base,
            "hot_ratio": clf.HOT_RATIO, "hot_cut": hot_cut,
            "collected": rows[0]["采集时间"],
            "comment_total": len(anno), "comment_yes": len(yes),
            "comment_no": len(anno) - len(yes),
        },
        "features": clf.FEATURES,
        "p_x_given_hot": t.p_x_given_hot,
        "p_x_given_cold": t.p_x_given_cold,
        "feat_stat": {k: {"n": v[0], "hot": v[1], "rate": v[2]}
                      for k, v in t.feat_stat.items()},
        "bounds": bounds, "metrics": metrics,
        "real_scores": real_scores,
        "videos": videos,
        "eval": compute_eval(rows),
        "demo_titles": [
            "《阴阳师》新式神CG丨月夜之约（CV：钉宫理惠）",
            "【阴阳师X鬼灭之刃】联动CG公开",
            "【攻略】阴阳师每周攒3000勾玉，萌新必看保姆级教程",
            "开局氪7000块！从肝开始的阴阳师，想成为大佬的第一天",
        ],
        "anno": {"themes": themes, "top_yes": top_yes, "src_dist": src_dist},
    }

    tpl = (HERE / "ui_template.html").read_text(encoding="utf-8")
    out = tpl.replace("__PAYLOAD_JSON__", json.dumps(payload, ensure_ascii=False))
    target = HERE / "阴阳师爆款概率分类器.html"
    target.write_text(out, encoding="utf-8")
    print(f"生成 {target.name} | {len(out)} 字符")
    print(f"真源校验: base={t.base:.4f} hot={len(t.hot)}/{len(rows)} hot_cut={hot_cut:.4f}")
    print("eval:", {k: round(v, 4) if isinstance(v, float) else v for k, v in payload["eval"].items()})
    print("特征统计:", {k: f"{v['n']}/{v['hot']}={v['rate']:.1%}" for k, v in payload["feat_stat"].items()})


if __name__ == "__main__":
    main()

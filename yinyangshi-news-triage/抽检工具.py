# -*- coding: utf-8 -*-
"""
自编抽检工具（对应老师要求：「每人自编抽检工具 + 源码 + 运行说明，试抽 10 条逐条核实」）

做什么：
  从标注结果里随机抽 N 条（默认 10 条），按稳定编号回连原始数据表，
  把「标注结论 + 原文定位 + 脱敏原文 / 真实指标」并排摆出来，生成一份抽检核实表。
  核实结论列全部留空，由你本人逐条回原文 / 回视频核对后填写，工具不代填、不伪造。

用法：
  python 抽检工具.py                     # A 线（评论新闻价值）随机抽 10 条
  python 抽检工具.py --line B            # B 线（爆款概率/标注样本）随机抽 10 条
  python 抽检工具.py --seed 42 --n 10    # 指定随机种子与条数（种子固定=可复现）
  python 抽检工具.py --out data/新表.csv  # 输出到新文件，不覆盖已填好的核实表

保护：默认输出文件若已存在且核实列已填，工具会拒绝覆盖（避免冲掉已填结果），
      需要重抽时请指定 --out 另存，或加 --force 强制覆盖。
"""
import argparse
import csv
import random
from pathlib import Path

DATA = Path(__file__).parent / "data"


def read_csv(path):
    with Path(path).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows, fields):
    with Path(path).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fields})


def sample_a(seed, n):
    """A 线：从 350 条四平台主标注表抽，按稳定编号回连各平台原始表核对原文。"""
    labels = read_csv(DATA / "标注结果_多平台350条.csv")
    raw = {}
    for src_file in ["clean_comments.csv", "hykb_comments.csv", "bilibili_comments.csv"]:
        for r in read_csv(DATA / src_file):
            raw[r["稳定编号"]] = r
    picked = random.Random(seed).sample(labels, min(n, len(labels)))
    out = []
    for i, r in enumerate(picked, 1):
        src = raw.get(r["稳定编号"], {})
        out.append({
            "抽检序号": i,
            "稳定编号": r["稳定编号"],
            "来源": r["来源"],
            "标注结论": r["有无新闻跟进价值"],
            "判断理由": r["判断理由"],
            "支撑判断原话": r["支撑判断原话"],
            "待核实项": r["待核实项"],
            "向谁核实": r["向谁核实"],
            "回连原文定位": src.get("原文定位", r.get("原文定位", "")),
            "回连脱敏正文": src.get("脱敏正文", r.get("脱敏正文", "")),
            "回连评分": src.get("评分", ""),
            "回连标题": src.get("标题", ""),
            "本人核对_原文是否一致": "",     # 留空，本人填写
            "本人核对_结论是否同意": "",     # 留空，本人填写
            "本人改动理由": "",              # 留空，本人填写
            "核实人": "",                    # 留空，本人填写
            "核实时间": "",                  # 留空，本人填写
        })
    return out


def sample_b(seed, n):
    """B 线：从 32 条标注样本抽，回连 bilibili_videos.csv 核对真实指标与视频 URL。"""
    samples = read_csv(DATA / "爆款预测标注样本_32条.csv")
    videos = {r["bvid"]: r for r in read_csv(DATA / "bilibili_videos.csv")}
    picked = random.Random(seed).sample(samples, min(n, len(samples)))
    out = []
    for i, r in enumerate(picked, 1):
        v = videos.get(r["bvid"], {})
        out.append({
            "抽检序号": i,
            "bvid": r["bvid"],
            "选题标题": r["title"],
            "标注label": r["label"],
            "回连点赞量": v.get("点赞量", r["点赞量"]),
            "回连评论数": v.get("评论数", r["评论数"]),
            "回连收藏量": v.get("收藏量", r["收藏量"]),
            "回连热度分序": v.get("热度分序", r["热度分序"]),
            "回连原视频URL": v.get("原视频URL", ""),
            "本人核对_指标是否一致": "",     # 留空，本人填写
            "本人核对_是否爆款": "",         # 留空，本人填写
            "本人改动理由": "",              # 留空，本人填写
            "核实人": "",                    # 留空，本人填写
            "核实时间": "",                  # 留空，本人填写
        })
    return out


def main():
    ap = argparse.ArgumentParser(description="自编抽检工具：随机抽 N 条并回连原文，核实列留空由本人填写")
    ap.add_argument("--line", choices=["A", "B"], default="A", help="A=评论新闻价值标注，B=爆款样本")
    ap.add_argument("--seed", type=int, default=20261223, help="随机种子，固定即可复现")
    ap.add_argument("--n", type=int, default=10, help="抽检条数，默认 10")
    ap.add_argument("--out", default="", help="输出路径，默认沿用 抽检核实表_A/B线.csv")
    ap.add_argument("--force", action="store_true", help="允许覆盖已填写核实列的表")
    args = ap.parse_args()

    if args.line == "A":
        rows = sample_a(args.seed, args.n)
        fields = list(rows[0].keys())
        out = Path(args.out) if args.out else DATA / "抽检核实表_A线.csv"
        title = "A 线（评论新闻价值标注）"
    else:
        rows = sample_b(args.seed, args.n)
        fields = list(rows[0].keys())
        out = Path(args.out) if args.out else DATA / "抽检核实表_B线.csv"
        title = "B 线（爆款样本）"

    # 保护：已有核实列填写内容时拒绝覆盖，避免冲掉人工/已核对结果
    if out.exists() and not args.force:
        with out.open(encoding="utf-8-sig") as f:
            existing = list(csv.DictReader(f))
        vcol = [k for k in fields if k.startswith("本人核对_")]
        if existing and any(str(r.get(v, "")).strip() for r in existing for v in vcol):
            print(f"已阻止覆盖：{out} 的核实列已有内容。")
            print("如需重抽请指定 --out 另存，或加 --force 强制覆盖。")
            return

    write_csv(out, rows, fields)
    print("=" * 66)
    print(f"抽检工具 · {title} · 随机种子 {args.seed} · 抽 {len(rows)} 条")
    print("=" * 66)
    for r in rows:
        key = r.get("稳定编号") or r.get("bvid")
        txt = r.get("回连脱敏正文") or r.get("选题标题") or ""
        lab = r.get("标注结论") or ("label=" + r.get("标注label", ""))
        print(f"  [{r['抽检序号']:>2}] {key} | {lab} | {txt[:44]}")
    print("-" * 66)
    print(f"核实表已生成：{out}")
    print("核实结论列已留空——请逐条回原文/回视频核对后本人填写，工具不代填、不伪造。")


if __name__ == "__main__":
    main()

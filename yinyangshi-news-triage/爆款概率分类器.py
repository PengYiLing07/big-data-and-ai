# -*- coding: utf-8 -*-
"""
《阴阳师》视频 · 爆款概率分类器（基于真实数据，非大模型生成）

老师口径：「分类器写好，给它一个选题，它就说这个选题成为爆款的概率是 XX%，
这是基于已有真实数据的，不是模型瞎说。」

原理（纯统计，可追溯、可复现，零第三方依赖）：
  1. 读 data/分析表_爆款建模_156条_1比1.csv（2026-12-31 1:1 平衡版：爆款 78 + 非爆款 78）：
     爆款标签来自原 391 条主表热度分序（点赞/评论/收藏归一化求和）前 20%（排名 ≤ 78），
     非爆款从其余 313 条随机抽 78 条配平。原 391 条底表 data/分析表_爆款底表_391条.csv 保留不动。
  2. 从这些真实标题/简介里「自动学出」有区分力的 2~3 字 n-gram 词条
     （出现 2~60% 篇），逐词统计它在真实爆款 / 非爆款里的出现率。
     —— 不手写死固定关键词表，因此能覆盖任意新想法，而不是只对几种预设选题有反应。
  3. 输入任意新选题 → 取其命中词条的「平均真实对数似然比」，按命中词数衰减
     后与全样本基线合成 P(爆款)。命中不到任何词条时诚实回落到全样本基线（1:1 平衡样本为 50.0%）。
  4. 每个概率都能拆开追溯到具体命中词条的真实爆款率，并列出最相似的真实视频
     （编号/标题/是否爆款/原视频 URL），绝不含大模型主观判断。

用法：
  python 爆款概率分类器.py --demo                 # 跑示例选题
  python 爆款概率分类器.py "想做一期玩家访谈"       # 给任意选题，输出爆款概率
  python 爆款概率分类器.py --metrics 128000,12000,95000  # 给真实点赞/评论/收藏，按真实数据分类
  python 爆款概率分类器.py -i                     # 交互输入选题
  python 爆款概率分类器.py --eval                 # 留一法验证（真实数据表现）
"""
import csv
import math
import re
import sys
from collections import Counter
from pathlib import Path

_BASE = Path(__file__).parent / "data"

def _pick(*names):
    """按顺序取第一个存在的文件：优先提交包内名，再回落仓库原名（两处都能跑）。"""
    for n in names:
        p = _BASE / n
        if p.exists():
            return p
    return _BASE / names[0]

DATA = _pick("分析表_爆款建模_156条_1比1.csv", "bilibili_videos_balance156.csv")
REF_DATA = _pick("分析表_爆款底表_391条.csv", "bilibili_videos.csv")   # 原 391 条主表，仅用于 --metrics 的经验分位对照
THRESHOLD = 0.50   # 1:1 平衡样本下的判爆阈值（基率 50%）
LEVEL_HIGH = 0.65  # 报告等级：高 / 低 分界（中 = 0.50~0.65）
HOT_RATIO = 0.20   # 爆款口径：热度分序前 20%
MIN_DF = 3         # 词条至少出现在 3 条真实视频里（剔除只出现 2 次的噪声词）
MAX_DF_RATIO = 0.6 # 词条最多出现在 60% 真实视频里（剔除「阴阳师」之类通用字）
POWER = 2.0        # 似然比强度
DAMP = 3.0         # 命中词数衰减，避免概率饱和到 100%


def norm(s):
    """只保留中文、英文字母、数字、下划线，去标点空白，供 n-gram 切分。"""
    return re.sub(r"[^\w\u4e00-\u9fff]+", "", (s or "").lower())


def grams(s, ns=(2, 3)):
    """字符 2-gram + 3-gram 集合（去标点、去空白、去重），适配中文短文本。"""
    s = norm(s)
    out = set()
    for n in ns:
        for i in range(len(s) - n + 1):
            out.add(s[i:i + n])
    return out


def load_rows(path=None):
    """读建模主表。若表里带「爆款标签(1爆/0非)」列（1:1 平衡版）则直接用该列；
    否则按旧口径 热度排名 <= round(n*HOT_RATIO) 现算（兼容原 391 条表）。"""
    p = Path(path) if path else DATA
    with p.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["热度分序"] = float(r["热度分序"])
        if "爆款标签(1爆/0非)" in r and str(r["爆款标签(1爆/0非)"]).strip() != "":
            r["is_hot"] = int(r["爆款标签(1爆/0非)"])
        else:
            r["is_hot"] = 1 if int(r["热度排名"]) <= round(len(rows) * HOT_RATIO) else 0
    return rows


def load_ref_rows():
    """原 391 条主表（不参与训练；只用于 --metrics 模式里对照真实热度分位与前 20% 阈值）。"""
    return load_rows(REF_DATA)


class Trainer:
    """从真实数据自动学词条，输出可追溯的任意选题爆款概率。"""

    def __init__(self, rows, min_df=MIN_DF, max_df_ratio=MAX_DF_RATIO):
        self.rows = rows
        self.n = len(rows)
        self.hot = [r for r in rows if r["is_hot"] == 1]
        self.base = len(self.hot) / self.n
        docs = [grams(r["标题"] + " " + r.get("简介", "")) for r in rows]
        self.docs = docs
        nh = len(self.hot)
        nc = self.n - nh
        df_h, df_c = Counter(), Counter()
        for g, r in zip(docs, rows):
            (df_h if r["is_hot"] else df_c).update(g)
        df_all = df_h + df_c
        self.vocab = {t for t, d in df_all.items() if min_df <= d <= max_df_ratio * self.n}
        # 拉普拉斯平滑的真实出现率
        self.p_x_given_hot = {t: (df_h[t] + 1) / (nh + 2) for t in self.vocab}
        self.p_x_given_cold = {t: (df_c[t] + 1) / (nc + 2) for t in self.vocab}
        # 每个词条在真实全样本中的「命中 / 爆款 / 真实爆款率」，用于输出依据
        self.feat_stat = {t: (df_all[t], df_h[t], df_h[t] / df_all[t]) for t in self.vocab}
        self.llr = {t: math.log(self.p_x_given_hot[t] / self.p_x_given_cold[t]) for t in self.vocab}

    def prob(self, title, summary=""):
        """输入任意新选题 → (P(爆款), 命中词条列表, 相似真实视频列表)。"""
        g = grams(title + " " + summary) & self.vocab
        if not g:
            return self.base, [], []
        avg = sum(self.llr[t] for t in g) / len(g)
        log_odds = math.log(self.base / (1 - self.base)) + \
            POWER * avg * (len(g) / (len(g) + DAMP))
        p = 1 / (1 + math.exp(-log_odds))
        # 依据词条：按对似然比的贡献排序，取推高 / 拉低各若干
        hits = sorted(g, key=lambda t: (-self.llr[t], t))
        up = [(t, self.llr[t], self.feat_stat[t]) for t in hits if self.llr[t] > 0][:6]
        down = [(t, self.llr[t], self.feat_stat[t]) for t in reversed(hits) if self.llr[t] < 0][:4]
        # 最相似的真实视频：命中词与真实视频 n-gram 的 Jaccard 重合度
        q = grams(title + " " + summary)
        sims = []
        for i, d in enumerate(self.docs):
            inter = len(q & d)
            if inter:
                sims.append((inter / len(q | d), self.rows[i]))
        sims.sort(key=lambda x: (-x[0], x[1]["稳定编号"]))
        return p, {"up": up, "down": down, "n_hits": len(g)}, sims[:5]


def report(t: Trainer, title: str, summary: str = ""):
    p, ev, sims = t.prob(title, summary)
    level = "高" if p >= LEVEL_HIGH else ("中" if p >= THRESHOLD else "低")
    print("=" * 66)
    print(f"选题：{title}")
    if summary:
        print(f"脚本：{summary[:60]}")
    print("-" * 66)
    print(f"成为爆款的概率：{p:.1%}  （可能性：{level}）")
    print(f"全样本真实基线：{t.base:.1%}  （{len(t.rows)} 条真实视频中 {len(t.hot)} 条爆款）")
    if not ev:
        print("依据：该想法未命中词表中的任何区分性词条，概率诚实回落到全样本真实基线。")
    else:
        print(f"依据（自动命中 {ev['n_hits']} 个从真实标题学到的区分性词条）：")
        for label, arr in [("推高概率", ev["up"]), ("拉低概率", ev["down"])]:
            for term, llr, (n, h, rate) in arr:
                print(f"  · [{label}] 「{term}」 真实 {n:>2} 条 / 爆款 {h:>2} 条 = {rate:>5.1%}")
        print("  → 取命中词条的平均真实对数似然比，按命中词数衰减后与基线合成（二项朴素贝叶斯）")
    if sims:
        print("最相似的真实视频（可点原视频核对）：")
        for s, r in sims[:3]:
            print(f"  · 重合度 {s:.0%} [{'爆款' if r['is_hot'] else '非爆款'}] {r['标题'][:44]}")
    print(f"数据来源：{len(t.rows)} 条真实 B 站视频的点赞/评论/收藏，非大模型生成")
    print()


def auc(scores, labels):
    """Mann-Whitney 方式计算 AUC，无第三方依赖。"""
    pos = [s for s, y in zip(scores, labels) if y == 1]
    neg = [s for s, y in zip(scores, labels) if y == 0]
    if not pos or not neg:
        return float("nan")
    wins = 0.0
    for p in pos:
        for q in neg:
            wins += 1.0 if p > q else (0.5 if p == q else 0.0)
    return wins / (len(pos) * len(neg))


def load_metric_bounds(rows):
    """复现 fetch_bilibili.py 的热度分序口径：三项各自 min-max 归一化后求和。"""
    metrics = ["点赞量", "收藏量", "评论数"]
    bounds = {}
    for m in metrics:
        vals = [float(r[m]) for r in rows]
        bounds[m] = (min(vals), max(vals))
    return bounds, metrics


def score_metrics(like, comment, fav, bounds, metrics):
    total = 0.0
    for m, val in zip(metrics, [like, fav, comment]):
        lo, hi = bounds[m]
        span = hi - lo if hi > lo else 1
        total += (val - lo) / span
    return total


def report_metrics(t: Trainer, like, comment, fav):
    """给一条真实视频的点赞/评论/收藏，按原 391 条真实数据的经验分布算分位与分类。"""
    ref = load_ref_rows()
    bounds, metrics = load_metric_bounds(ref)
    s = score_metrics(like, comment, fav, bounds, metrics)
    real_scores = [score_metrics(float(r["点赞量"]), float(r["评论数"]), float(r["收藏量"]),
                                 bounds, metrics) for r in ref]
    below = sum(1 for x in real_scores if x <= s)
    pct = below / len(real_scores)
    hot_cut = sorted(real_scores, reverse=True)[round(len(real_scores) * HOT_RATIO) - 1]
    is_hot = s >= hot_cut
    print("=" * 66)
    print(f"真实指标：点赞 {like} / 评论 {comment} / 收藏 {fav}")
    print("-" * 66)
    print(f"热度分序（三项归一化求和）：{s:.4f}")
    print(f"在 {len(real_scores)} 条真实数据中的经验分位：{pct:.1%}  （{below}/{len(real_scores)} 条真实视频不如它）")
    print(f"真实爆款阈值（前 {HOT_RATIO:.0%}）：热度分序 ≥ {hot_cut:.4f}")
    print(f"按真实数据分类：{'爆款' if is_hot else '非爆款'}")
    print("依据：概率=真实样本中低于该热度的比例，纯统计，非大模型生成")
    print()


def evaluate(rows):
    """留一法：每条用其余真实视频训练，预测自己，报告真实表现。"""
    scores, labels = [], []
    for i, r in enumerate(rows):
        train = rows[:i] + rows[i + 1:]
        t = Trainer(train)
        p, _, _ = t.prob(r["标题"], r.get("简介", ""))
        scores.append(p)
        labels.append(r["is_hot"])
    thr = THRESHOLD
    pred = [1 if s >= thr else 0 for s in scores]
    tp = sum(1 for p, y in zip(pred, labels) if p == 1 and y == 1)
    fp = sum(1 for p, y in zip(pred, labels) if p == 1 and y == 0)
    fn = sum(1 for p, y in zip(pred, labels) if p == 0 and y == 1)
    acc = (len(labels) - fp - fn) / len(labels)
    prec = tp / (tp + fp) if tp + fp else 0
    rec = tp / (tp + fn) if tp + fn else 0
    print("=" * 66)
    print(f"留一法验证（每条用其余 {len(rows)-1} 条真实数据训练，预测该条）")
    print("-" * 66)
    print(f"样本 {len(rows)} 条 | 真实爆款 {sum(labels)} 条 | 判定阈值 {thr:.0%}")
    print(f"准确率 {acc:.1%} | 精确率 {prec:.1%} | 召回率 {rec:.1%} | F1 "
          f"{2*prec*rec/(prec+rec) if prec+rec else 0:.1%} | AUC {auc(scores, labels):.3f}")
    print("说明：这是基于任意选题文本与真实历史互动的统计分类，未使用大模型。")
    print()


def main():
    rows = load_rows()
    t = Trainer(rows)
    args = sys.argv[1:]
    if not args or args[0] == "--demo":
        print("【示例】给分类器任意选题，输出基于真实数据的爆款概率\n")
        for title in [
            "打算做一期新式神CG混剪，请知名声优配音",
            "想拍一期玩家访谈，聊聊老玩家这五年",
            "做个阴阳师电竞比赛解说视频",
            "准备出一期萌新攒勾玉保姆级攻略",
        ]:
            report(t, title)
    elif args[0] == "--eval":
        evaluate(rows)
    elif args[0] == "--metrics":
        parts = [int(x) for x in args[1].split(",")]
        if len(parts) != 3:
            print("用法：--metrics 点赞,评论,收藏（三个整数，逗号分隔）")
            return
        report_metrics(t, parts[0], parts[1], parts[2])
    elif args[0] == "-i":
        print("输入选题标题（回车直接退出）：")
        while True:
            s = input("> ").strip()
            if not s:
                break
            report(t, s)
    else:
        report(t, " ".join(args))


if __name__ == "__main__":
    main()

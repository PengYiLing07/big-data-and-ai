# -*- coding: utf-8 -*-
"""
《阴阳师》视频 · 爆款概率分类器（基于真实数据，非大模型生成）

老师口径：「分类器写好，给它一个选题，它就说这个选题成为爆款的概率是 XX%，
这是基于已有真实数据的，不是模型瞎说。」

原理（纯统计，可追溯、可复现，零第三方依赖）：
  1. 读 119 条真实 B 站视频的互动指标（点赞/评论/收藏）压缩成序（热度分序）；
     取热度分序前 20% 作为「真实爆款」——这是客观统计结果，不是模型判断。
  2. 从真实标题/简介归纳出 8 类发布前就能看到的「选题特征」，
     统计每个特征在真实 119 条里的「命中条数 / 其中爆款条数 / 爆款率」。
  3. 输入一个新选题 → 识别它命中哪些特征 → 用伯努利朴素贝叶斯
     把「先验爆款率 + 各特征真实爆款率」合成一个 P(爆款) 概率。
  4. 每个概率都能拆开追溯到具体特征与真实样本，绝不含大模型主观判断。

用法：
  python 爆款概率分类器.py --demo                 # 跑示例选题
  python 爆款概率分类器.py "《阴阳师》不知火新CG"  # 给一个选题，输出爆款概率
  python 爆款概率分类器.py --metrics 128000,12000,95000  # 给真实点赞/评论/收藏，按真实数据分类
  python 爆款概率分类器.py -i                     # 交互输入选题
  python 爆款概率分类器.py --eval                 # 留一法验证（真实数据表现）
"""
import csv
import math
import sys
from pathlib import Path

DATA = Path(__file__).parent / "data" / "bilibili_videos.csv"
HOT_RATIO = 0.20  # 爆款口径：热度分序前 20%

# 选题特征：全部是「发布前就能从标题+脚本看到」的可观测要素，从 119 条真实标题归纳
FEATURES = {
    "官方CG/动画": ["CG", "动画剧场", "PV"],
    "联动": ["联动", "×", "X极乐", "X鬼灭", "X TV"],
    "主题曲/MV/同人曲": ["主题曲", "MV", "同人曲", "角色主题曲"],
    "抽卡欧非": ["抽卡", "蓝票", "百抽", "十连", "SP概率", "最欧", "非酋", "非洲阴阳师", "画符"],
    "氪金挑战": ["开局氪", "氪金", "氪3w", "氪5w", "氪7000", "氪1w", "氪8000", "挑战30天"],
    "攻略/攒资源/阵容": ["攻略", "勾玉", "获取", "魂土", "御魂", "阵容", "打法", "必练",
                     "培养优先度", "屯屯鼠", "萌新", "新手", "教程", "养成", "黑蛋"],
    "式神鉴赏/情报": ["式神鉴赏", "皮肤情报", "新皮肤", "式神现状"],
    "玩梗/二创/鬼畜": ["假如", "鬼畜", "混剪", "吃鸡", "爆笑", "跳舞", "打死你", "逆天而行"],
}


def load_rows():
    with DATA.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["热度分序"] = float(r["热度分序"])
        r["is_hot"] = 1 if int(r["热度排名"]) <= round(len(rows) * HOT_RATIO) else 0
    return rows


def hit(row, words):
    text = row["标题"] + " " + row.get("简介", "")
    return any(w in text for w in words)


def feature_hits(title, summary=""):
    probe = {"标题": title, "简介": summary}
    return {name: int(hit(probe, words)) for name, words in FEATURES.items()}


class Trainer:
    """用真实数据拟合伯努利朴素贝叶斯，输出可追溯概率。"""

    def __init__(self, rows):
        self.rows = rows
        self.n = len(rows)
        self.hot = [r for r in rows if r["is_hot"] == 1]
        self.cold = [r for r in rows if r["is_hot"] == 0]
        self.base = len(self.hot) / self.n
        # 每个特征在「爆款 / 非爆款」中的出现率（拉普拉斯平滑，+1/+2）
        self.p_x_given_hot = {}
        self.p_x_given_cold = {}
        for name, words in FEATURES.items():
            self.p_x_given_hot[name] = (sum(hit(r, words) for r in self.hot) + 1) / (len(self.hot) + 2)
            self.p_x_given_cold[name] = (sum(hit(r, words) for r in self.cold) + 1) / (len(self.cold) + 2)
        # 每个特征在真实全样本中的「命中 / 爆款 / 爆款率」，用于输出依据
        self.feat_stat = {}
        for name, words in FEATURES.items():
            sub = [r for r in rows if hit(r, words)]
            h = sum(r["is_hot"] for r in sub)
            self.feat_stat[name] = (len(sub), h, h / len(sub) if sub else 0.0)

    def prob(self, title, summary=""):
        xs = feature_hits(title, summary)
        log1 = math.log(self.base)
        log0 = math.log(1 - self.base)
        for name, x in xs.items():
            p1, p0 = self.p_x_given_hot[name], self.p_x_given_cold[name]
            log1 += math.log(p1 if x else 1 - p1)
            log0 += math.log(p0 if x else 1 - p0)
        m = max(log1, log0)
        e1, e0 = math.exp(log1 - m), math.exp(log0 - m)
        return e1 / (e1 + e0), xs


def report(t: Trainer, title: str, summary: str = ""):
    p, xs = t.prob(title, summary)
    on = [k for k, v in xs.items() if v]
    level = "高" if p >= 0.45 else ("中" if p >= 0.20 else "低")
    print("=" * 66)
    print(f"选题：{title}")
    if summary:
        print(f"脚本：{summary[:60]}")
    print("-" * 66)
    print(f"成为爆款的概率：{p:.1%}  （可能性：{level}）")
    print(f"全样本真实基线：{t.base:.1%}  （{len(t.rows)} 条真实视频中 {len(t.hot)} 条爆款）")
    print("依据（命中特征 → 该类在真实数据中的爆款率）：")
    if on:
        for name in on:
            n, h, rate = t.feat_stat[name]
            print(f"  · {name:<16} 真实 {n:>2} 条 / 爆款 {h:>2} 条 = {rate:>5.1%}")
        print("  → 将上述真实频率与全样本基线合成，得到该概率（伯努利朴素贝叶斯）")
    else:
        print("  · 未命中任何已归纳特征，概率回落到全样本真实基线")
    print("数据来源：119 条真实 B 站视频的点赞/评论/收藏，非大模型生成")
    print()


def auc(scores, labels):
    """Mann-Whitney 方式计算 AUC，无第三方依赖。"""
    pairs = [(s, y) for s, y in zip(scores, labels)]
    pos = [s for s, y in pairs if y == 1]
    neg = [s for s, y in pairs if y == 0]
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
    """给一条真实视频的点赞/评论/收藏，按 119 条真实数据的经验分布算概率与分类。"""
    bounds, metrics = load_metric_bounds(t.rows)
    s = score_metrics(like, comment, fav, bounds, metrics)
    real_scores = [score_metrics(float(r["点赞量"]), float(r["评论数"]), float(r["收藏量"]),
                                 bounds, metrics) for r in t.rows]
    # 经验分位：真实 119 条里热度分序 ≤ 该值的比例（纯真实数据统计，非模型）
    below = sum(1 for x in real_scores if x <= s)
    pct = below / len(real_scores)
    hot_cut = sorted(real_scores, reverse=True)[round(len(real_scores) * HOT_RATIO) - 1]
    is_hot = s >= hot_cut
    print("=" * 66)
    print(f"真实指标：点赞 {like} / 评论 {comment} / 收藏 {fav}")
    print("-" * 66)
    print(f"热度分序（三项归一化求和）：{s:.4f}")
    print(f"在 119 条真实数据中的经验分位：{pct:.1%}  （{below}/{len(real_scores)} 条真实视频不如它）")
    print(f"真实爆款阈值（前 {HOT_RATIO:.0%}）：热度分序 ≥ {hot_cut:.4f}")
    print(f"按真实数据分类：{'爆款' if is_hot else '非爆款'}")
    print("依据：概率=真实样本中低于该热度的比例，纯统计，非大模型生成")
    print()


def evaluate(rows):
    """留一法：每条用其余 118 条训练，预测自己，报告真实表现。"""
    scores, labels = [], []
    for i, r in enumerate(rows):
        train = rows[:i] + rows[i + 1:]
        t = Trainer(train)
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
    print("=" * 66)
    print("留一法验证（每条用其余 118 条真实数据训练，预测该条）")
    print("-" * 66)
    print(f"样本 {len(rows)} 条 | 真实爆款 {sum(labels)} 条 | 判定阈值 {thr:.0%}")
    print(f"准确率 {acc:.1%} | 精确率 {prec:.1%} | 召回率 {rec:.1%} | AUC {auc(scores, labels):.3f}")
    print("说明：这是基于选题文本与真实历史互动的统计分类，未使用大模型。")
    print()


def main():
    rows = load_rows()
    t = Trainer(rows)
    args = sys.argv[1:]
    if not args or args[0] == "--demo":
        print("【示例】给分类器一个选题，输出基于真实数据的爆款概率\n")
        for title in [
            "《阴阳师》新式神CG丨月夜之约（CV：钉宫理惠）",
            "【阴阳师X鬼灭之刃】联动CG公开",
            "【攻略】阴阳师每周攒3000勾玉，萌新必看保姆级教程",
            "开局氪7000块！从肝开始的阴阳师，想成为大佬的第一天",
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

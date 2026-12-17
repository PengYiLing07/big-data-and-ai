# -*- coding: utf-8 -*-
"""网易游戏运营岗 · 人岗适配度评估器

作业目标：输入一个人的自述信息，输出其与「网易游戏运营岗」的适配分数、
等级、短板建议，并用朴素贝叶斯分类器给出独立预测。

两条技术路线（都在本文件内，零第三方依赖）：
  1. 规则加权评分卡  —— 依据 5 条网易官方 JD 的词频统计确定权重
  2. 朴素贝叶斯分类器 —— 从评分卡生成的标注样本中学习，再做预测

运行方式：
  python job_fit.py --demo      演示模式：评估 3 个预设人物
  python job_fit.py             交互模式：逐题输入 0-5 分
  python job_fit.py --analyze   只跑 JD 关键词统计（需 jd_keyword_analysis.py）
"""

from __future__ import annotations

import argparse
import csv
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

BASE = Path(__file__).resolve().parent
SAMPLE_CSV = BASE / "training_samples.csv"

# ---------------------------------------------------------------------------
# 评分卡：维度、权重、题面、0-5 分评分锚点
# 权重来源：jd_keyword_analysis.py 的实测词频 + 覆盖 JD 数 + 岗位本质判断
# ---------------------------------------------------------------------------
DIMENSIONS = [
    {
        "key": "plan",
        "name": "活动策划与商业化",
        "weight": 25,
        "question": "你策划过多少完整的活动 / 商业化项目？",
        "rubric": "0=没听说过；1=课程案例；2=参与过校园活动；3=协助落地过；"
                  "4=独立负责过小型活动；5=有游戏行业完整项目落地经验",
    },
    {
        "key": "data",
        "name": "数据分析与指标意识",
        "weight": 22,
        "question": "你用数据复盘和工具分析的熟练度如何？",
        "rubric": "0=不会；1=只看截图数据；2=会用 Excel 做表；3=会做数据复盘；"
                  "4=会 SQL/BI 独立分析；5=做过 A/B 实验或效果归因",
    },
    {
        "key": "user",
        "name": "用户运营与社区",
        "weight": 18,
        "question": "你有用户分层、社区运营或内容触达的经历吗？",
        "rubric": "0=没有；1=了解概念；2=管过社群；3=做过内容分发；"
                  "4=做过用户分层与精细化触达；5=独立 owner 过用户运营闭环",
    },
    {
        "key": "game",
        "name": "游戏理解与热情",
        "weight": 15,
        "question": "你的游戏涉猎广度和玩家视角理解程度？",
        "rubric": "0=不玩游戏；1=偶尔玩；2=玩过1款；3=深度玩过2-3款；"
                  "4=熟悉某品类生态；5=多年玩家且能分析玩家心理",
    },
    {
        "key": "comm",
        "name": "沟通协作与项目推动",
        "weight": 12,
        "question": "你推动跨团队协作落地项目的能力如何？",
        "rubric": "0=怕沟通；1=只做分工内的事；2=能配合队友；3=主动同步进度；"
                  "4=协调过多方资源；5=独立推动过跨部门项目",
    },
    {
        "key": "ai",
        "name": "AI 工具应用",
        "weight": 8,
        "question": "你用大模型 / Prompt / AIGC 解决业务问题的熟练度？",
        "rubric": "0=没用过；1=偶尔聊天；2=会写简单 Prompt；3=用于内容生产；"
                  "4=有可量化落地案例；5=搭过 Agent 工作流",
    },
]

GRADES = [
    (85, "A", "高度适配"),
    (70, "B", "较适配"),
    (55, "C", "一般适配"),
    (0, "D", "暂不适配"),
]

ADVICE = {
    "plan": "补活动策划：拿一个真实产品做一份活动方案，写清目标人群、玩法、节奏和复盘指标。",
    "data": "补数据能力：先练 Excel 透视表，再学基础 SQL，尝试对一份活动数据做复盘。",
    "user": "补用户运营：运营一个内容账号或社群，记录用户分层和触达效果。",
    "game": "补游戏理解：选一款目标公司的产品深度体验，写一份玩家视角的体验分析。",
    "comm": "补协作经历：在校内项目里主动承担协调角色，练习同步与推进。",
    "ai": "补 AI 工具：把大模型用在资料整理、文案生成、文本分析上，留下案例记录。",
}


def grade_of(total: float) -> tuple[str, str]:
    for threshold, code, label in GRADES:
        if total >= threshold:
            return code, label
    return "D", "暂不适配"


def rule_score(scores: dict[str, int]) -> tuple[float, str, str]:
    """按权重把 0-5 分换算成百分制总分，并给出等级。"""
    total = sum(d["weight"] * scores[d["key"]] / 5 for d in DIMENSIONS)
    code, label = grade_of(total)
    return round(total, 1), code, label


def weaknesses(scores: dict[str, int]) -> list[tuple[str, float]]:
    """按「失分 = 权重 × (5 - 得分)/5」排序，找出最该补的 2 项。

    返回 (维度 key, 失分)，便于同时取中文名与建议文案。
    """
    loss = [(d["key"], d["weight"] * (5 - scores[d["key"]]) / 5)
            for d in DIMENSIONS]
    return sorted(loss, key=lambda x: -x[1])[:2]


# ---------------------------------------------------------------------------
# 朴素贝叶斯分类器（纯标准库实现）
# 特征：6 个维度的 0-5 分；标签：A/B/C/D 四个等级
# ---------------------------------------------------------------------------
class NaiveBayes:
    def __init__(self):
        self.priors: dict[str, float] = {}
        self.likelihood: dict[str, dict[int, dict[int, float]]] = {}
        self.classes: list[str] = []

    def fit(self, X: list[tuple[int, ...]], y: list[str]) -> None:
        counts = Counter(y)
        n = len(y)
        self.classes = sorted(counts)
        self.priors = {c: counts[c] / n for c in self.classes}
        self.likelihood = {}
        for c in self.classes:
            idx = [i for i, label in enumerate(y) if label == c]
            n_c = len(idx)
            per_feature = []
            for j in range(len(X[0])):
                freq = Counter(X[i][j] for i in idx)
                # 拉普拉斯平滑：特征值域 0-5 共 6 种
                probs = {v: (freq.get(v, 0) + 1) / (n_c + 6)
                         for v in range(6)}
                per_feature.append(probs)
            self.likelihood[c] = per_feature

    def predict_log_probs(self, x: tuple[int, ...]) -> dict[str, float]:
        out = {}
        for c in self.classes:
            score = math.log(self.priors[c])
            for j, v in enumerate(x):
                score += math.log(self.likelihood[c][j][v])
            out[c] = score
        return out

    def predict(self, x: tuple[int, ...]) -> str:
        log_probs = self.predict_log_probs(x)
        best = max(log_probs, key=log_probs.get)
        # 把 log 概率转成可解释的相对概率
        return best


def feature_vector(scores: dict[str, int]) -> tuple[int, ...]:
    return tuple(scores[d["key"]] for d in DIMENSIONS)


def generate_training_data(per_grade: int = 60,
                           seed: int = 20261217) -> tuple[list, list, list, list]:
    """用评分卡生成带标签样本，固定随机种子保证可复现。

    学术诚实说明：这些是「教学用合成样本」，标签来自规则评分卡，不是真实录用结果。
    分类器学到的是评分卡逻辑的近似，用于演示监督学习流程，不能代表真实招聘决策。
    """
    rng = random.Random(seed)
    buckets: dict[str, list] = defaultdict(list)
    need = {code for _, code, _ in GRADES}
    for _ in range(6000):
        # 混合三种采样倾向，保证高分段也有足够样本
        bias = rng.choice(["low", "mid", "mid", "high"])
        lo, hi = {"low": (0, 2), "mid": (2, 4), "high": (3, 5)}[bias]
        scores = {d["key"]: rng.randint(lo, hi) for d in DIMENSIONS}
        total, code, _ = rule_score(scores)
        if len(buckets[code]) < per_grade:
            buckets[code].append((feature_vector(scores), code, total))
        if all(len(buckets[c]) >= per_grade for c in need):
            break

    train_X, train_y, test_X, test_y = [], [], [], []
    with SAMPLE_CSV.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        header = [d["key"] for d in DIMENSIONS] + ["total", "grade", "split"]
        writer.writerow(header)
        for code in sorted(buckets):
            rows = buckets[code]
            for i, (vec, label, total) in enumerate(rows):
                split = "test" if i >= per_grade - 15 else "train"
                writer.writerow(list(vec) + [total, label, split])
                if split == "train":
                    train_X.append(vec)
                    train_y.append(label)
                else:
                    test_X.append(vec)
                    test_y.append(label)
    return train_X, train_y, test_X, test_y


def train_and_evaluate():
    train_X, train_y, test_X, test_y = generate_training_data()
    clf = NaiveBayes()
    clf.fit(train_X, train_y)
    correct = sum(clf.predict(x) == y for x, y in zip(test_X, test_y))
    acc = correct / len(test_y) if test_y else 0.0
    return clf, acc, len(train_X), len(test_X)


# ---------------------------------------------------------------------------
# 报告输出
# ---------------------------------------------------------------------------
def evaluate(name: str, scores: dict[str, int], clf: NaiveBayes,
             test_acc: float) -> None:
    total, code, label = rule_score(scores)
    weak = weaknesses(scores)
    vec = feature_vector(scores)

    print("=" * 64)
    print(f"人岗适配度评估报告 · 网易游戏运营岗")
    print(f"评估对象：{name}")
    print("=" * 64)
    print("【一、规则加权评分卡】")
    for d in DIMENSIONS:
        s = scores[d["key"]]
        contribution = d["weight"] * s / 5
        bar = "#" * s + "." * (5 - s)
        print(f"  {d['name']:<12} {bar} {s}/5  权重{d['weight']}%  贡献{contribution:.1f}")
    print(f"  {'总分':<12} {total:.1f} / 100")
    print(f"  {'等级':<12} {code}（{label}）")
    print("  最该补的两项：")
    name_by_key = {d["key"]: d["name"] for d in DIMENSIONS}
    for key, loss in weak:
        print(f"    - {name_by_key[key]}（失分 {loss:.1f}）：{ADVICE[key]}")

    print()
    print("【二、朴素贝叶斯分类器】")
    pred = clf.predict(vec)
    log_probs = clf.predict_log_probs(vec)
    # softmax 转相对概率，便于人读
    mx = max(log_probs.values())
    exps = {c: math.exp(v - mx) for c, v in log_probs.items()}
    denom = sum(exps.values())
    prob_str = " | ".join(f"{c} {exps[c] / denom * 100:.1f}%"
                          for c in sorted(exps))
    print(f"  测试集准确率：{test_acc * 100:.1f}%")
    print(f"  各类别概率：{prob_str}")
    print(f"  预测等级：{pred}（{[lab for _, c, lab in GRADES if c == pred][0]}）")
    print(f"  两法一致性：{'一致' if pred == code else '不一致（需人工复核）'}")


DEMO_PEOPLE = [
    ("新闻学同学（无相关实习）",
     {"plan": 2, "data": 2, "user": 2, "game": 2, "comm": 3, "ai": 3}),
    ("游戏社区运营实习生",
     {"plan": 4, "data": 4, "user": 4, "game": 5, "comm": 4, "ai": 4}),
    ("数据分析强但缺少游戏热情",
     {"plan": 2, "data": 5, "user": 1, "game": 1, "comm": 3, "ai": 4}),
]


def interactive_input() -> dict[str, int]:
    print("请按 0-5 分给每项打分（直接回车默认 0）：")
    scores = {}
    for d in DIMENSIONS:
        print(f"\n{d['question']}")
        print(f"  参考：{d['rubric']}")
        raw = input("  得分 0-5：").strip()
        val = int(raw) if raw.isdigit() and 0 <= int(raw) <= 5 else 0
        scores[d["key"]] = val
    return scores


def main() -> None:
    parser = argparse.ArgumentParser(description="网易游戏运营岗适配度评估器")
    parser.add_argument("--demo", action="store_true", help="演示模式：评估 3 个预设人物")
    parser.add_argument("--analyze", action="store_true", help="运行 JD 关键词统计")
    args = parser.parse_args()

    if args.analyze:
        from jd_keyword_analysis import main as kw_main
        kw_main()
        return

    clf, acc, n_train, n_test = train_and_evaluate()
    print(f"分类器训练完成：训练集 {n_train} 条，测试集 {n_test} 条")
    print()

    if args.demo:
        for name, scores in DEMO_PEOPLE:
            evaluate(name, scores, clf, acc)
            print()
    else:
        scores = interactive_input()
        print()
        evaluate("本人", scores, clf, acc)


if __name__ == "__main__":
    main()

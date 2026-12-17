# -*- coding: utf-8 -*-
"""网易运营岗适配度评估器（双岗版）

输入一次能力自评（9 项，0-5 分），分别输出：
  - 岗位 A 广告行业运营（广告投放）的适配总分 / 等级 / 短板建议
  - 岗位 B 新媒体内容运营的适配总分 / 等级 / 短板建议
  - 两个岗位的对比结论：哪一类更适合

两个岗位共用输入项，但各有独立评分卡与独立分类器，避免混合稀释。

运行方式：
  python job_fit.py --demo      演示模式：评估 3 个预设人物
  python job_fit.py             交互模式：逐题输入 0-5 分
  python job_fit.py --analyze   只跑 JD 关键词统计
"""

from __future__ import annotations

import argparse
import csv
import math
import random
import sys
from collections import Counter
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

BASE = Path(__file__).resolve().parent
SAMPLE_A = BASE / "training_samples_A.csv"
SAMPLE_B = BASE / "training_samples_B.csv"

# ---------------------------------------------------------------------------
# 统一输入维度（9 项）。用户只填一次，两套评分卡各取其中 6 项计分。
# ---------------------------------------------------------------------------
DIMENSIONS = [
    {"key": "data", "name": "数据分析与Excel",
     "question": "你的数据整理与分析能力（Excel / 数据透视表 / VLOOKUP / SQL / Python）？",
     "rubric": "0=不会；1=会简单表格；2=会筛选排序；3=会透视表；4=会VLOOKUP+统计函数并做复盘；5=会SQL/Python做归因分析"},
    {"key": "ad", "name": "广告投放平台实操",
     "question": "你操作广告投放平台（巨量引擎 / 腾讯广告 / 快手）的熟练度？",
     "rubric": "0=没听过；1=知道名字；2=看过后台；3=搭过计划；4=独立操作过账户（出价/定向/启停）；5=多平台实操+盯盘调优经验"},
    {"key": "social", "name": "新媒体账号运营",
     "question": "你运营小红书 / 抖音 / 视频号账号的经验？",
     "rubric": "0=没做过；1=了解玩法；2=帮忙打理过；3=独立运营过账号；4=有选题热点方法论；5=做出过有传播量的内容"},
    {"key": "content", "name": "内容文案与素材",
     "question": "你的文案写作与素材制作（Canva / 稿定 / PS / 剪映）能力？",
     "rubric": "0=没接触；1=能写短句；2=会写文案；3=会用工具做图/剪片；4=能独立产出图文笔记；5=有作品集且能二创"},
    {"key": "ai", "name": "AI工具应用",
     "question": "你用大模型 / AIGC 辅助工作的熟练度？",
     "rubric": "0=没用过；1=偶尔聊天；2=会写Prompt；3=用于文案/素材；4=用于数据分析+内容生产；5=有可量化AI落地案例"},
    {"key": "industry", "name": "行业认知与用户洞察",
     "question": "你对行业与用户的理解深度（效果广告 / B端SaaS / 行业用户）？",
     "rubric": "0=不了解；1=知道概念；2=关注过行业；3=熟悉一个赛道用户；4=能分析用户特点；5=能提出行业洞察"},
    {"key": "comm", "name": "沟通协作与执行力",
     "question": "你的沟通协作、责任心与执行效率如何？",
     "rubric": "0=怕沟通；1=只做分工内；2=能配合；3=主动同步；4=协调过多方；5=独立推动过项目"},
    {"key": "bg", "name": "专业与学历背景",
     "question": "你的学历与专业（背景项，不计分，用于门槛提示）？",
     "rubric": "0=其他；1=相关课程；2=专科相关；3=本科相关；4=本科新闻/传媒/广告/统计等优先专业；5=研究生优先专业"},
    {"key": "commit", "name": "实习投入度",
     "question": "你能投入的实习时长与每周出勤（背景项，不计分）？",
     "rubric": "0=无法实习；1=不足1个月；2=1-2个月；3=3个月每周4天；4=3-6个月每周5天；5=6个月以上全勤"},
]

# ---------------------------------------------------------------------------
# 两套评分卡：权重来自 jd_keyword_analysis.py 的实测词频 + 岗位本质判断。
# 背景项（专业背景、实习投入）不参与加权，只作门槛提示。
# ---------------------------------------------------------------------------
SCORE_CARDS = {
    "A": {
        "title": "岗位 A · 广告行业运营（广告投放）",
        "unit": "网易云音乐 · 杭州 · 实习",
        "weights": {
            "ad": 25, "data": 24, "industry": 16,
            "content": 15, "comm": 12, "ai": 8,
        },
        "advice": {
            "ad": "补投放实操：注册巨量引擎/腾讯广告后台，用模拟账户搭一条计划，写清定向、出价、启停逻辑。",
            "data": "补数据能力：练数据透视表与 VLOOKUP，再学基础 SQL，对一份投放数据做复盘。",
            "industry": "补行业认知：选网服/电商/游戏一个赛道，跟踪其广告投放打法并写分析。",
            "content": "补素材能力：用 Canva/剪映做一版广告素材，记录驳回原因与优化方向。",
            "comm": "补协作经历：在校内项目里主动同步进度、协调资源。",
            "ai": "补 AI 工具：把大模型用在数据分析、文案产出、素材创意上，留案例记录。",
        },
        "threshold_note": "JD 门槛：本科及以上在读；新闻传播等专业优先；可连续实习 3 个月以上。",
    },
    "B": {
        "title": "岗位 B · 新媒体内容运营实习生",
        "unit": "网易智邮 · 北京 · 实习",
        "weights": {
            "social": 28, "content": 24, "industry": 16,
            "ai": 14, "comm": 12, "data": 6,
        },
        "advice": {
            "social": "补账号运营：开一个小红书或抖音账号，连续更新 20 条内容，记录选题与热点捕捉过程。",
            "content": "补内容能力：练文案与作图，产出 10 篇图文笔记形成作品集。",
            "industry": "补行业认知：了解 B 端企业服务/SaaS，跟踪一个 ToB 品牌的新媒体打法。",
            "ai": "补 AI 工具：用 AI 辅助选题、资料整理、文案创作，留可展示案例。",
            "comm": "补协作经历：在校内项目里练习沟通表达与进度同步。",
            "data": "补数据能力：学会看账号后台数据，做一份内容复盘表。",
        },
        "threshold_note": "JD 门槛：全日制本科及以上；新闻/传媒/中文专业优先；实习 4-6 个月、每周出勤 5 天。",
    },
}

GRADES = [(85, "A", "高度适配"), (70, "B", "较适配"),
          (55, "C", "一般适配"), (0, "D", "暂不适配")]


def grade_of(total: float) -> tuple[str, str]:
    for threshold, code, label in GRADES:
        if total >= threshold:
            return code, label
    return "D", "暂不适配"


def rule_score(scores: dict[str, int], card_key: str) -> tuple[float, str, str]:
    weights = SCORE_CARDS[card_key]["weights"]
    total = sum(w * scores[k] / 5 for k, w in weights.items())
    code, label = grade_of(total)
    return round(total, 1), code, label


def weaknesses(scores: dict[str, int], card_key: str) -> list[tuple[str, float]]:
    weights = SCORE_CARDS[card_key]["weights"]
    loss = [(k, w * (5 - scores[k]) / 5) for k, w in weights.items()]
    return sorted(loss, key=lambda x: -x[1])[:2]


# ---------------------------------------------------------------------------
# 朴素贝叶斯分类器（纯标准库），每个岗位独立训练一个
# ---------------------------------------------------------------------------
class NaiveBayes:
    def __init__(self):
        self.priors: dict[str, float] = {}
        self.likelihood: dict[str, list[dict[int, float]]] = {}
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
                per_feature.append({v: (freq.get(v, 0) + 1) / (n_c + 6)
                                    for v in range(6)})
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
        return max(self.predict_log_probs(x), key=self.predict_log_probs(x).get)


def feature_keys(card_key: str) -> list[str]:
    return list(SCORE_CARDS[card_key]["weights"].keys())


def feature_vector(scores: dict[str, int], card_key: str) -> tuple[int, ...]:
    return tuple(scores[k] for k in feature_keys(card_key))


def generate_training_data(card_key: str, path: Path,
                           per_grade: int = 60, seed: int = 20261217):
    """用该岗位评分卡生成带标签样本。标签来自规则评分卡，非真实录用结果。"""
    rng = random.Random(seed)
    keys = feature_keys(card_key)
    all_keys = [d["key"] for d in DIMENSIONS]
    buckets: dict[str, list] = {code: [] for _, code, _ in GRADES}
    for _ in range(8000):
        bias = rng.choice(["low", "mid", "mid", "high"])
        lo, hi = {"low": (0, 2), "mid": (2, 4), "high": (3, 5)}[bias]
        scores = {k: rng.randint(lo, hi) for k in all_keys}
        scores_vec = tuple(scores[k] for k in keys)
        _, code, _ = rule_score(scores, card_key)
        if len(buckets[code]) < per_grade:
            buckets[code].append(scores_vec)
        if all(len(v) >= per_grade for v in buckets.values()):
            break

    train_X, train_y, test_X, test_y = [], [], [], []
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(keys + ["grade", "split"])
        for code in sorted(buckets):
            for i, vec in enumerate(buckets[code]):
                split = "test" if i >= per_grade - 15 else "train"
                writer.writerow(list(vec) + [code, split])
                if split == "train":
                    train_X.append(vec); train_y.append(code)
                else:
                    test_X.append(vec); test_y.append(code)
    return train_X, train_y, test_X, test_y


def train_classifiers():
    trained = {}
    for key, path in (("A", SAMPLE_A), ("B", SAMPLE_B)):
        train_X, train_y, test_X, test_y = generate_training_data(key, path)
        clf = NaiveBayes()
        clf.fit(train_X, train_y)
        correct = sum(clf.predict(x) == y for x, y in zip(test_X, test_y))
        acc = correct / len(test_y) if test_y else 0.0
        trained[key] = (clf, acc, len(train_X), len(test_X))
    return trained


def card_report(name: str, scores: dict[str, int], key: str,
                clf: NaiveBayes, acc: float) -> tuple[float, str]:
    card = SCORE_CARDS[key]
    total, code, label = rule_score(scores, key)
    print(f"  【{card['title']}】{card['unit']}")
    for k, w in card["weights"].items():
        s = scores[k]
        bar = "#" * s + "." * (5 - s)
        name_k = next(d["name"] for d in DIMENSIONS if d["key"] == k)
        print(f"    {name_k:<16}{bar} {s}/5  权重{w}%  贡献{w * s / 5:.1f}")
    print(f"    总分 {total:.1f}/100   等级 {code}（{label}）")

    name_by_key = {d["key"]: d["name"] for d in DIMENSIONS}
    print("    最该补的两项：")
    for k, loss in weaknesses(scores, key):
        print(f"      - {name_by_key[k]}（失分 {loss:.1f}）：{card['advice'][k]}")
    print(f"    门槛提示：{card['threshold_note']}")

    pred = clf.predict(feature_vector(scores, key))
    log_probs = clf.predict_log_probs(feature_vector(scores, key))
    mx = max(log_probs.values())
    exps = {c: math.exp(v - mx) for c, v in log_probs.items()}
    denom = sum(exps.values())
    prob_str = " | ".join(f"{c} {exps[c] / denom * 100:.1f}%" for c in sorted(exps))
    print(f"    分类器：测试准确率 {acc * 100:.1f}%  概率 {prob_str}  预测 {pred}"
          f"  {'一致' if pred == code else '不一致→人工复核'}")
    return total, code


def evaluate(name: str, scores: dict[str, int], trained: dict) -> None:
    print("=" * 72)
    print(f"适配度评估报告 · {name}")
    print("=" * 72)
    results = {}
    for key in ("A", "B"):
        clf, acc, _, _ = trained[key]
        results[key] = card_report(name, scores, key, clf, acc)
        print()
    diff = results["A"][0] - results["B"][0]
    better = "广告投放岗（A）" if diff > 0 else "新媒体内容运营岗（B）" if diff < 0 else "两岗相当"
    print(f"  【对比结论】同一份能力在两岗的适配差为 {abs(diff):.1f} 分，更适合：{better}")
    if abs(diff) < 5:
        print("  两岗得分接近，建议结合兴趣与城市（杭州/北京）选择。")


DEMO_PEOPLE = [
    ("新闻学同学（无投放/账号经验）",
     {"data": 2, "ad": 0, "social": 2, "content": 3, "ai": 3,
      "industry": 1, "comm": 3, "bg": 4, "commit": 3}),
    ("有广告公司实习的同学",
     {"data": 4, "ad": 4, "social": 2, "content": 3, "ai": 3,
      "industry": 4, "comm": 4, "bg": 3, "commit": 4}),
    ("独立运营过小红书账号的同学",
     {"data": 2, "ad": 0, "social": 5, "content": 4, "ai": 4,
      "industry": 3, "comm": 4, "bg": 4, "commit": 4}),
]


def interactive_input() -> dict[str, int]:
    print("请按 0-5 分给每项打分（直接回车默认 0）：")
    scores = {}
    for d in DIMENSIONS:
        print(f"\n{d['question']}")
        print(f"  参考：{d['rubric']}")
        raw = input("  得分 0-5：").strip()
        scores[d["key"]] = int(raw) if raw.isdigit() and 0 <= int(raw) <= 5 else 0
    return scores


def main() -> None:
    parser = argparse.ArgumentParser(description="网易运营岗适配度评估器（双岗版）")
    parser.add_argument("--demo", action="store_true", help="演示模式：评估 3 个预设人物")
    parser.add_argument("--analyze", action="store_true", help="运行 JD 关键词统计")
    args = parser.parse_args()

    if args.analyze:
        from jd_keyword_analysis import main as kw_main
        kw_main()
        return

    trained = train_classifiers()
    print("分类器训练完成：")
    for key in ("A", "B"):
        _, acc, n_train, n_test = trained[key]
        print(f"  岗位 {key}：训练集 {n_train} 条，测试集 {n_test} 条，准确率 {acc * 100:.1f}%")
    print()

    if args.demo:
        for name, scores in DEMO_PEOPLE:
            evaluate(name, scores, trained)
    else:
        evaluate("本人", interactive_input(), trained)


if __name__ == "__main__":
    main()

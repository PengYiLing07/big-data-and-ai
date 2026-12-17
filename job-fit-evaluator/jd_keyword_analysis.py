# -*- coding: utf-8 -*-
"""JD 关键词统计：从 jd_sources.md 的 5 条网易官方 JD 中统计能力维度词频。

用途：为评分卡权重的确定提供数据依据，而不是拍脑袋定权重。
方法：中文不做分词，改用「关键词表 + 子串匹配」，可复现、零依赖、可解释。

运行：python jd_keyword_analysis.py
"""

import re
from pathlib import Path

BASE = Path(__file__).resolve().parent
SRC = BASE / "jd_sources.md"

# 能力维度 -> 该维度下的同义/近义关键词
DIMENSIONS = {
    "数据分析与指标意识": [
        "数据", "数据分析", "数据敏感", "数据复盘", "AB 实验", "AB实验",
        "SQL", "Excel", "BI", "效果归因", "指标", "数据驱动", "分群",
    ],
    "活动策划与商业化": [
        "运营活动", "活动策划", "商业化", "版本", "付费", "活动设计",
        "运营目标", "投放", "活跃活动", "收入目标",
    ],
    "用户运营与社区": [
        "用户运营", "用户分层", "社区", "私域", "玩家", "用户行为",
        "触达", "留存", "用户用研", "用户反馈", "用户体验", "用户需求",
    ],
    "游戏理解与热情": [
        "游戏经验", "游戏经历", "热爱游戏", "玩家体验", "MMO", "二次元",
        "主机游戏", "游戏产品", "游戏品类", "游戏市场", "熟悉",
    ],
    "沟通协作与项目推动": [
        "沟通", "协同", "跨部门", "协作", "推动", "资源协调", "团队",
        "跨团队", "表达能力",
    ],
    "AI 工具应用": [
        "AI", "大模型", "Prompt", "AIGC", "Agent", "提示工程", "智能化",
        "AI 工具", "AI能力", "AI能力",
    ],
    "抗压与责任心": [
        "抗压", "责任心", "认真负责", "执行力", "抗压能力", "工作责任心",
    ],
    "学历与经验门槛": [
        "本科", "学历", "工作经验", "年以上", "工作年限",
    ],
}


def load_official_jds():
    """读取 jd_sources.md，抽取 JD-01 至 JD-05 五条官方文本的正文。"""
    text = SRC.read_text(encoding="utf-8")
    # 只取官方 JD 段落，排除第三方交叉验证样本
    official = text.split("## 交叉验证样本")[0]
    parts = re.split(r"## JD-0[1-5]", official)
    jds = [p.strip() for p in parts[1:] if p.strip()]
    return jds


def main():
    jds = load_official_jds()
    print(f"官方 JD 条数：{len(jds)}")
    print("=" * 72)
    print(f"{'能力维度':<22}{'总命中':>8}{'覆盖JD数':>10}{'命中关键词（按次数降序）'}")
    print("-" * 72)

    results = []
    for dim, keywords in DIMENSIONS.items():
        total = 0
        covered_jds = 0
        per_kw = {}
        for kw in keywords:
            cnt = sum(jd.count(kw) for jd in jds)
            if cnt:
                per_kw[kw] = cnt
                total += cnt
        for jd in jds:
            if any(kw in jd for kw in keywords):
                covered_jds += 1
        results.append((dim, total, covered_jds, per_kw))

    for dim, total, covered, per_kw in sorted(results, key=lambda x: -x[1]):
        top = "、".join(f"{k}×{v}" for k, v in
                       sorted(per_kw.items(), key=lambda x: -x[1])[:6])
        print(f"{dim:<22}{total:>8}{covered:>10}  {top}")

    print("-" * 72)
    print("说明：'覆盖JD数' 指该维度的任一关键词在几条 JD 中出现；")
    print("      '总命中' 为关键词出现次数之和，同一词多处出现会累加。")


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""双岗 JD 关键词统计：分别统计岗位 A / 岗位 B 的能力词频。

用途：为两套评分卡各自的权重提供数据依据，而不是拍脑袋。
方法：中文不做分词，改用「关键词表 + 子串匹配」，可复现、零依赖、可解释。

运行：python jd_keyword_analysis.py
"""

import re
from pathlib import Path

BASE = Path(__file__).resolve().parent
SRC = BASE / "jd_sources.md"

# 统一能力维度 -> 同义/近义关键词。
# 两个岗位共用同一套维度，用户只需输入一次；每套评分卡只使用其中 6 项计分。
DIMENSIONS = {
    "数据分析与Excel": [
        "数据", "数据分析", "Excel", "数据透视表", "VLOOKUP", "统计函数",
        "数据敏感", "逻辑分析", "SQL", "Python", "投放数据", "复盘",
        "归因", "AB 实验", "AB实验", "监控", "指标",
    ],
    "广告投放平台实操": [
        "巨量引擎", "腾讯广告", "快手", "投放", "账户", "计划搭建",
        "素材上传", "定向", "预算", "出价", "启停", "止损", "放量",
        "调价", "信息流", "效果广告",
    ],
    "新媒体账号运营": [
        "小红书", "抖音", "账号运营", "选题", "热点", "视频号", "社群",
        "直播", "推广", "矩阵", "IP账号", "内容二创",
    ],
    "内容文案与素材": [
        "文案", "素材", "作图", "Canva", "稿定", "PS", "剪映",
        "创意", "图文", "笔记", "制作", "内容策划",
    ],
    "AI工具应用": [
        "AI", "人工智能", "AI工具", "AIGC", "大模型", "Prompt", "主流AI",
    ],
    "行业认知与用户洞察": [
        "行业", "用户", "客户", "B端", "SaaS", "企业服务", "网服",
        "电商", "游戏", "音乐", "调研", "洞察", "用户特点", "行业用户",
    ],
    "沟通协作与执行力": [
        "沟通", "协作", "责任心", "执行力", "学习", "主动", "自驱",
        "严谨", "细致", "抗压",
    ],
    "专业与学历背景": [
        "本科", "学历", "专业", "新闻", "传媒", "广告学", "统计学",
        "数据科学", "计算机", "中文", "市场营销", "研究生", "研一",
    ],
    "实习投入度": [
        "实习", "出勤", "每周", "个月", "长期", "全勤", "到岗",
    ],
}

# 哪套评分卡使用哪些维度计分（其余维度只作背景提示）
SCORED = {
    "A 广告行业运营": [
        "数据分析与Excel", "广告投放平台实操", "内容文案与素材",
        "AI工具应用", "行业认知与用户洞察", "沟通协作与执行力",
    ],
    "B 新媒体内容运营": [
        "新媒体账号运营", "内容文案与素材", "AI工具应用",
        "行业认知与用户洞察", "数据分析与Excel", "沟通协作与执行力",
    ],
}


def load_jd(marker: str, next_marker: str) -> str:
    """从 jd_sources.md 中截取指定岗位的正文段落。"""
    text = SRC.read_text(encoding="utf-8")
    start = text.index(marker)
    end = text.index(next_marker, start)
    return text[start:end]


def count_dimensions(jd_text: str) -> dict[str, tuple[int, dict[str, int]]]:
    results = {}
    for dim, keywords in DIMENSIONS.items():
        per_kw = {}
        for kw in keywords:
            cnt = jd_text.count(kw)
            if cnt:
                per_kw[kw] = cnt
        total = sum(per_kw.values())
        results[dim] = (total, per_kw)
    return results


def report(key: str, title: str, jd_text: str) -> None:
    counts = count_dimensions(jd_text)
    scored_dims = SCORED[key]
    print("=" * 74)
    print(title)
    print("=" * 74)
    print(f"{'能力维度':<20}{'命中':>6}{'计分':>6}  高频词")
    print("-" * 74)
    for dim, (total, per_kw) in sorted(counts.items(), key=lambda x: -x[1][0]):
        scored = "是" if dim in scored_dims else "背景"
        top = "、".join(f"{k}×{v}" for k, v in
                       sorted(per_kw.items(), key=lambda x: -x[1])[:5])
        print(f"{dim:<20}{total:>6}{scored:>6}  {top}")
    print()


def main():
    jd_a = load_jd("## 岗位 A（主 JD）", "## 岗位 B（主 JD）")
    jd_b = load_jd("## 岗位 B（主 JD）", "## 交叉验证样本")

    report("A 广告行业运营", "A 广告行业运营（投放）", jd_a)
    report("B 新媒体内容运营", "B 新媒体内容运营", jd_b)

    print("-" * 74)
    print("说明：'命中'为关键词出现次数之和（子串匹配，如『数据』会计入『数据分析』），")
    print("      仅用于判断相对强弱，不等同于精确词频；'计分'列标出该维度是否计入本岗位评分卡。")


if __name__ == "__main__":
    main()

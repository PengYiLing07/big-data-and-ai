# -*- coding: utf-8 -*-
"""
阴阳师玩家评论抓取与脱敏脚本
================================
用途：为《阴阳师玩家评论·新闻跟进价值分诊器》作业采集真实评论数据。

数据来源（均为公开可访问、有明确出处的合规来源）：
  1. App Store 中国区官方公开评论 JSON 接口
     https://itunes.apple.com/cn/rss/customerreviews/page=N/id=895670960/sortby=mostrecent/json
     App：阴阳师（网易移动游戏），App ID = 895670960
  2. TapTap 阴阳师评价页（公开 JSON-LD）
     https://www.taptap.cn/app/12492/review

产出文件（同目录 data/ 下）：
  - raw_comments.csv   脱敏原表：稳定编号 / 来源 / 采集时间 / 原文定位 / 脱敏原文 / 评分 / 标题
  - clean_comments.csv 清洗表：去空、去过短、去重（稳定编号连续重排）

脱敏规则：
  - 昵称一律替换为「来源_序号」，不保留任何用户昵称
  - 正文中的手机号、QQ、邮箱、网址、订单号等用 [已脱敏] 替换
  - 保留原文定位（接口页码 / 评论独立 URL）以便逐条回查核实

合规提示：
  - 仅抓取公开可见字段，不碰登录墙、不抓隐私字段
  - 抓取量温和（App Store 10 页 × 50 条 = 500 条，TapTap 首页精选 10 条），加间隔休眠
  - 评论内容仅作课程作业文本分析，属用户陈述，不等于已证实事实

运行：
  python fetch_comments.py
"""

import csv
import hashlib
import json
import re
import time
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

APP_ID = "895670960"
APPSTORE_URL = (
    "https://itunes.apple.com/cn/rss/customerreviews/"
    "page={page}/id={appid}/sortby=mostrecent/json"
)
TAPTAP_URL = "https://www.taptap.cn/app/12492/review"
APPSTORE_PAGES = 10          # 单页 50 条，10 页约 500 条
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
CST = timezone(timedelta(hours=8))
DATA_DIR = Path(__file__).parent / "data"

# 脱敏正则：手机号 / QQ / 邮箱 / 网址 / 长数字串（疑似订单号、UID）
SENSITIVE_PATTERNS = [
    re.compile(r"1[3-9]\d{9}"),                       # 手机号
    re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),  # 邮箱
    re.compile(r"https?://\S+"),                       # 网址
    re.compile(r"(?<!\d)\d{8,}(?!\d)"),                # 8 位以上连续数字
]


def now_str() -> str:
    return datetime.now(CST).strftime("%Y-%m-%d %H:%M:%S")


def desensitize(text: str) -> str:
    """去掉可定位到个人的信息，保留评论语义。"""
    if not text:
        return ""
    out = text
    for pat in SENSITIVE_PATTERNS:
        out = pat.sub("[已脱敏]", out)
    return out.strip()


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.load(resp)


def fetch_html(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def collect_appstore() -> list[dict]:
    rows = []
    for page in range(1, APPSTORE_PAGES + 1):
        url = APPSTORE_URL.format(page=page, appid=APP_ID)
        try:
            feed = fetch_json(url)["feed"]
        except Exception as exc:  # 某页失败不中断整体
            print(f"  [App Store] 第 {page} 页获取失败：{exc}")
            continue
        entries = feed.get("entry", [])
        # 第一条通常是 App 自身信息，没有 im:rating，需过滤
        idx = 0
        for e in entries:
            if not e.get("im:rating"):
                continue
            idx += 1
            rating = e.get("im:rating", {}).get("label", "")
            title = e.get("title", {}).get("label", "")
            body = e.get("content", {}).get("label", "")
            date = e.get("updated", {}).get("label", "")
            nickname = e.get("author", {}).get("name", {}).get("label", "")
            rows.append({
                "来源": "App Store 中国区",
                "来源序号": f"AS-P{page:02d}-{idx:02d}",
                "采集时间": now_str(),
                "原文定位": f"App Store 阴阳师(id={APP_ID}) 评论页 page={page} 第{idx}条",
                "脱敏昵称": f"AS用户_{page:02d}{idx:02d}",  # 昵称不保留，仅留匿名代号
                "评分": rating,
                "标题": desensitize(title),
                "脱敏正文": desensitize(body),
                "_raw_nick": nickname,  # 仅用于去重，不写入文件
            })
        time.sleep(0.3)
    return rows


def collect_taptap() -> list[dict]:
    rows = []
    try:
        html = fetch_html(TAPTAP_URL)
    except Exception as exc:
        print(f"  [TapTap] 页面获取失败：{exc}")
        return rows
    m = re.search(
        r'<script type="application/ld\+json" data-hid="app-review-list-ld-json">(.*?)</script>',
        html, re.S,
    )
    if not m:
        print("  [TapTap] 未找到 JSON-LD 评论数据")
        return rows
    graph = json.loads(m.group(1)).get("@graph", [])
    for i, g in enumerate(graph, 1):
        if g.get("@type") != "Review":
            continue
        url = g.get("url", "")
        body = g.get("reviewBody", "")
        date = g.get("datePublished", "")
        rating = g.get("reviewRating", {}).get("ratingValue", "")
        rows.append({
            "来源": "TapTap 阴阳师评价页",
            "来源序号": f"TT-{i:02d}",
            "采集时间": now_str(),
            "原文定位": url,  # 独立评论 URL，可直接回查
            "脱敏昵称": f"TT用户_{i:02d}",
            "评分": rating,
            "标题": "",
            "脱敏正文": desensitize(body),
            "_raw_nick": g.get("author", {}).get("name", ""),
        })
    return rows


def assign_ids_and_write(rows: list[dict], path: Path, prefix: str) -> None:
    fields = ["稳定编号", "来源", "来源序号", "采集时间", "原文定位",
              "脱敏昵称", "评分", "标题", "脱敏正文"]
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for i, r in enumerate(rows, 1):
            item = {k: r.get(k, "") for k in fields}
            item["稳定编号"] = f"{prefix}-{i:04d}"
            w.writerow(item)


def clean_rows(rows: list[dict]) -> list[dict]:
    """去空、去过短、去重（正文 + 标题哈希去重，保留最早一条）。"""
    seen = set()
    cleaned = []
    for r in rows:
        text = (r.get("脱敏正文") or "").strip()
        if len(text) < 5:            # 过短无分析价值
            continue
        key = hashlib.md5((text + "|" + (r.get("标题") or "")).encode("utf-8")).hexdigest()
        if key in seen:
            continue
        seen.add(key)
        cleaned.append(r)
    return cleaned


def main() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    print("开始采集阴阳师公开评论……")
    appstore = collect_appstore()
    print(f"  App Store 中国区：{len(appstore)} 条")
    taptap = collect_taptap()
    print(f"  TapTap 评价页：{len(taptap)} 条")
    all_rows = appstore + taptap

    assign_ids_and_write(all_rows, DATA_DIR / "raw_comments.csv", "RAW")
    cleaned = clean_rows(all_rows)
    assign_ids_and_write(cleaned, DATA_DIR / "clean_comments.csv", "C")

    print(f"脱敏原表：{len(all_rows)} 条 → data/raw_comments.csv")
    print(f"清洗去重表：{len(cleaned)} 条 → data/clean_comments.csv")
    print("采集时间：", now_str())
    print("提示：稳定编号一经生成请勿改动；标注表以此编号关联原表。")


if __name__ == "__main__":
    main()

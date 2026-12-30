# -*- coding: utf-8 -*-
"""
B 站阴阳师视频 + 评论区玩家评论抓取脚本
==========================================
用途：为《阴阳师玩家评论·新闻跟进价值分诊器》作业补充「视频级爆款预测」数据。

注（2026-12-30）：现行 B 线主表由 fetch_balanced.py 均衡重采生成（官号约 1/4 + 同人二创玩家作品为主，391 条）；
本脚本保留为早期 400 条热度抓取的历史抓取器，仅作留档，默认不在现行流程中运行。

对齐老师输入框示例（爆款预测分类器）的数据结构：
  选题题目(title) + 脚本/简介(summary) + 可量化指标(点赞/评论/收藏/播放/投币/分享)
  → 将指标压缩成序 → 标注 label(爆款=1 / 非爆款=0)
  输出 UTF-8 带 BOM 的 CSV，WPS 打开中文不乱码。

数据来源（B 站公开接口，合规抓取）：
  - 视频搜索：api.bilibili.com/x/web-interface/search/type
  - 视频详情：api.bilibili.com/x/web-interface/view
  - 热门评论：api.bilibili.com/x/v2/reply/main
  仅取公开字段，不碰登录墙与隐私字段；未登录状态每条视频返回 3 条热门评论。

产出文件（data/ 下）：
  - bilibili_videos.csv      视频级表：title/summary/量化指标/UP主/URL/发布日期
  - bilibili_comments.csv    评论区玩家评论：脱敏正文/来源视频/原文定位/点赞数
  - 爆款预测标注样本_模板.csv  对齐老师示例(title,summary,label…)，label 由指标压缩成序

脱敏规则：
  - UP主、评论用户名替换为匿名代号
  - 正文手机号、邮箱、网址、长数字串替换为 [已脱敏]
  - 保留视频 BV 号与评论 rpid 作原文定位

运行：
  python fetch_bilibili.py
"""

import csv
import hashlib
import http.cookiejar
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")
CST = timezone(timedelta(hours=8))
DATA_DIR = Path(__file__).parent / "data"

KEYWORDS = ["阴阳师手游", "阴阳师 式神", "阴阳师 CG", "阴阳师 攻略",
            "阴阳师 抽卡", "阴阳师 剧情"]
PAGES_PER_KEYWORD = 8          # 每关键词 8 页，每页约 20 条（6 关键词共约 609 条强相关候选）
MAX_VIDEOS = 400               # 最多取 400 条视频抓详情与评论（去重后约 350+ 条真实视频）
# B 线爆款概率只依赖视频级表（标题/简介/互动量），不依赖评论区；
# 加 --with-comments 才抓热门评论，默认跳过评论以加速并保持旧 bilibili_comments.csv 不动（A 线回连依赖它）。
WITH_COMMENTS = "--with-comments" in sys.argv
SENSITIVE = [
    re.compile(r"1[3-9]\d{9}"),
    re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    re.compile(r"https?://\S+"),
    re.compile(r"(?<!\d)\d{8,}(?!\d)"),
]


def now_str() -> str:
    return datetime.now(CST).strftime("%Y-%m-%d %H:%M:%S")


def desensitize(text: str) -> str:
    out = text or ""
    for pat in SENSITIVE:
        out = pat.sub("[已脱敏]", out)
    return out.strip()


def clean_html(s: str) -> str:
    return re.sub(r"<.*?>", "", s or "").replace("&quot;", '"').replace("&amp;", "&")


def make_opener():
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    op.open(urllib.request.Request("https://www.bilibili.com/",
                                   headers={"User-Agent": UA}), timeout=8)
    return op


def get_json(op, url: str, timeout: int = 8, retries: int = 2) -> dict:
    """短超时 + 有限重试，避免单条请求把整批抓取卡死。"""
    last = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA,
                                                       "Referer": "https://www.bilibili.com/"})
            with op.open(req, timeout=timeout) as r:
                return json.load(r)
        except Exception as exc:
            last = exc
            if attempt < retries:
                time.sleep(0.4)
    raise last


def search_videos(op) -> list[dict]:
    found = {}
    for kw in KEYWORDS:
        q = urllib.parse.quote(kw)
        for page in range(1, PAGES_PER_KEYWORD + 1):
            url = (f"https://api.bilibili.com/x/web-interface/search/type"
                   f"?search_type=video&keyword={q}&order=click&page={page}")
            try:
                d = get_json(op, url, timeout=8, retries=1)
            except Exception as exc:
                print(f"  [搜索] {kw} p{page} 失败: {exc}", flush=True)
                continue
            for v in (d.get("data") or {}).get("result") or []:
                bvid = v.get("bvid")
                if not bvid or bvid in found:
                    continue
                # 只保留与阴阳师强相关的视频（标题或UP主含关键词）
                title = clean_html(v.get("title", ""))
                author = v.get("author", "")
                if ("阴阳师" not in title) and ("阴阳师" not in author):
                    continue
                found[bvid] = {"bvid": bvid, "搜索标题": title, "搜索UP主": author}
            time.sleep(0.35)
    return list(found.values())


def fetch_video_detail(op, bvid: str) -> dict | None:
    try:
        d = get_json(op, f"https://api.bilibili.com/x/web-interface/view?bvid={bvid}")
    except Exception as exc:
        print(f"  [详情] {bvid} 失败: {exc}")
        return None
    if d.get("code") != 0:
        return None
    v = d["data"]
    s = v["stat"]
    pub = datetime.fromtimestamp(v.get("pubdate", 0), CST).strftime("%Y-%m-%d")
    return {
        "bvid": bvid,
        "aid": v["aid"],
        "标题": v["title"],
        "简介": (v.get("desc") or "").strip().replace("\n", " "),
        "UP主": v["owner"]["name"],
        "发布日期": pub,
        "播放量": s["view"],
        "点赞量": s["like"],
        "投币量": s["coin"],
        "收藏量": s["favorite"],
        "评论数": s["reply"],
        "分享数": s["share"],
        "原视频URL": f"https://www.bilibili.com/video/{bvid}",
        "采集时间": now_str(),
    }


def fetch_hot_comments(op, aid: int, bvid: str, limit: int = 3) -> list[dict]:
    try:
        d = get_json(op, f"https://api.bilibili.com/x/v2/reply/main?type=1&oid={aid}&mode=3&next=0")
    except Exception as exc:
        print(f"  [评论] {bvid} 失败: {exc}")
        return []
    reps = (d.get("data") or {}).get("replies") or []
    out = []
    for r in reps[:limit]:
        body = r.get("content", {}).get("message", "")
        if len(body.strip()) < 4:
            continue
        rpid = r.get("rpid", "")
        out.append({
            "脱敏正文": desensitize(body),
            "来源视频": bvid,
            "原文定位": f"https://www.bilibili.com/video/{bvid}#reply{rpid}",
            "评论点赞数": r.get("like", 0),
            "采集时间": now_str(),
        })
    return out


def write_csv(path: Path, rows: list[dict], fields: list[str], id_prefix: str = "") -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for i, r in enumerate(rows, 1):
            item = {k: r.get(k, "") for k in fields}
            if "稳定编号" in fields and id_prefix:
                item["稳定编号"] = f"{id_prefix}-{i:04d}"
            w.writerow(item)


def compress_to_rank(videos: list[dict]) -> list[dict]:
    """把点赞/评论/收藏三项量化指标压缩成序（归一化求和后排序），给出分位与爆款候选。"""
    # 用点赞+评论+收藏三项（老师输入框点名的可量化指标），各自按全样本最大-最小归一化
    metrics = ["点赞量", "评论数", "收藏量"]
    for m in metrics:
        vals = [v[m] for v in videos]
        lo, hi = min(vals), max(vals)
        span = hi - lo if hi > lo else 1
        for v in videos:
            v[f"_{m}_norm"] = (v[m] - lo) / span
    for v in videos:
        v["热度分序"] = round(v["_点赞量_norm"] + v["_评论数_norm"] + v["_收藏量_norm"], 4)
    ranked = sorted(videos, key=lambda x: -x["热度分序"])
    n = len(ranked)
    for i, v in enumerate(ranked, 1):
        v["热度排名"] = i
        v["热度分位"] = round((n - i + 1) / n, 4)
    return ranked


CACHE = DATA_DIR / ("_bilibili_cache_full.json" if WITH_COMMENTS else "_bilibili_cache.json")


def save_cache(videos, comments, candidates):
    """增量落盘：每抓若干条即保存，中途中断也能续抓，不丢进度。"""
    CACHE.write_text(json.dumps({"videos": videos, "comments": comments,
                                 "candidates": candidates}, ensure_ascii=False),
                     encoding="utf-8")


def main() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    deadline = time.time() + 540   # 最多跑 9 分钟，到点用已抓数据产出，杜绝无限卡死
    cached = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    videos = cached.get("videos", [])
    comments = cached.get("comments", [])
    candidates = cached.get("candidates", [])
    done_bvids = {v["bvid"] for v in videos}

    op = make_opener()
    if not candidates:
        print("1) 搜索阴阳师相关视频……", flush=True)
        candidates = search_videos(op)
        print(f"   命中相关视频 {len(candidates)} 条，取前 {min(MAX_VIDEOS, len(candidates))} 条抓详情", flush=True)
        candidates = candidates[:MAX_VIDEOS]
        save_cache(videos, comments, candidates)

    todo = [c for c in candidates if c["bvid"] not in done_bvids]
    print(f"2) 抓详情：已完成 {len(done_bvids)} 条，待抓 {len(todo)} 条", flush=True)
    for i, c in enumerate(todo, 1):
        if time.time() > deadline:
            print(f"   到达时间上限，已抓 {len(videos)} 条，先据现有数据产出（可重跑续抓）", flush=True)
            break
        v = fetch_video_detail(op, c["bvid"])
        if v:
            v["UP主代号"] = f"UP_{hashlib.md5(v['UP主'].encode('utf-8')).hexdigest()[:6]}"
            videos.append(v)
            done_bvids.add(c["bvid"])
            if WITH_COMMENTS:
                cmts = fetch_hot_comments(op, v["aid"], v["bvid"])
                for j, cm in enumerate(cmts, 1):
                    cm["稳定编号"] = f"BC-{len(comments)+j:04d}"
                    cm["脱敏昵称"] = f"B站用户_{v['bvid']}_{j}"
                    comments.append(cm)
        if i % 10 == 0:
            save_cache(videos, comments, candidates)
            print(f"   已处理 {i}/{len(todo)} 条，累计有效视频 {len(videos)} 条", flush=True)
        time.sleep(0.15)
    save_cache(videos, comments, candidates)

    # 清洗去重视频（按 bvid）
    seen = set(); uniq = []
    for v in videos:
        if v["bvid"] in seen:
            continue
        seen.add(v["bvid"]); uniq.append(v)
    videos = uniq

    # 指标压缩成序
    videos = compress_to_rank(videos)

    # 视频级表
    video_fields = ["稳定编号", "bvid", "标题", "简介", "UP主代号", "发布日期",
                    "播放量", "点赞量", "投币量", "收藏量", "评论数", "分享数",
                    "热度分序", "热度排名", "热度分位", "原视频URL", "采集时间"]
    for i, v in enumerate(videos, 1):
        v["稳定编号"] = f"BV-{i:04d}"
        # 对齐老师示例列名：title / summary
        v["title"] = v["标题"]
        v["summary"] = v["简介"]
    write_csv(DATA_DIR / "bilibili_videos.csv", videos, video_fields, "BV")

    # 评论区玩家评论表（仅 --with-comments 时写；否则保留旧表，A 线回连依赖它）
    comment_fields = ["稳定编号", "脱敏昵称", "脱敏正文", "来源视频", "原文定位",
                      "评论点赞数", "采集时间"]
    if WITH_COMMENTS:
        write_csv(DATA_DIR / "bilibili_comments.csv", comments, comment_fields, "BC")
    else:
        print("  跳过评论抓取，保留既有 data/bilibili_comments.csv 不动（A 线回连依赖）")

    # 对齐老师示例的标注模板：title, summary, 量化指标, label（前20%爆款=1，后20%=0，中间留空待判）
    n = len(videos)
    top_k = max(1, int(n * 0.2))
    sample_fields = ["title", "summary", "点赞量", "评论数", "收藏量", "热度分序", "label", "bvid"]
    samples = []
    for i, v in enumerate(videos):
        if i < top_k:
            label = 1
        elif i >= n - top_k:
            label = 0
        else:
            label = ""  # 中间段留给人工按标准判定
        samples.append({"title": v["标题"], "summary": v["简介"],
                        "点赞量": v["点赞量"], "评论数": v["评论数"],
                        "收藏量": v["收藏量"], "热度分序": v["热度分序"],
                        "label": label, "bvid": v["bvid"]})
    write_csv(DATA_DIR / "爆款预测标注样本_模板.csv", samples, sample_fields)

    # 对齐老师示例的 32 条精简样本：按热度分序取前 16(label=1) / 后 16(label=0)，正负平衡
    # videos 已按热度分序降序排列（compress_to_rank 返回值）
    half = 16
    pick32 = videos[:half] + videos[-half:]
    samples32 = []
    for idx, v in enumerate(pick32):
        label = 1 if idx < half else 0
        samples32.append({"title": v["标题"], "summary": v["简介"],
                          "点赞量": v["点赞量"], "评论数": v["评论数"],
                          "收藏量": v["收藏量"], "热度分序": v["热度分序"],
                          "label": label, "bvid": v["bvid"]})
    write_csv(DATA_DIR / "爆款预测标注样本_32条.csv", samples32, sample_fields)

    print(f"\n完成：视频 {len(videos)} 条、评论区玩家评论 {len(comments)} 条")
    print(f"  data/bilibili_videos.csv        视频级表(含热度分序)")
    print(f"  data/bilibili_comments.csv      评论区玩家评论")
    print(f"  data/爆款预测标注样本_模板.csv   对齐老师示例(title/summary/label)")
    print(f"  data/爆款预测标注样本_32条.csv   前16/后16 正负平衡精简样本")
    print(f"  采集时间 {now_str()}")


if __name__ == "__main__":
    main()

"""重采 B 线均衡视频主表：官号约 1/4，其余为同人二创 / 玩家 UP 作品。

保留旧 400 条里的非官号与部分官号（均匀抽样保持热度分布），
新增同人二创关键词抓取的玩家作品，统一重算热度分序 / 排名 / 分位 / 爆款标签。
不动 bilibili_comments.csv（A 线回连依赖）。
"""
import csv
import hashlib
import json
import random
import re
import sys
import time
import urllib.parse
from pathlib import Path

import fetch_bilibili as fb

DATA = fb.DATA_DIR
CACHE = DATA / "_balanced_cache.json"
OFFICIAL_UP = "UP_c1f978"          # 网易阴阳师手游
OFFICIAL_NAME = "网易阴阳师手游"
TARGET_TOTAL = 400
OFFICIAL_KEEP = 100                # 约 1/4
OLD_FAN_KEEP = 120                 # 旧表非官号均匀保留
NEW_FAN_KEEP = TARGET_TOTAL - OFFICIAL_KEEP - OLD_FAN_KEEP  # 171 条新同人二创（391-100-120）

# 同人二创 / 玩家自制关键词
FAN_KWS = [
    "阴阳师 同人", "阴阳师 手书", "阴阳师 手绘", "阴阳师 混剪",
    "阴阳师 同人曲", "阴阳师 剪辑", "阴阳师 MMD", "阴阳师 二创",
    "阴阳师 沙雕", "阴阳师 翻唱", "阴阳师 鬼畜", "阴阳师 群像",
    "阴阳师 整活", "阴阳师 剧情向",
]
PAGES_PER_KW = 4

# 强相关信号：与《阴阳师》手游相关，排除「道教阴阳师 / 日本平安阴阳师」等无关内容
REL = re.compile(
    r"阴阳师|式神|晴明|大天狗|茨木|酒吞|姑获鸟|阿修罗|须佐|SP|崽|痒痒鼠|"
    r"勾玉|御魂|逢魔|魂土|突破|寮|庭院|结界|绘卷|花合战|典藏|皮肤|抽卡|"
    r"同人|手书|手绘|混剪|二创|MMD|MAD|翻唱|鬼畜|群像|整活|沙雕| cg",
    re.I,
)
NOISE = re.compile(
    r"道教|大破日本|日本邪术|百鬼夜行.*电影|平安时代.*最强|电视剧|动画番剧|"
    r"经典珍藏|未删减|全\d+集|解说.*日本|贞子|阴阳师.*(1|2|3)版",
    re.I,
)
FAN_FEAT = re.compile(r"同人|二创|手书|手绘|混剪|剪辑|MMD|MAD|翻唱|鬼畜|群像|整活|沙雕|原创|踩点|燃向", re.I)


NUM_FIELDS = ["播放量", "点赞量", "投币量", "收藏量", "评论数", "分享数"]


def to_num(v: dict) -> dict:
    for k in NUM_FIELDS:
        try:
            v[k] = int(float(v[k]))
        except Exception:
            v[k] = 0
    return v


def is_strong_rel(title: str, author: str, desc: str = "") -> bool:
    text = f"{title} {author} {desc[:120]}"
    if NOISE.search(text):
        return False
    return bool(REL.search(title) or REL.search(author) or (REL.search(desc[:120]) and "阴阳师" in text))


def evenly_pick(items: list[dict], k: int) -> list[dict]:
    """按当前热度分序均匀抽样 k 条，保持热度分布不被截断。"""
    items = sorted(items, key=lambda x: -float(x["热度分序"]))
    n = len(items)
    if k >= n:
        return items
    if k <= 1:
        return items[:1]
    idx = sorted({round(i * (n - 1) / (k - 1)) for i in range(k)})
    return [items[i] for i in idx]


def search_fan_candidates(op) -> list[dict]:
    found = {}
    for kw in FAN_KWS:
        q = urllib.parse.quote(kw)
        for page in range(1, PAGES_PER_KW + 1):
            url = (f"https://api.bilibili.com/x/web-interface/search/type"
                   f"?search_type=video&keyword={q}&order=click&page={page}")
            try:
                d = fb.get_json(op, url, timeout=8, retries=1)
            except Exception as exc:
                print(f"  [搜索] {kw} p{page} 失败: {exc}", flush=True)
                continue
            for v in (d.get("data") or {}).get("result") or []:
                bvid = v.get("bvid")
                if not bvid or bvid in found:
                    continue
                title = fb.clean_html(v.get("title", ""))
                author = v.get("author", "")
                if OFFICIAL_NAME in author or "阴阳师手游" in author:
                    continue
                if not is_strong_rel(title, author):
                    continue
                found[bvid] = {"bvid": bvid, "搜索标题": title, "搜索UP主": author}
            time.sleep(0.25)
        print(f"  [搜索] {kw} 累计候选 {len(found)}", flush=True)
    return list(found.values())


def main():
    DATA.mkdir(exist_ok=True)
    deadline = time.time() + 480  # 8 分钟硬上限

    old = [to_num(r) for r in csv.DictReader((DATA / "bilibili_videos.csv").open(encoding="utf-8-sig"))]
    old_bvids = {r["bvid"] for r in old}
    old_official = [r for r in old if r["UP主代号"] == OFFICIAL_UP]
    old_fan = [r for r in old if r["UP主代号"] != OFFICIAL_UP]
    print(f"旧表 {len(old)} 条：官号 {len(old_official)} / 非官号 {len(old_fan)}", flush=True)

    cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    candidates = cache.get("candidates", [])
    details = cache.get("details", [])
    done = {v["bvid"] for v in details}

    op = fb.make_opener()
    if not candidates:
        print("1) 搜索同人二创候选……", flush=True)
        candidates = search_fan_candidates(op)
        candidates = [c for c in candidates if c["bvid"] not in old_bvids]
        CACHE.write_text(json.dumps({"candidates": candidates, "details": []}, ensure_ascii=False), encoding="utf-8")
    todo = [c for c in candidates if c["bvid"] not in done]
    print(f"2) 抓详情：已完成 {len(done)}，待抓 {len(todo)}（目标新同人二创 {NEW_FAN_KEEP + 40} 条）", flush=True)
    need = NEW_FAN_KEEP + 40
    for i, c in enumerate(todo, 1):
        if len(details) >= need or time.time() > deadline:
            break
        v = fb.fetch_video_detail(op, c["bvid"])
        if v and is_strong_rel(v["标题"], v["UP主"], v["简介"]):
            if OFFICIAL_NAME in v["UP主"] or "阴阳师手游" in v["UP主"]:
                continue
            v["UP主代号"] = f"UP_{hashlib.md5(v['UP主'].encode('utf-8')).hexdigest()[:6]}"
            v["_fan_feat"] = bool(FAN_FEAT.search(v["标题"]))
            details.append(v)
            done.add(c["bvid"])
        if i % 10 == 0:
            CACHE.write_text(json.dumps({"candidates": candidates, "details": details}, ensure_ascii=False), encoding="utf-8")
            print(f"   已扫 {i}/{len(todo)}，有效同人二创 {len(details)}", flush=True)
        time.sleep(0.15)
    CACHE.write_text(json.dumps({"candidates": candidates, "details": details}, ensure_ascii=False), encoding="utf-8")

    # 先统一重算全部候选热度分序（与新抓同批可比）
    merged_pool = fb.compress_to_rank([dict(v) for v in details])
    fan_feat = [v for v in merged_pool if v.get("_fan_feat")]
    fan_other = [v for v in merged_pool if not v.get("_fan_feat")]
    # 优先保留二创特征明显的，其余补足
    new_pick = evenly_pick(fan_feat, min(len(fan_feat), NEW_FAN_KEEP))
    if len(new_pick) < NEW_FAN_KEEP:
        rest = evenly_pick([v for v in fan_other if v["bvid"] not in {x["bvid"] for x in new_pick}],
                           NEW_FAN_KEEP - len(new_pick))
        new_pick += rest
    print(f"3) 新同人二创入选 {len(new_pick)}（其中二创特征标题 {sum(1 for v in new_pick if v.get('_fan_feat'))}）", flush=True)

    # 旧表官号与非官号均匀抽样
    keep_official = evenly_pick([dict(v) for v in old_official], OFFICIAL_KEEP)
    keep_old_fan = evenly_pick([dict(v) for v in old_fan], OLD_FAN_KEEP)

    all_rows = keep_official + keep_old_fan + new_pick
    # 去重按 bvid
    seen = set(); final = []
    for v in all_rows:
        if v["bvid"] in seen:
            continue
        seen.add(v["bvid"]); final.append(v)
    final = fb.compress_to_rank(final)  # 合并后按同一口径重算热度分序/排名/分位

    fan_title = sum(1 for v in final if FAN_FEAT.search(v["标题"]))
    off_cnt = sum(1 for v in final if v["UP主代号"] == OFFICIAL_UP)
    print(f"4) 最终 {len(final)} 条 | 官号 {off_cnt} ({off_cnt/len(final):.1%}) | 二创特征标题 {fan_title} | 账号数 {len({v['UP主代号'] for v in final})}", flush=True)

    video_fields = ["稳定编号", "bvid", "标题", "简介", "UP主代号", "发布日期",
                    "播放量", "点赞量", "投币量", "收藏量", "评论数", "分享数",
                    "热度分序", "热度排名", "热度分位", "原视频URL", "采集时间"]
    for i, v in enumerate(final, 1):
        v["稳定编号"] = f"BV-{i:04d}"
        v["title"] = v["标题"]
        v["summary"] = v["简介"]
    fb.write_csv(DATA / "bilibili_videos.csv", final, video_fields, "BV")

    # 同步老师示例对齐的两份样本表
    n = len(final); top_k = max(1, int(n * 0.2))
    sample_fields = ["title", "summary", "点赞量", "评论数", "收藏量", "热度分序", "label", "bvid"]
    samples = []
    for i, v in enumerate(final):
        label = 1 if i < top_k else (0 if i >= n - top_k else "")
        samples.append({"title": v["标题"], "summary": v["简介"],
                        "点赞量": v["点赞量"], "评论数": v["评论数"], "收藏量": v["收藏量"],
                        "热度分序": v["热度分序"], "label": label, "bvid": v["bvid"]})
    fb.write_csv(DATA / "爆款预测标注样本_模板.csv", samples, sample_fields)
    half = 16
    pick32 = final[:half] + final[-half:]
    samples32 = [{"title": v["标题"], "summary": v["简介"],
                  "点赞量": v["点赞量"], "评论数": v["评论数"], "收藏量": v["收藏量"],
                  "热度分序": v["热度分序"], "label": 1 if idx < half else 0, "bvid": v["bvid"]}
                 for idx, v in enumerate(pick32)]
    fb.write_csv(DATA / "爆款预测标注样本_32条.csv", samples32, sample_fields)
    print("5) 已写出 bilibili_videos.csv 与两份样本表；bilibili_comments.csv 未动", flush=True)


if __name__ == "__main__":
    main()

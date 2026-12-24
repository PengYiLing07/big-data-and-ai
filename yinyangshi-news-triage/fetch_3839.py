# -*- coding: utf-8 -*-
"""抓取好游快爆《阴阳师》真实玩家评价（第三个合规公开来源）。

接口：https://www.3839.com/app/comment.php?ac=get_comment_list&pid=1&fid=76473&m=pc&v=1.0&page=N
公开 JSON，3931 条评价、158 页、每页 20 条，含评分/正文/时间/地区/设备/点赞/评论 ID。
- 稳定编号 HY-0001 起；原文定位 = https://m.3839.com/review?cid=<id>&fid=76473
- 脱敏：昵称匿名化，正文手机号/邮箱/网址/长数字串替换为 [已脱敏]
- 温和抓取：每页间隔 0.3s，只取公开字段，不碰登录与隐私字段
- 可更换：改 FID / PAGES / GAME 即可换游戏或换抓取量
"""
import csv
import json
import re
import time
import urllib.request
from datetime import datetime
from pathlib import Path

DATA = Path(__file__).parent / "data"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
FID = "76473"          # 好游快爆《阴阳师(官服)》
PAGES = 10             # 10 页 × 20 = 200 条
GAME = "阴阳师"

FIELDS = ["稳定编号", "来源", "采集时间", "原文定位", "脱敏正文", "评分",
          "发布日期", "地区", "设备", "点赞数", "评论ID"]


def desensitize(text):
    text = re.sub(r"1[3-9]\d{9}", "[已脱敏]", text)
    text = re.sub(r"[\w.\-+]+@[\w.\-]+\.\w+", "[已脱敏]", text)
    text = re.sub(r"https?://\S+|www\.\S+", "[已脱敏]", text)
    text = re.sub(r"\d{8,}", "[已脱敏]", text)
    return text.replace("\n", " ").strip()


def fetch_page(page):
    u = (f"https://www.3839.com/app/comment.php?ac=get_comment_list"
         f"&pid=1&fid={FID}&m=pc&v=1.0&page={page}")
    req = urllib.request.Request(u, headers={"User-Agent": UA, "Referer": f"https://www.3839.com/a/{FID}.htm"})
    with urllib.request.urlopen(req, timeout=10) as r:
        d = json.loads(r.read().decode("utf-8", errors="ignore"))
    return (d.get("result") or {}).get("data") or []


def main():
    DATA.mkdir(exist_ok=True)
    rows, seen = [], set()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    for p in range(1, PAGES + 1):
        try:
            cmts = fetch_page(p)
        except Exception as e:
            print(f"page {p} ERR {e}; 停止")
            break
        for c in cmts:
            cid = str(c.get("id", ""))
            body = desensitize(c.get("content") or "")
            if not cid or cid in seen or not body:
                continue
            seen.add(cid)
            ts = c.get("audit_time")
            try:
                date = datetime.fromtimestamp(int(ts)).strftime("%Y-%m-%d") if ts else c.get("time_str", "")
            except Exception:
                date = c.get("time_str", "")
            rows.append({
                "稳定编号": f"HY-{len(rows)+1:04d}",
                "来源": "好游快爆",
                "采集时间": now,
                "原文定位": f"https://m.3839.com/review?cid={cid}&fid={FID}",
                "脱敏正文": body,
                "评分": c.get("star", ""),
                "发布日期": date,
                "地区": c.get("location", ""),
                "设备": c.get("user_agent", "") or c.get("device", ""),
                "点赞数": c.get("good", "0"),
                "评论ID": cid,
            })
        if p % 5 == 0:
            print(f"  已抓 {p}/{PAGES} 页，累计 {len(rows)} 条", flush=True)
        time.sleep(0.3)

    out = DATA / "hykb_comments.csv"
    with out.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
    from collections import Counter
    print(f"生成 {out.name}：{len(rows)} 条")
    print("评分分布:", dict(Counter(r["评分"] for r in rows)))
    print("残留手机号:", sum(1 for r in rows if re.search(r"1[3-9]\d{9}", r["脱敏正文"])))
    for r in rows[:3]:
        print(" ", r["稳定编号"], "|", r["评分"] + "星", "|", r["脱敏正文"][:60])


if __name__ == "__main__":
    main()

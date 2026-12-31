# -*- coding: utf-8 -*-
"""【2026-12-31】按老师给的 4 张参考表（路线B）与用户要求，重建《阴阳师》爆款主表为 1:1 平衡版。

输入：data/bilibili_videos.csv（原 391 条均衡主表，保持不动，作原始底表）
输出：
  data/bilibili_videos_balance156.csv               供分类器/评测读取
  数据表/阴阳师爆款预测_正式样本_156条_1比1.xlsx    参照参考表的多 sheet 正式数据表

抽样规则（固定种子，可复现）：
  · 爆款 = 原表 热度排名 ≤ 78（391 条前 20%，与原口径一致），78 条全保留
  · 非爆款 = 热度排名 > 78 的 313 条，随机种子 20261231 抽 78 条
  · 共 156 条，爆款:非爆款 = 78:78 = 1:1
切分：按爆款标签分层随机（种子 20261231）
  train 94（47 爆 / 47 非16…见输出）｜validation 31｜test_locked 31
"""
import csv
import hashlib
import random
from collections import Counter
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

BASE = Path(__file__).parent
SRC = BASE / "data" / "bilibili_videos.csv"
OUT_CSV = BASE / "data" / "bilibili_videos_balance156.csv"
OUT_DIR = BASE / "数据表"
OUT_XLSX = OUT_DIR / "阴阳师爆款预测_正式样本_156条_1比1.xlsx"

HOT_N = 78                 # 391 × 20% = 78 条爆款（原口径，全部保留）
SEED_SAMPLE = 20261231     # 非爆款抽样种子
SEED_SPLIT = 20261231      # 分层切分种子
SIZE = {"train": 94, "validation": 31, "test_locked": 31}

COLS = ["样本编号", "稳定编号", "bvid", "标题", "简介", "UP主代号", "发布日期",
        "播放量", "点赞量", "投币量", "收藏量", "评论数", "分享数",
        "热度分序", "热度排名", "热度分位", "综合得分S", "爆款标签(1爆/0非)",
        "抽样组", "切分", "数据用途", "原视频URL", "采集时间"]


def load_src():
    with SRC.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 391, f"原表应为 391 条，实得 {len(rows)}"
    for r in rows:
        r["is_hot"] = 1 if int(r["热度排名"]) <= HOT_N else 0
        r["热度分序"] = float(r["热度分序"])
        for m in ("播放量", "点赞量", "投币量", "收藏量", "评论数", "分享数", "热度分位"):
            r[m + "_f"] = float(r[m])
    return rows


def main():
    rows = load_src()
    hot = sorted([r for r in rows if r["is_hot"] == 1], key=lambda r: r["稳定编号"])
    cold = sorted([r for r in rows if r["is_hot"] == 0], key=lambda r: r["稳定编号"])
    assert len(hot) == HOT_N == 78 and len(cold) == 313

    # 1) 非爆款随机抽 78（种子固定）
    pick_cold = random.Random(SEED_SAMPLE).sample(cold, HOT_N)
    picked_ids = {r["稳定编号"] for r in hot} | {r["稳定编号"] for r in pick_cold}
    assert len(picked_ids) == 156

    # 2) 分层切分：爆款 47/15/16，非爆款 47/16/15（合计 train 94、val 31、test 31）
    h = [r for r in hot]; c = [r for r in pick_cold]
    rnd = random.Random(SEED_SPLIT); rnd.shuffle(h); rnd.shuffle(c)
    split_hot = {"train": h[:47], "validation": h[47:62], "test_locked": h[62:]}
    split_cold = {"train": c[:47], "validation": c[47:63], "test_locked": c[63:]}
    assert len(split_hot["test_locked"]) == 16 and len(split_cold["test_locked"]) == 15
    split_of = {}
    for k in ("train", "validation", "test_locked"):
        for r in split_hot[k] + split_cold[k]:
            split_of[r["稳定编号"]] = k
    assert len(split_of) == 156
    assert [len(split_hot[k]) + len(split_cold[k]) for k in ("train", "validation", "test_locked")] == [94, 31, 31]

    # 3) 定稿 156 条：爆款在前按 稳定编号，非爆款在后按 稳定编号；样本编号 B001–B156
    final = sorted(hot, key=lambda r: r["稳定编号"]) + sorted(pick_cold, key=lambda r: r["稳定编号"])
    out_rows = []
    for i, r in enumerate(final, 1):
        out_rows.append({
            "样本编号": f"B{i:03d}", "稳定编号": r["稳定编号"], "bvid": r["bvid"],
            "标题": r["标题"], "简介": r["简介"], "UP主代号": r["UP主代号"],
            "发布日期": r["发布日期"], "播放量": r["播放量"], "点赞量": r["点赞量"],
            "投币量": r["投币量"], "收藏量": r["收藏量"], "评论数": r["评论数"],
            "分享数": r["分享数"], "热度分序": r["热度分序"], "热度排名": r["热度排名"],
            "热度分位": r["热度分位"], "综合得分S": r["热度分位"],
            "爆款标签(1爆/0非)": r["is_hot"],
            "抽样组": "爆款全保留" if r["is_hot"] == 1 else "非爆款随机抽中",
            "切分": split_of[r["稳定编号"]],
            "数据用途": "正式样本", "原视频URL": r["原视频URL"], "采集时间": r["采集时间"],
        })

    # 4) 写 CSV（分类器/评测读取）
    with OUT_CSV.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader(); w.writerows(out_rows)

    sha = hashlib.sha256("\n".join(r["稳定编号"] for r in final).encode()).hexdigest()

    # 5) 写多 sheet xlsx（参照老师给的路线B参考表）
    OUT_DIR.mkdir(exist_ok=True)
    wb = Workbook()
    thin = Side(style="thin", color="BFBFBF")
    BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
    HFILL = PatternFill("solid", fgColor="1F4E79")
    HFONT = Font(name="微软雅黑", bold=True, size=10, color="FFFFFF")
    TFONT = Font(name="微软雅黑", bold=True, size=14, color="1F3864")

    # ---- 数据说明 ----
    ws = wb.active; ws.title = "数据说明"
    ws["B2"] = "路线A′｜《阴阳师》B站视频爆款预测正式样本（1:1 平衡版）"; ws["B2"].font = TFONT
    ws["B3"] = "公开检索回溯 · 互动数据按采集时点留存 · 可回原视频核对 · 参照路线B参考表格式"
    ws["B3"].font = Font(name="微软雅黑", size=10, color="555555")
    info = [
        ("数据集名称", "《阴阳师》B站视频爆款预测正式样本（1:1 平衡抽样版，2026-12-31 重建）"),
        ("来源平台", "Bilibili 公开检索页（fetch_balanced.py 采集；标题/简介/互动量/发布日期/UP主代号均公开可见）"),
        ("原始底表", "data/bilibili_videos.csv（391 条均衡主表：官方号 100 条 25.6% + 玩家自制 291 条，198 个账号）"),
        ("原表爆款口径", "热度分序（点赞量/评论量/收藏量各自 min-max 归一化后求和）前 20% = 热度排名 1–78，78 条爆款"),
        ("平衡抽样规则", f"爆款 78 条全保留；非爆款 313 条中随机抽 78 条（random.Random({SEED_SAMPLE})），合计 156 条，爆款:非爆款 = 78:78 = 1:1"),
        ("抽样种子", f"{SEED_SAMPLE}（非爆款抽样） / {SEED_SPLIT}（分层切分）"),
        ("样本总量", "156 条（爆款 78 + 非爆款 78）"),
        ("切分规则", "按爆款标签分层随机：train 94（47 爆/47 非）｜validation 31（15 爆/16 非）｜test_locked 31（16 爆/15 非）；锁定测试集只评一次"),
        ("标签定义", "爆款标签 = 1 表示热度分序位列原 391 条前 20%（热度排名 ≤ 78）；= 0 表示非爆款"),
        ("综合得分 S", "沿用原表「热度分位」：S = (391 − 热度排名 + 1) / 391；爆款 ⇔ S ≥ 0.8031（等价 热度排名 ≤ 78）"),
        ("输入边界 X", "仅发布前可得的文本与元数据：标题、简介、发布日期、账号此前历史档；点赞/投币/收藏/评论/分享等发布后互动只用于打标签，不入 X"),
        ("数据用途", "分类器（爆款概率分类器.py）训练与评测；20 条盲测包从 test_locked 中按 1:1 抽取（10 爆/10 非）"),
        ("与参考表对照", "参照老师给的路线B 4 张表（第1轮盲测卷 / 第2轮重判卷 / 360条续填版 / 300条有效版）：补了 数据说明、标签与划分、采集统计、抽样记录 等 sheet 与 标签/切分/综合得分 等列；参考表的「人工复核/剔除原因/复核日期」等列我们没有对应工作（未做人工剔除），不伪造，见「参考表对照」页"),
        ("完整性校验", f"156 条稳定编号（按爆款在前、非爆款在后排序）SHA-256 = {sha}"),
        ("生成时间", "2026-12-31（脚本 build_balance156.py 一键复现）"),
    ]
    r0 = 5
    for i, (k, v) in enumerate(info):
        ws.cell(r0 + i, 2, k).font = Font(name="微软雅黑", bold=True, size=10, color="1F3864")
        ws.cell(r0 + i, 2).alignment = Alignment(vertical="top", wrap_text=True)
        c = ws.cell(r0 + i, 3, v)
        c.font = Font(name="微软雅黑", size=10)
        c.alignment = Alignment(vertical="top", wrap_text=True)
    ws.column_dimensions["A"].width = 2
    ws.column_dimensions["B"].width = 16
    ws.column_dimensions["C"].width = 110

    # ---- 正式样本 ----
    ws2 = wb.create_sheet("正式样本")
    for j, name in enumerate(COLS, 1):
        c = ws2.cell(1, j, name); c.fill = HFILL; c.font = HFONT
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True); c.border = BORDER
    for i, row in enumerate(out_rows, 2):
        for j, name in enumerate(COLS, 1):
            v = row[name]
            if name == "简介":
                v = (v or "").replace("\n", " ")[:200]
            c = ws2.cell(i, j, v); c.font = Font(name="微软雅黑", size=10); c.border = BORDER
            c.alignment = Alignment(vertical="center", wrap_text=(name in ("标题", "简介")),
                                    horizontal="center" if name in ("样本编号", "爆款标签(1爆/0非)", "抽样组", "切分", "热度排名", "发布日期") else "left")
    ws2.freeze_panes = "A2"
    ws2.auto_filter.ref = f"A1:{get_column_letter(len(COLS))}{len(out_rows)+1}"
    widths = {"样本编号": 9, "稳定编号": 10, "bvid": 14, "标题": 46, "简介": 40, "UP主代号": 12, "发布日期": 11,
              "播放量": 11, "点赞量": 10, "投币量": 9, "收藏量": 10, "评论数": 9, "分享数": 8,
              "热度分序": 9, "热度排名": 8, "热度分位": 9, "综合得分S": 9, "爆款标签(1爆/0非)": 10,
              "抽样组": 14, "切分": 11, "数据用途": 9, "原视频URL": 34, "采集时间": 18}
    for j, name in enumerate(COLS, 1):
        ws2.column_dimensions[get_column_letter(j)].width = widths.get(name, 12)

    # ---- 未入样记录（235 条非爆款，类比参考表的排除记录） ----
    ws3 = wb.create_sheet("未入样记录")
    h3 = ["稳定编号", "bvid", "标题", "热度排名", "热处理", "未入样原因"]
    for j, name in enumerate(h3, 1):
        c = ws3.cell(1, j, name); c.fill = HFILL; c.font = HFONT; c.border = BORDER
        c.alignment = Alignment(horizontal="center", vertical="center")
    rest = sorted([r for r in cold if r["稳定编号"] not in picked_ids], key=lambda r: int(r["热度排名"]))
    for i, r in enumerate(rest, 2):
        for j, v in enumerate([r["稳定编号"], r["bvid"], r["标题"], int(r["热度排名"]), "非爆款（热度排名>78）",
                               "非爆款随机未抽中（78/313 入样概率；非爆款一侧只抽 78 条以与 78 条爆款配平 1:1）"], 1):
            c = ws3.cell(i, j, v); c.font = Font(name="微软雅黑", size=10); c.border = BORDER
    for col, w in zip("ABCDEF", [10, 14, 52, 8, 14, 52]):
        ws3.column_dimensions[col].width = w
    ws3.freeze_panes = "A2"; ws3.auto_filter.ref = f"A1:F{len(rest)+1}"

    # ---- 标签与划分 ----
    ws4 = wb.create_sheet("标签与划分")
    h4 = ["事项", "规则", "边界"]
    rows4 = [
        h4,
        ["输入X", "标题、简介（n-gram 2~3 字词条）、发布日期（季度/时段）、账号此前历史档", "点赞/评论/收藏/投币/播放/分享、UP主代号不作为输入（UP主代号仅用于分组审计与切分）"],
        ["目标Y", "爆款 = 热度分序位列原 391 条前 20%（热度排名 ≤ 78）", "爆款 = 高传播，不等于优质内容；本数据集为 1:1 平衡抽样后的建模样本，不代表全量真实爆款率（原 391 条爆款率为 20%）"],
        ["综合得分 S", "S = 热度分位 = (391−排名+1)/391，范围 0–1", "S ≥ 0.8031 ⇔ 热度排名 ≤ 78 ⇔ 爆款"],
        ["平衡抽样", "爆款 78 条全保留 + 非爆款 313 条随机抽 78（种子 20261231）", "仅非爆款被下采样；平衡后基率=50%，因此分类器输出的概率是「在当前 1:1 样本口径下」的概率，不等于全量 20% 基率下的概率"],
        ["训练集 train", "94 条（47 爆 / 47 非），分层随机种子 20261231", "用于拟合词表与词条似然比"],
        ["验证集 validation", "31 条（15 爆 / 16 非）", "可用于阈值选择"],
        ["测试集 test_locked", "31 条（16 爆 / 15 非）；20 条盲测包从该集合按 1:1 抽（10 爆/10 非）", "最终只评估一次；盲测未结束前不看具体标签"],
    ]
    for i, row in enumerate(rows4, 1):
        for j, v in enumerate(row, 1):
            c = ws4.cell(i, j, v)
            if i == 1:
                c.fill = HFILL; c.font = HFONT
            else:
                c.font = Font(name="微软雅黑", size=10)
            c.alignment = Alignment(vertical="top", wrap_text=True); c.border = BORDER
    for col, w in zip("ABC", [16, 56, 60]):
        ws4.column_dimensions[col].width = w

    # ---- 采集统计 ----
    ws5 = wb.create_sheet("采集统计")
    h5 = ["统计项", "值"]
    of = [r for r in rows if r["UP主代号"] == "UP_c1f978"]
    vals5 = [
        h5,
        ["原始主表条数", 391],
        ["其中官方号（UP_c1f978）条数", len(of)],
        ["其中玩家自制/其他账号条数", 391 - len(of)],
        ["账号数（按 UP主代号 去重）", len({r["UP主代号"] for r in rows})],
        ["原表爆款口径", "热度分序前 20% → 78 条"],
        ["原表爆款条数", 78],
        ["原表非爆款条数", 313],
        ["平衡后样本条数", 156],
        ["平衡后爆款条数", 78],
        ["平衡后非爆款条数", 78],
        ["非爆款抽中概率", "78 / 313 = 24.9%"],
        ["单条视频互动字段", "点赞量、投币量、收藏量、评论数、分享数、播放量（均为采集时点公开值）"],
        ["采集脚本", "fetch_balanced.py / fetch_bilibili.py（见仓库）"],
        ["采集时间范围", "2026-12-25 至 2026-12-30（原 391 条主表采集时间）"],
        ["发布日期范围", "2016-09-07 至 2026-12-23"],
        ["原始底表", "data/bilibili_videos.csv（未改动，391 条）"],
        ["平衡后数据文件", "data/bilibili_videos_balance156.csv（156 条）与 本工作簿「正式样本」页"],
        ["抽样种子", f"{SEED_SAMPLE} + {SEED_SPLIT}"],
        ["稳定编号 SHA-256", sha],
    ]
    for i, row in enumerate(vals5, 1):
        for j, v in enumerate(row, 1):
            c = ws5.cell(i, j, v); c.border = BORDER
            if i == 1:
                c.fill = HFILL; c.font = HFONT
            else:
                c.font = Font(name="微软雅黑", size=10)
    ws5.column_dimensions["A"].width = 26; ws5.column_dimensions["B"].width = 64

    # ---- 参考表对照（与学生参考的路线B 4 张表对齐说明） ----
    ws6 = wb.create_sheet("参考表对照")
    h6 = ["参考表（路线B）", "参考表里的做法", "本表对应做法 / 差异"]
    rows6 = [
        h6,
        ["#路线B_补样后300条有效版_含高潜力标签", "412 行（保留 300/剔除 111/待复核 1），列含 人工复核结果/人工剔除原因/人工题材子类/来源复核状态/复核备注/复核日期/切分/综合得分S；高潜力 116:184（38.7%）",
         "本表 156 行全部为正式样本（爆款 78:非 78 = 1:1，按用户 12-31 要求）；补了 综合得分S、爆款标签、抽样组、切分、数据用途；没有「人工复核结果/剔除原因」——我们没有做人工剔除这一步，不编造；题材子类也暂未人工标注"],
        ["路线B｜360条复核续填版", "360 行，含 高潜力标签(后续生成) 占位列、复核备注/复核日期 等；另有 排除记录（85）/数据说明/标签与划分/采集统计/复核参考来源 等 sheet",
         "本表同样有 数据说明 / 标签与划分 / 采集统计 / 未入样记录（235 条非爆款未抽中）/ 本页；差异：无人工复核列"],
        ["01_第1轮_纯人工_盲测卷", "单 sheet 20 题：匿名编号/内容/题材/时长/发布小时/你判断/置信度(1-5)/一句话理由 + 开始/结束时间",
         "另行生成 数据表/盲测卷_20条_1比1_两轮.xlsx：保留 匿名编号/标题/简介前80字/账号此前历史档/发布季度，新增 置信度(1-5)/一句话理由/开始结束时间（无时长字段，B站列表接口未采）；20 条按 1:1 抽取（10 爆/10 非，种子固定）"],
        ["02_第2轮_模型辅助_重判卷", "同 20 题，加 模型分数/模型建议(≥0.65=1)/你判断(重判)/是否改判(是/否)/改判理由",
         "同工作簿第 2 张 sheet「第2轮 模型辅助」（先隐藏，第1轮填完截图后再取消隐藏），阈值改按重训后分类器的 0.50"],
    ]
    for i, row in enumerate(rows6, 1):
        for j, v in enumerate(row, 1):
            c = ws6.cell(i, j, v); c.border = BORDER; c.alignment = Alignment(vertical="top", wrap_text=True)
            c.font = HFONT if i == 1 else Font(name="微软雅黑", size=10)
            if i == 1:
                c.fill = HFILL
    for col, w in zip("ABC", [30, 46, 60]):
        ws6.column_dimensions[col].width = w

    wb.save(OUT_XLSX)
    print("写出", OUT_CSV.name, len(out_rows), "行")
    print("写出", OUT_XLSX, OUT_XLSX.stat().st_size, "字节")
    print("切分分布:", Counter(r["切分"] for r in out_rows), "| 爆款标签:", Counter(r["爆款标签(1爆/0非)"] for r in out_rows))
    print("SHA-256:", sha)


if __name__ == "__main__":
    main()

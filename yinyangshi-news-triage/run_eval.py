# -*- coding: utf-8 -*-
"""
一键复现评测脚本（课程 REFORMS 规范对齐版，2026-12-27）

运行：python run_eval.py
零第三方依赖（纯标准库），固定切分规则与参数，锁死测试集只评一次。

分析单元 = 1 条 B 站《阴阳师》视频（选题潜力初筛类，一行对应 1 篇历史作品）。

防目标泄漏（硬边界）：
  X（预测时刻已拿得到的信息）= 标题/简介文本 n-gram + 发布前上下文
    （发布时段、内容形式、该账号在此条之前的历史互动中位数）
  y（发布后结果，严禁入 X）= 点赞 / 评论 / 收藏（仅用于打标与核验）

两套标签口径并列报告：
  A. 绝对口径（391 条均衡主表）：热度分序（三项归一化求和）前 20% = 78 条（阈值 0.2359）
  B. 相对口径（新增，回应「相对同账号此前历史中位数倍率」）：
     同账号此前历史中位数倍率 >= 2.0，仅对有同账号更早历史的子集打标

切分防泄漏：
  主：按发布日期时间切分（早先 70% 开发/训练，近期 30% 锁死测试）
  辅：5 折 GroupKFold（按账号分组，同一账号不跨折），报均值 ± 标准差

三档阶梯对照（同一锁死测试集）：
  档1 最笨基线：多数类（全预测 0）
  档2 仅上下文：发布时段 + 内容形式 + 账号此前历史热度
  档3 上下文 + 文本：档2 + 标题/简介 n-gram 对数似然比

输出（均在 data/ 下）：
  评测结果_三档对照.csv
  评测结果_混淆矩阵与指标.txt
  评测结果_分组审计.csv
  评测结果_20条错因归类.csv
  盲测包_20条匿名样本.csv  （供纯人工独立判断，不含标签与模型概率）
"""
import csv
import datetime
import math
import random
import statistics
from collections import Counter, defaultdict
from pathlib import Path

DATA = Path(__file__).parent / "data" / "bilibili_videos.csv"
OUT = Path(__file__).parent / "data"

HOT_RATIO = 0.20          # 绝对口径：热度分序前 20%
REL_RATIO_THR = 2.0       # 相对口径：同账号此前历史中位数倍率 >= 2.0
OBSERVE_DAYS = 7          # 稳定观察窗：剔除发布不满 7 天的新内容
MIN_DF = 3                # 文本词条最小文档频次
MAX_DF_RATIO = 0.6
POWER = 2.0               # 文本似然比强度
DAMP = 3.0                # 命中词数衰减
TEST_RATIO = 0.30         # 时间切分：最近 30% 为锁死测试集
THRESHOLD = 0.30          # 判定阈值（见报告阈值取舍说明，锁定不改）
SEED = 20261227           # 盲测抽样固定种子
METRICS = ["点赞量", "收藏量", "评论数"]


# ----------------------------------------------------------------------------
# 1. 读数据 + 观察窗 + 打标（两套口径）
# ----------------------------------------------------------------------------
def load_rows():
    with DATA.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    # 采集截止日取表内最大采集时间，换数据后无需手改
    global CAPTURE_DATE
    CAPTURE_DATE = max(datetime.date.fromisoformat(r["采集时间"][:10]) for r in rows)
    for r in rows:
        r["_date"] = datetime.date.fromisoformat(r["发布日期"][:10])
        for m in METRICS + ["播放量", "投币量", "分享数"]:
            r["_" + m] = float(r[m])
        # 热度分序 = 三项各自 min-max 归一化求和（沿用真源口径）
    bounds = {m: (min(r["_" + m] for r in rows), max(r["_" + m] for r in rows)) for m in METRICS}
    for r in rows:
        r["_heat"] = sum((r["_" + m] - bounds[m][0]) / (bounds[m][1] - bounds[m][0] or 1)
                         for m in METRICS)
        r["_eng"] = r["_点赞量"] + r["_收藏量"] + r["_评论数"]
    kept = sorted([r for r in rows if (CAPTURE_DATE - r["_date"]).days >= OBSERVE_DAYS],
                  key=lambda r: (r["_date"], r["稳定编号"]))
    removed = len(rows) - len(kept)

    # 绝对标签：全部 kept 按热度分序前 20%
    cut = sorted([r["_heat"] for r in kept], reverse=True)[round(len(kept) * HOT_RATIO) - 1]
    for r in kept:
        r["y_abs"] = 1 if r["_heat"] >= cut else 0

    # 相对标签：同账号严格更早历史互动中位数倍率（仅对有更早历史的打标）
    by_up = defaultdict(list)
    for r in kept:
        by_up[r["UP主代号"]].append(r)
    for r in kept:
        hist = [x["_eng"] for x in by_up[r["UP主代号"]] if x["_date"] < r["_date"]]
        if hist:
            med = statistics.median(hist)
            r["_rel_ratio"] = r["_eng"] / (med if med > 0 else 1)
            r["_hist_med"] = med
            r["y_rel"] = 1 if r["_rel_ratio"] >= REL_RATIO_THR else 0
        else:
            r["_rel_ratio"] = None
            r["_hist_med"] = None
            r["y_rel"] = None
    return rows, kept, removed, cut


# ----------------------------------------------------------------------------
# 2. 特征（全部发布前可得，零目标泄漏）
# ----------------------------------------------------------------------------
def norm(s):
    import re
    return re.sub(r"[^\w\u4e00-\u9fff]+", "", (s or "").lower())


def grams(s, ns=(2, 3)):
    s = norm(s)
    out = set()
    for n in ns:
        for i in range(len(s) - n + 1):
            out.add(s[i:i + n])
    return out


def context_feats(r, glob_hist_med):
    """发布前上下文特征：时段、内容形式、账号此前历史热度。不含标题文本。"""
    d = r["_date"]
    t = norm(r["标题"])
    hist = r["_hist_med"]
    ratio = math.log((hist / glob_hist_med) if (hist and glob_hist_med) else 1.0)
    return {
        "ctx_hist": 1 if ratio > 0.3 else (-1 if ratio < -0.3 else 0),  # 账号历史热度档
        "ctx_no_hist": 1 if hist is None else 0,                        # 是否新账号
        "ctx_month": (d.month - 1) // 3,                                # 季度（发布时段）
        "ctx_len": 0 if len(t) < 20 else (1 if len(t) < 35 else 2),    # 标题长度档（内容形式）
        "ctx_has_num": 1 if any(ch.isdigit() for ch in t) else 0,      # 含数字（盘点/排行等形式）
        "ctx_has_ask": 1 if ("？" in r["标题"] or "?" in r["标题"]) else 0,
    }


class LadderModel:
    """三档共用骨架：先验 log-odds + 上下文似然比 + 文本 n-gram 似然比。"""

    def __init__(self, level, glob_hist_med):
        self.level = level  # 1=多数类, 2=仅上下文, 3=上下文+文本
        self.glob_hist_med = glob_hist_med
        self.base = 0.2
        self.ctx_llr = {}
        self.vocab = set()
        self.llr = {}

    def fit(self, train):
        pos = [r for r in train if r["y"] == 1]
        self.base = len(pos) / len(train)
        if self.level >= 2:
            cp, cn = Counter(), Counter()
            for r in train:
                f = context_feats(r, self.glob_hist_med)
                (cp if r["y"] == 1 else cn).update(f.keys())
            # 上下文每个二值特征按出现率算平滑对数似然比
            allk = set(cp) | set(cn)
            for k in allk:
                p1 = (cp[k] + 1) / (len(pos) + 2)
                p0 = (cn[k] + 1) / (len(train) - len(pos) + 2)
                self.ctx_llr[k] = math.log(p1 / p0)
        if self.level >= 3:
            df_h, df_c = Counter(), Counter()
            docs = []
            for r in train:
                g = grams(r["标题"] + " " + r.get("简介", ""))
                docs.append(g)
                (df_h if r["y"] == 1 else df_c).update(g)
            df_all = df_h + df_c
            self.vocab = {t for t, d in df_all.items()
                          if MIN_DF <= d <= MAX_DF_RATIO * len(train)}
            nh, nc = len(pos), len(train) - len(pos)
            self.llr = {t: math.log(((df_h[t] + 1) / (nh + 2)) / ((df_c[t] + 1) / (nc + 2)))
                        for t in self.vocab}

    def score(self, r):
        if self.level == 1:
            return self.base  # 常数分，等价于多数类
        lo = math.log(self.base / (1 - self.base))
        f = context_feats(r, self.glob_hist_med)
        for k, v in f.items():
            if v:
                lo += self.ctx_llr.get(k, 0.0)
        if self.level >= 3:
            g = grams(r["标题"] + " " + r.get("简介", "")) & self.vocab
            if g:
                avg = sum(self.llr[t] for t in g) / len(g)
                lo += POWER * avg * (len(g) / (len(g) + DAMP))
        return 1 / (1 + math.exp(-lo))


# ----------------------------------------------------------------------------
# 3. 指标
# ----------------------------------------------------------------------------
def auc(scores, labels):
    pos = [s for s, y in zip(scores, labels) if y == 1]
    neg = [s for s, y in zip(scores, labels) if y == 0]
    if not pos or not neg:
        return float("nan")
    wins = sum(1.0 if p > q else (0.5 if p == q else 0.0) for p in pos for q in neg)
    return wins / (len(pos) * len(neg))


def confusion(scores, labels, thr=THRESHOLD):
    tp = sum(1 for s, y in zip(scores, labels) if s >= thr and y == 1)
    fp = sum(1 for s, y in zip(scores, labels) if s >= thr and y == 0)
    fn = sum(1 for s, y in zip(scores, labels) if s < thr and y == 1)
    tn = sum(1 for s, y in zip(scores, labels) if s < thr and y == 0)
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1p = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    spec = tn / (tn + fp) if tn + fp else 0.0
    neg_rec = tn / (tn + fn) if tn + fn else 0.0
    f1n = 2 * spec * neg_rec / (spec + neg_rec) if (spec + neg_rec) else 0.0
    macro = (f1p + f1n) / 2
    acc = (tp + tn) / len(labels)
    return dict(tp=tp, fp=fp, fn=fn, tn=tn, prec=prec, rec=rec, spec=spec,
                f1p=f1p, f1n=f1n, macro=macro, acc=acc, auc=auc(scores, labels), thr=thr)


def fmt_cm(c):
    return (f"TP={c['tp']} FP={c['fp']} FN={c['fn']} TN={c['tn']} | "
            f"Precision={c['prec']:.1%}({c['tp']}/{c['tp']+c['fp']}) "
            f"Recall={c['rec']:.1%}({c['tp']}/{c['tp']+c['fn']}) "
            f"Macro-F1={c['macro']:.3f} Acc={c['acc']:.1%} AUC={c['auc']:.3f}")


# ----------------------------------------------------------------------------
# 4. 时间切分 + 5 折 GroupKFold
# ----------------------------------------------------------------------------
def time_split(rows):
    n = len(rows)
    k = round(n * (1 - TEST_RATIO))
    return rows[:k], rows[k:]


def group_kfold(rows, k=5):
    groups = sorted(set(r["UP主代号"] for r in rows))
    rnd = random.Random(SEED)
    rnd.shuffle(groups)
    folds = [[] for _ in range(k)]
    for i, g in enumerate(groups):
        folds[i % k].append(g)
    gmap = {g: i % k for i, g in enumerate(groups)}
    # 官方号（100 条）单独均衡：按账号分折即可，官方号落单折
    for fi in range(k):
        gset = set(folds[fi])
        te = [r for r in rows if r["UP主代号"] in gset]
        tr = [r for r in rows if r["UP主代号"] not in gset]
        if tr and te:
            yield tr, te


def run_one_cohort(subset, label_key, cohort_name, lines):
    """在一个口径子集上做时间切分三档对照 + GroupKFold 稳定性 + 审计 + 错因。"""
    for r in subset:
        r["y"] = r[label_key]
    glob_hist_med = statistics.median([r["_hist_med"] for r in subset if r["_hist_med"]]) \
        if any(r["_hist_med"] for r in subset) else 1.0
    tr, te = time_split(subset)
    lines.append(f"\n### {cohort_name}｜时间切分（开发/训练 {len(tr)} 条，锁死测试 {len(te)} 条，"
                 f"测试集正例 {sum(r['y'] for r in te)} 条）")
    lines.append(f"打标口径：{'热度分序前 20%（绝对）' if label_key == 'y_abs' else f'同账号此前历史中位数倍率 >= {REL_RATIO_THR}（相对）'}")

    ladder_rows = []
    test_scores = {}
    for level, name in [(1, "档1 最笨基线（多数类）"), (2, "档2 仅上下文"), (3, "档3 上下文+文本")]:
        m = LadderModel(level, glob_hist_med)
        m.fit(tr)
        scores = [m.score(r) for r in te]
        labels = [r["y"] for r in te]
        c = confusion(scores, labels)
        test_scores[level] = (scores, c)
        lines.append(f"  {name}: {fmt_cm(c)}")
        ladder_rows.append([cohort_name, name, THRESHOLD, round(c["prec"], 4),
                            round(c["rec"], 4), round(c["macro"], 4), round(c["acc"], 4),
                            round(c["auc"], 4), c["tp"], c["fp"], c["fn"], c["tn"],
                            f"{c['tp']}/{c['tp']+c['fp']}", f"{c['tp']}/{c['tp']+c['fn']}"])

    # GroupKFold 5 折：档3 Macro-F1 均值 ± 标准差
    fold_macros = []
    for tr, te2 in group_kfold(subset):
        if not any(r["y"] == 1 for r in te2) or not any(r["y"] == 1 for r in tr):
            continue
        m = LadderModel(3, glob_hist_med)
        m.fit(tr)
        c = confusion([m.score(r) for r in te2], [r["y"] for r in te2])
        fold_macros.append(c["macro"])
    if fold_macros:
        lines.append(f"  5 折 GroupKFold（按账号分组）档3 Macro-F1：{statistics.mean(fold_macros):.3f} ± "
                     f"{statistics.pstdev(fold_macros):.3f}（{len(fold_macros)} 折）")

    # 分组算法审计：账号体量（官方号 vs 其他）
    scores3, _ = test_scores[3]
    audit_rows = []
    for gname, pred in [("官方号（UP_c1f978）", lambda r: r["UP主代号"] == "UP_c1f978"),
                        ("其他账号", lambda r: r["UP主代号"] != "UP_c1f978")]:
        idx = [i for i, r in enumerate(te) if pred(r)]
        if not idx:
            continue
        sub_s = [scores3[i] for i in idx]
        sub_y = [te[i]["y"] for i in idx]
        c = confusion(sub_s, sub_y)
        fpr = c["fp"] / (c["fp"] + c["tn"]) if c["fp"] + c["tn"] else 0.0
        fnr = c["fn"] / (c["fn"] + c["tp"]) if c["fn"] + c["tp"] else 0.0
        lines.append(f"  审计[{gname}] n={len(idx)} 误报率FP={fpr:.1%}({c['fp']}/{c['fp']+c['tn']}) "
                     f"漏报率FN={fnr:.1%}({c['fn']}/{c['fn']+c['tp']}) Macro-F1={c['macro']:.3f}")
        audit_rows.append([cohort_name, "账号体量", gname, len(idx),
                           round(fpr, 4), round(fnr, 4), round(c["macro"], 4)])

    # 错因归类（FP + FN）
    errs = []
    for i, r in enumerate(te):
        p = scores3[i]
        pred = 1 if p >= THRESHOLD else 0
        if pred == r["y"]:
            continue
        kind = "误报FP" if pred == 1 else "漏报FN"
        t = norm(r["标题"])
        if r["UP主代号"] == "UP_c1f978":
            reason = "官方号常规更新，标题含高频通用词，历史互动基线高但本次未超阈值" if kind == "误报FP" else "官方号冷门题材，文本信号弱但相对账号自身仍属高位"
        elif r["_hist_med"] is None:
            reason = "新账号无历史可比，上下文特征缺失，文本命中不足" if kind == "漏报FN" else "新账号泛化词误触发"
        elif any(k in t for k in ["攻略", "兑换", "勾玉", "阵容"]):
            reason = "攻略/数值类标题在样本中爆款率低，被模型系统性压低" if kind == "漏报FN" else "攻略类标题误命中少数高权重词"
        else:
            reason = "标题表达风格/题材在训练集中样本稀少，未学到稳定词条" if kind == "漏报FN" else "标题含个别高似然比词但整体传播未达爆款"
        errs.append([cohort_name, r["稳定编号"], kind, round(p, 4), r["y"],
                     r["标题"][:60], reason])
    return ladder_rows, audit_rows, errs, test_scores


def main():
    raw, kept, removed, cut = load_rows()
    lines = []
    lines.append("=" * 90)
    lines.append("《阴阳师》选题潜力初筛分类器 · 合规评测结果（run_eval.py 一键复现）")
    lines.append("=" * 90)
    lines.append(f"原始采集 {len(raw)} 条 → 观察窗({OBSERVE_DAYS}天)剔除 {removed} 条 → 有效 {len(kept)} 条")
    lines.append(f"采集截止 {CAPTURE_DATE} | 切分：时间(前 {1-TEST_RATIO:.0%} 训练 / 后 {TEST_RATIO:.0%} 锁死测试) + 5折GroupKFold(按账号)")
    lines.append(f"阈值 {THRESHOLD:.2f}（锁定） | 随机种子 {SEED} | 零第三方依赖 | X 仅发布前信息，y 仅发布后互动")
    lines.append(f"绝对口径爆款阈值：热度分序 >= {cut:.4f}，正例 {sum(r['y_abs'] for r in kept)}/{len(kept)}")
    rel = [r for r in kept if r["y_rel"] is not None]
    lines.append(f"相对口径可打标子集：{len(rel)} 条（有同账号更早历史），正例 {sum(r['y_rel'] for r in rel)} 条")

    all_ladder, all_audit, all_errs = [], [], []
    # 口径 A：绝对（全 kept 条）
    l1, a1, e1, sc_abs = run_one_cohort(kept, "y_abs", f"绝对口径({len(kept)}条)", lines)
    all_ladder += l1; all_audit += a1; all_errs += e1
    # 口径 B：相对（有同账号更早历史的子集）
    l2, a2, e2, sc_rel = run_one_cohort(rel, "y_rel", f"相对口径({len(rel)}条)", lines)
    all_ladder += l2; all_audit += a2; all_errs += e2

    # 写三档对照
    with (OUT / "评测结果_三档对照.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["口径", "档位", "阈值", "Precision", "Recall", "Macro-F1", "Accuracy",
                    "AUC", "TP", "FP", "FN", "TN", "Precision分子/分母", "Recall分子/分母"])
        w.writerows(all_ladder)
    # 写分组审计
    with (OUT / "评测结果_分组审计.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["口径", "审计维度", "子群体", "样本数", "误报率FP", "漏报率FN", "Macro-F1"])
        w.writerows(all_audit)
    # 写错因（优先从绝对口径，不足 20 条则用相对口径补足）
    err20 = [e for e in all_errs if e[0].startswith("绝对")][:20]
    if len(err20) < 20:
        err20 += [e for e in all_errs if e[0].startswith("相对")][:20 - len(err20)]
    with (OUT / "评测结果_20条错因归类.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["口径", "稳定编号", "错型", "模型概率", "真实标签", "标题", "错因归类"])
        w.writerows(err20[:20])
    lines.append(f"\n  错因归类已导出 20 条 → data/评测结果_20条错因归类.csv")

    # 盲测包：从绝对口径锁死测试集抽 20 条匿名样本（不含标签与模型概率）
    # 保护：若该文件已含本人填写的答案（「人工独立判断」非空），跳过覆盖，防止一键复现冲掉盲测原始记录
    _, te_abs = time_split(kept)
    rnd = random.Random(SEED)
    pick = rnd.sample(te_abs, min(20, len(te_abs)))
    blind_path = OUT / "盲测包_20条匿名样本.csv"
    already_filled = False
    if blind_path.exists():
        try:
            with blind_path.open(encoding="utf-8-sig", newline="") as f:
                for row in csv.DictReader(f):
                    if (row.get("人工独立判断(1爆/0非)") or "").strip():
                        already_filled = True
                        break
        except Exception:
            already_filled = False
    if already_filled:
        lines.append("  盲测包_20条匿名样本.csv 已含本人填写答案 → 跳过覆盖（保护盲测原始记录）")
    else:
        with blind_path.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["匿名编号", "标题", "简介(前80字)", "账号此前历史档", "发布季度",
                        "人工独立判断(1爆/0非)", "耗时(秒)", "看模型建议后重判(1/0)", "盲信偏差或纠偏说明"])
            for i, r in enumerate(pick, 1):
                w.writerow([f"M{i:02d}", r["标题"], r.get("简介", "")[:80],
                            "有历史" if r["_hist_med"] else "无历史", f"Q{(r['_date'].month-1)//3+1}",
                            "", "", "", ""])
        lines.append(f"  盲测包已导出 {len(pick)} 条匿名样本 → data/盲测包_20条匿名样本.csv（不含标签与概率，供纯人工独立判断）")

    # 阈值代价表（绝对口径档3）
    scores3, _ = sc_abs[3]
    labels3 = [r["y_abs"] for r in time_split(kept)[1]]
    lines.append("\n  阈值取舍与岗位代价（绝对口径档3，锁死测试集）：")
    for thr in [0.20, 0.30, 0.40, 0.50]:
        c = confusion(scores3, labels3, thr)
        lines.append(f"    t={thr:.2f}: Precision={c['prec']:.1%} Recall={c['rec']:.1%} "
                     f"FP={c['fp']}(白做脚本) FN={c['fn']}(漏掉真爆款) Macro-F1={c['macro']:.3f}")
    thr_stats = {thr: confusion(scores3, labels3, thr) for thr in [0.20, 0.30, 0.40, 0.50]}
    c30 = thr_stats[0.30]
    c20, c40 = thr_stats[0.20], thr_stats[0.40]
    lines.append("  岗位取舍：剪辑实习生人力有限，多报=白做一条脚本（FP）、漏报=错失高传播选题（FN）。"
                 f"t={THRESHOLD:.2f} 为锁定阈值（本数据集 Precision={c30['prec']:.1%}、Recall={c30['rec']:.1%}、"
                 f"Macro-F1={c30['macro']:.3f}）；若岗位更怕漏报可下调至 t=0.20（Recall={c20['rec']:.1%}、"
                 f"FN={c20['fn']}，但白做脚本增至 {c20['fp']} 条），若核实人力紧张则上调至 t=0.40"
                 f"（FP 降至 {c40['fp']}、Precision={c40['prec']:.1%}）；最终立项须编辑人工拍板。")

    txt = "\n".join(lines) + "\n"
    (OUT / "评测结果_混淆矩阵与指标.txt").write_text(txt, encoding="utf-8")
    print(txt)
    print("已输出 5 个结果文件到 data/。")


if __name__ == "__main__":
    main()

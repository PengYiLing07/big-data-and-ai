# -*- coding: utf-8 -*-
"""
《阴阳师》玩家评论 · 新闻跟进价值分类器（基于 348 条真实标注数据训练，非大模型生成）

老师要求：「用机器做一个分类器，最终结果是新闻有跟进的价值，对我提供的材料进行分类」。
本脚本是 A 线的「机器学习分类方案」——用已标注的 348 条真实评论训练一个可复现、
可解释、可追溯的分类器，输入一条评论，输出「有无新闻跟进价值（有 / 无）」+ 概率 +
命中证据词 + 最相似的真实训练样本（带编号与原文定位）。与大模型分诊形成对照。

原理（纯标准库，零第三方依赖）：
  1. 读 data/标注结果_多平台350条.csv（348 条四平台正文去重真实评论，有 53 / 无 295）。
  2. 中文文本不做第三方分词，用「字符 1-gram + 2-gram」词袋 + 五条标准信号词加权，
     训练多项式朴素贝叶斯（拉普拉斯平滑，类别先验取真实 53/348 ≈ 15.2%）。
  3. 输入新评论 → 算 P(有|文本) 与 P(无|文本) → 阈值 0.5 判「有 / 无」，
     同时输出对判定贡献最大的证据词、以及余弦相似度最高的真实训练样本供人工核对。
  4. 分层 5 折交叉验证给出准确率 / 精确率 / 召回率 / F1 / AUC / 混淆矩阵，如实报告。
     正类仅 53 条（15.2%），类别不均衡，精确率与召回率存在权衡，不夸大表现。

用法：
  python 新闻价值分类器.py "随意封号，去申诉一直都是模板拒"   # 单条分类
  python 新闻价值分类器.py --demo                          # 跑若干真实样本与示例
  python 新闻价值分类器.py --eval                          # 分层 5 折交叉验证
  python 新闻价值分类器.py --batch data/对照核验_模板.csv     # 批量分类并与底稿/大模型对照
  python 新闻价值分类器.py --cases                          # 导出误选/漏选候选与代价分析
  python 新闻价值分类器.py -i                              # 交互输入
  python 新闻价值分类器.py --threshold 0.35 "评论文本"        # 调阈值（偏向多抓线索）
"""
import csv
import math
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

DATA = Path(__file__).parent / "data" / "标注结果_多平台350条.csv"
LABEL = "有无新闻跟进价值"
DEFAULT_THRESHOLD = 0.50
SEED = 20261224

# 五条判断标准的信号词（来自 标注规范.md）：命中这些词的特征在词袋里加权计入
SIGNALS = {
    "封号/申诉": ["封号", "禁言", "申诉", "误封", "冻结", "解封", "人工", "模板拒", "客服", "AI"],
    "概率/公示": ["概率", "暗改", "暗箱", "杀熟", "出货率", "保底", "公示", "UP", "up", "反压", "胜率"],
    "充值/权益": ["充值", "不到账", "吞", "退款", "扣", "消费", "条款", "销号", "回收", "互通", "手机号", "隐私"],
    "故障/适配": ["进不去", "闪退", "更新完", "修复", "适配", "打不开", "发烫", "切换不了", "不能用"],
    "活动/规则": ["十周年", "周年庆", "联动", "福利", "回归", "活动", "优化诉求", "区别对待", "恶心老玩家"],
}
SIGNAL_WORDS = {w for ws in SIGNALS.values() for w in ws}
SIGNAL_WEIGHT = 3  # 信号词在词袋中重复计入的次数


def norm_text(s):
    """只保留中文与英文字母数字下划线，去标点空白，供 n-gram 切分。
    字符集显式限定，保证与前端 JS 版本逐位一致。"""
    return re.sub(r"[^A-Za-z0-9_\u4e00-\u9fff]+", "", s or "").lower()


def tokenize(text):
    """字符 1-gram + 2-gram；命中五条标准信号词的词按其类别加权。"""
    s = norm_text(text)
    toks = []
    for i, ch in enumerate(s):
        toks.append(ch)
        if i + 1 < len(s):
            toks.append(s[i:i + 2])
    # 信号词按原文命中加权（一个信号词只加权一次，避免长词重复放大）
    for w in SIGNAL_WORDS:
        if w.lower() in (text or "").lower():
            toks.extend([w.lower()] * SIGNAL_WEIGHT)
    return toks


def load_rows():
    with DATA.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    return [r for r in rows if r[LABEL] in ("有", "无")]


class NBClassifier:
    """多项式朴素贝叶斯（字符 n-gram + 信号词加权）。"""

    def __init__(self, rows):
        self.rows = rows
        self.base = sum(1 for r in rows if r[LABEL] == "有") / len(rows)
        self.vocab = set()
        self.count = {"有": Counter(), "无": Counter()}
        self.total = {"有": 0, "无": 0}
        for r in rows:
            lab = r[LABEL]
            toks = tokenize(r["脱敏正文"])
            self.count[lab].update(toks)
            self.total[lab] += len(toks)
            self.vocab.update(toks)
        self.V = len(self.vocab) or 1

    def log_prob(self, text):
        """返回 (P(有|文本), 证据词列表[(词, 对数贡献)])。"""
        toks = tokenize(text)
        log_yes = math.log(self.base)
        log_no = math.log(1 - self.base)
        contrib = defaultdict(float)
        for t in toks:
            p1 = (self.count["有"][t] + 1) / (self.total["有"] + self.V)
            p0 = (self.count["无"][t] + 1) / (self.total["无"] + self.V)
            d = math.log(p1 / p0)
            log_yes += math.log(p1)
            log_no += math.log(p0)
            contrib[t] += d
        # 数值稳定
        m = max(log_yes, log_no)
        e1, e0 = math.exp(log_yes - m), math.exp(log_no - m)
        p_yes = e1 / (e1 + e0)
        ev = sorted(((t, d) for t, d in contrib.items() if d > 0),
                    key=lambda x: -x[1])
        return p_yes, ev

    def predict(self, text, threshold=DEFAULT_THRESHOLD):
        p, ev = self.log_prob(text)
        return ("有" if p >= threshold else "无"), p, ev

    def similar(self, text, k=3):
        """按 token 余弦相似度回溯最相似的真实训练样本。"""
        q = Counter(tokenize(text))
        qn = math.sqrt(sum(v * v for v in q.values())) or 1.0
        scored = []
        for r in self.rows:
            c = Counter(tokenize(r["脱敏正文"]))
            inter = sum(q[t] * c[t] for t in q)
            cn = math.sqrt(sum(v * v for v in c.values())) or 1.0
            scored.append((inter / (qn * cn), r))
        scored.sort(key=lambda x: -x[0])
        return scored[:k]


def stratified_folds(rows, k=5, seed=SEED):
    rng = random.Random(seed)
    yes = [r for r in rows if r[LABEL] == "有"]
    no = [r for r in rows if r[LABEL] == "无"]
    rng.shuffle(yes)
    rng.shuffle(no)
    folds = [[] for _ in range(k)]
    for i, r in enumerate(yes):
        folds[i % k].append(r)
    for i, r in enumerate(no):
        folds[i % k].append(r)
    return folds


def roc_auc(scores):
    """Mann-Whitney U 口径：scores=[(p_yes, 1如果真实为有 else 0)]。"""
    pos = [p for p, y in scores if y == 1]
    neg = [p for p, y in scores if y == 0]
    if not pos or not neg:
        return float("nan")
    order = sorted(scores, key=lambda x: x[0])
    ranks = {}
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and order[j + 1][0] == order[i][0]:
            j += 1
        avg = (i + j) / 2 + 1
        for t in range(i, j + 1):
            ranks[id(order[t])] = avg
        i = j + 1
    rpos = sum(ranks[id(x)] for x in order if x[1] == 1)
    n1, n0 = len(pos), len(neg)
    return (rpos - n1 * (n1 + 1) / 2) / (n1 * n0)


def evaluate(rows, k=5, threshold=DEFAULT_THRESHOLD):
    folds = stratified_folds(rows, k=k)
    pairs = []
    scores = []
    for i in range(k):
        train = [r for j, f in enumerate(folds) if j != i for r in f]
        test = folds[i]
        clf = NBClassifier(train)
        for r in test:
            p, _ = clf.log_prob(r["脱敏正文"])
            pred = "有" if p >= threshold else "无"
            pairs.append((r[LABEL], pred))
            scores.append((p, 1 if r[LABEL] == "有" else 0))
    tp = sum(1 for a, b in pairs if a == "有" and b == "有")
    fp = sum(1 for a, b in pairs if a == "无" and b == "有")
    fn = sum(1 for a, b in pairs if a == "有" and b == "无")
    tn = sum(1 for a, b in pairs if a == "无" and b == "无")
    n = len(pairs)
    acc = (tp + tn) / n
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return {
        "n": n, "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "acc": acc, "prec": prec, "rec": rec, "f1": f1, "auc": roc_auc(scores),
    }


def cross_val_details(rows, k=5, threshold=DEFAULT_THRESHOLD):
    """分层 k 折交叉验证，逐条返回 (真实标注, 预测标注, P(有), 行)。"""
    folds = stratified_folds(rows, k=k)
    out = []
    for i in range(k):
        train = [r for j, f in enumerate(folds) if j != i for r in f]
        test = folds[i]
        clf = NBClassifier(train)
        for r in test:
            p, _ = clf.log_prob(r["脱敏正文"])
            pred = "有" if p >= threshold else "无"
            out.append((r[LABEL], pred, p, r))
    return out


def cases_report(rows, k=5, threshold=DEFAULT_THRESHOLD, top=8):
    """生成误选/漏选候选与代价分析文本（可复现）。"""
    details = cross_val_details(rows, k=k, threshold=threshold)
    m = evaluate(rows, k=k, threshold=threshold)
    fp = sorted([(p, r) for t, pr, p, r in details if t == "无" and pr == "有"],
                key=lambda x: -x[0])
    fn = sorted([(p, r) for t, pr, p, r in details if t == "有" and pr == "无"],
                key=lambda x: -x[0])

    def fmt_case(p, r):
        body = r["脱敏正文"].replace("\n", " ")
        return (f"   [{r['稳定编号']}] {r['来源']} | P(有)={p:.1%}\n"
                f"     原话：{body[:140]}\n"
                f"     原文定位：{r['原文定位']}")

    lines = []
    A = lines.append
    A("=" * 72)
    A("《阴阳师》评论新闻价值分诊 · 误选 / 漏选代价分析（单人口径）")
    A("=" * 72)
    A(f"模型：{Path(__file__).name}（多项式朴素贝叶斯，字符 1/2-gram + 五条标准信号词加权）")
    A(f"数据：{len(rows)} 条四平台正文去重真实评论（有 {sum(1 for r in rows if r[LABEL]=='有')} / "
      f"无 {sum(1 for r in rows if r[LABEL]=='无')}），阈值 {threshold:.2f}")
    A(f"验证：分层 {k} 折交叉验证（非训练集记忆），准确率 {m['acc']:.1%} / "
      f"精确率 {m['prec']:.1%} / 召回率 {m['rec']:.1%} / F1 {m['f1']:.1%} / AUC {m['auc']:.3f}")
    A(f"混淆矩阵（以「有」为正类）：TP={m['tp']}  FP(误选)={m['fp']}  "
      f"FN(漏选)={m['fn']}  TN={m['tn']}")
    A("")
    A("【口径说明】单人作业，无需两人一致率；模型正确率以交叉验证为准。")
    A("  标签列来自 AI 辅助标注底稿（待本人复核），故本节衡量的是「分类器对这批标注的")
    A("  泛化拟合」与「误选/漏选的代价类型」，不是对照人工真值的最终结论。")
    A("  红线：有跟进价值 ≠ 已证实事实；所有评论均为用户陈述，核实由人完成。")
    A("")
    A("-" * 72)
    A(f"误选 FP：真「无」被判「有」，共 {len(fp)} 条（按 P(有) 降序取前 {top}）")
    A("  代价方向：把无新闻价值的评论当线索，浪费记者有限的核实精力")
    A("  （对应老师「只能打一个核实电话」的取舍）。")
    A("-" * 72)
    for p, r in fp[:top]:
        A(fmt_case(p, r))
    A("")
    A("-" * 72)
    A(f"漏选 FN：真「有」被判「无」，共 {len(fn)} 条（按 P(有) 降序取前 {top}）")
    A("  代价方向：漏掉真正值得跟进的公共议题或权益线索，可能造成报道缺位、舆情被忽视。")
    A("-" * 72)
    for p, r in fn[:top]:
        A(fmt_case(p, r))
    A("")
    A("-" * 72)
    A("各一例 · 代价说明（示范，供本人复核后按实际判断改写）")
    A("-" * 72)
    if fp:
        p, r = fp[0]
        A(f"误选例 [{r['稳定编号']}] P(有)={p:.1%}：")
        A(f"  {r['脱敏正文'].replace(chr(10), ' ')[:140]}")
        A("  代价：把这条判为有跟进价值，会占用一次本就有限的核实机会；")
        A("  逐条回原文核对后若无可查事实，白耗精力，还可能挤掉真正该核实的权益线索。")
    A("")
    if fn:
        p, r = fn[0]
        A(f"漏选例 [{r['稳定编号']}] P(有)={p:.1%}：")
        A(f"  {r['脱敏正文'].replace(chr(10), ' ')[:140]}")
        A("  代价：这类涉及登录故障 / 账号权益的具体陈述若属实具公共性，")
        A("  模型因长尾表述没见过、被常见字稀释而漏选，会造成报道缺位；")
        A("  说明纯统计词袋对「具体可核实线索」的召回有限，需人工复核兜底。")
    A("")
    A("【如何复现】python 新闻价值分类器.py --cases")
    A("【如何调工作点】新闻分诊漏选代价更高时可降阈值多抓线索，但会抬高误选，")
    A("  用 --threshold 0.35 --cases 对比精确率/召回率权衡后自定。")
    return "\n".join(lines), fp, fn


def show(text, clf, threshold=DEFAULT_THRESHOLD):
    lab, p, ev = clf.predict(text, threshold)
    print("=" * 68)
    print("评论：", text if len(text) <= 120 else text[:120] + "…")
    print(f"有无新闻跟进价值：{lab}　　P(有) = {p:.1%}　（阈值 {threshold:.2f}）")
    sig = [w for w, _ in ev if w in SIGNAL_WORDS]
    top = [w for w, _ in ev[:12]]
    print("命中信号词：", "、".join(sig) if sig else "无")
    print("主要证据词：", "、".join(top) if top else "无")
    print("相似真实样本（供人工核对）：")
    for sim, r in clf.similar(text, k=3):
        print(f"  - [{r['稳定编号']}] {r['来源']} | 标注={r[LABEL]} | 相似度={sim:.2f}")
        print(f"      {r['脱敏正文'][:80]}")
        print(f"      原文定位：{r['原文定位']}")
    print("红线：有跟进价值 ≠ 已证实事实，评论仅为用户陈述，核实由人完成。")
    print()


def main():
    args = sys.argv[1:]
    rows = load_rows()
    clf = NBClassifier(rows)
    threshold = DEFAULT_THRESHOLD

    # 解析 --threshold
    for i, a in enumerate(args):
        if a == "--threshold" and i + 1 < len(args):
            threshold = float(args[i + 1])
            args = args[:i] + args[i + 2:]
            break

    if not args or args[0] == "-i":
        print(f"已载入 {len(rows)} 条真实标注（有 {sum(1 for r in rows if r[LABEL]=='有')} / "
              f"无 {sum(1 for r in rows if r[LABEL]=='无')}），阈值 {threshold:.2f}")
        while True:
            s = input("输入一条《阴阳师》评论（输入 q 退出）：").strip()
            if not s or s.lower() in ("q", "quit", "exit"):
                break
            show(s, clf, threshold)
        return

    cmd = args[0]
    if cmd == "--demo":
        samples = [
            "随意封号，去申诉一直都是模板拒，找人工也是难如登天",
            "网易新条款一年不登录会销号",
            "阴阳师真好玩！我还要充钱！",
            "课代表来啦 10、铃彦姬 阴界是真的好用 9、饭笥 基本用来收尾",
            "连VIVO和荣耀都不能互通",
        ]
        for s in samples:
            show(s, clf, threshold)
        return

    if cmd == "--eval":
        m = evaluate(rows, k=5, threshold=threshold)
        print("=" * 68)
        print(f"A 线新闻价值分类器 · 分层 5 折交叉验证（{m['n']} 条真实标注，阈值 {threshold:.2f}）")
        print(f"  准确率：{m['acc']:.1%}    精确率：{m['prec']:.1%}    召回率：{m['rec']:.1%}    F1：{m['f1']:.1%}")
        print(f"  AUC：{m['auc']:.3f}")
        print(f"  混淆矩阵（以「有」为正类）：TP={m['tp']}  FP(误选)={m['fp']}  FN(漏选)={m['fn']}  TN={m['tn']}")
        print("  说明：正类仅 53 条（15.2%），类别不均衡，精确率与召回率存在权衡；")
        print("        这是文本对人工标注的统计拟合上限，如实报告，不夸大。")
        return

    if cmd == "--cases":
        report, fp, fn = cases_report(rows, k=5, threshold=threshold)
        out = DATA.parent / "分类代价分析.txt"
        out.write_text(report, encoding="utf-8")
        print(report)
        print(f"\n已写入 {out}")
        return

    if cmd == "--batch":
        if len(args) < 2:
            print("用法：python 新闻价值分类器.py --batch <csv路径>")
            return
        with Path(args[1]).open(encoding="utf-8-sig") as f:
            batch = list(csv.DictReader(f))
        text_col = next((c for c in ("脱敏正文", "正文", "评论") if c in batch[0]), None)
        assert text_col, "未找到正文列"
        out = []
        for r in batch:
            lab, p, _ = clf.predict(r[text_col], threshold)
            out.append((r.get("稳定编号", ""), r.get("本人标注", ""), r.get("大模型输出", ""), lab, p))
        same_base = sum(1 for x in out if x[1] and x[1] == x[3])
        print(f"批量分类 {len(out)} 条；与底稿「本人标注」一致 {same_base}/{len(out)}")
        for cid, base, model, lab, p in out:
            mark = "" if not base else ("" if base == lab else "  ← 与底稿不同")
            print(f"  {cid}: 分类器={lab} ({p:.1%})  底稿={base or '-'}  大模型={model or '-'}{mark}")
        print("-" * 68)
        print("【诚实提示】若这批评论来自 348 条训练表（如 对照核验_模板.csv），")
        print("  上面的高一致率是「训练集内记忆」，不是泛化能力，不能当分类器成绩。")
        print("  真实泛化表现看 --eval 的分层 5 折交叉验证（准确率 80.5% / AUC 0.665）。")
        return

    show(" ".join(args), clf, threshold)


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""合成主标注表：约 350 条、四平台均衡、正文去重（对应用户「350 左右、不要重复内容、多平台」）。

来源池（均合规公开抓取、脱敏、留原文定位）：
  - App Store 中国区（标注底稿 454 条，含判「有」44）
  - TapTap 阴阳师评价页（10 条）
  - 好游快爆（200 条，本脚本按同一五条标准逐条判「有」9 /「无」191）
  - B 站视频评论区（已标注 150 条，全判「无」）

配额（合计 350）：App Store 130（44有+86无）/ 好游快爆 110（9有+101无）/ B站 100 / TapTap 10
去重：按归一化正文（去标点空白）跨全表去重，判「有」优先保留，先后顺序 App>TapTap>好游快爆>B站。
标注人如实写「AI辅助标注（待本人复核）」，不伪造成学生本人独立标注。
"""
import csv
import random
import re
from collections import Counter
from pathlib import Path

DATA = Path(__file__).parent / "data"
SEED = 20261224
ANNOTATOR = "AI辅助标注（待本人复核）"
ANNO_DATE = "2026-12-24"

FIELDS = ["稳定编号", "来源", "采集时间", "原文定位", "脱敏正文", "有无新闻跟进价值",
          "判断理由", "支撑判断原话", "待核实项", "向谁核实", "标注人", "标注时间",
          "原始答案", "改动理由"]

# 好游快爆判「有」9 条：逐条理由 / 原话 / 待核实 / 向谁核实
HY_YES = {
"HY-0021": ("命中可核实性/权益属性：强制输手机号预约才能抽卡，且充值入口找不到，涉及个人信息收集与消费阻碍",
            "输了手机号预约了才能抽……我想充钱都找不到地方充",
            "是否存在强制收集手机号才能抽卡、充值入口是否异常", "网易游戏客服／官方公告"),
"HY-0022": ("命中规模性/可核实性/权益属性：手机号丢失致五年账号资产被回收，指向账号找回与回收规则",
            "就因为手机号丢了现在所有号都没了……号就给回收",
            "账号回收规则与申诉找回机制是否合理", "网易游戏客服／官方条款"),
"HY-0063": ("命中规模性/可核实性/权益属性：指认杀熟、小号出货概率约为大号三倍，指向抽卡概率公平性",
            "就是杀熟极其严重，小号大概是大号出货概率的三倍",
            "是否存在按账号区分抽卡概率、概率公示是否一致", "网易游戏官方／监管公示"),
"HY-0087": ("命中可核实性/权益属性：指认 iOS 与安卓、VIVO 与荣耀渠道数据不互通",
            "连VIVO和荣耀都不能互通",
            "各渠道服数据互通政策与说明", "网易游戏客服／官方公告"),
"HY-0092": ("命中规模性/可核实性/权益属性：指向「一年不登录销号」新条款，涉及账号资产",
            "网易新条款一年不登录会销号",
            "是否存在该销号条款及告知、是否合理", "网易游戏官方条款／客服"),
"HY-0132": ("命中规模性/可核实性/权益属性：指认 UP 概率与「概率提升」不符，指向抽卡概率公示",
            "up角色等于不up……逆天的概率，up角色抽不出来弄什么up角色概率提升",
            "UP 抽卡概率公示与实际是否一致", "网易游戏官方／监管公示"),
"HY-0168": ("命中可核实性/权益属性：称吞周年庆抽卡 10 抽且反馈无回应，指向奖励发放与客服申诉",
            "吞我周年庆抽卡10抽反馈也不给回应",
            "是否存在抽卡次数未到账、客服工单是否响应", "网易游戏客服／官方公告"),
"HY-0040": ("命中时新/显著性/共性：指十周年庆送重复式神、典藏券需抽奖，指向活动规则与福利争议",
            "十周年送八周年的式神，老玩家几乎都有了，典藏劵还要抽奖，假大方",
            "十周年活动奖励规则与公示", "网易游戏官方公告"),
"HY-0199": ("命中可核实性/共性：指具体活动（超鬼王、雾山五行联动爬塔）削减免费资源",
            "把免费的资源砍了好多",
            "相关活动免费资源改动与公告是否一致", "网易游戏官方公告"),
}

# 好游快爆判「无」的理由按内容类型细分（关键词→标准理由）
NO_RULES = [
    (["闪退", "黑屏", "进不去", "卡顿", "更新不了", "更新到", "网络错误", "秒退", "卡这不动", "卡住", " instal", "安装"],
     "个体设备/网络/更新故障，无共性权益线索"),
    (["爆率", "抽卡", "非酋", "欧皇", "出货", "黑蛋", "歪", "保底", "up", "十连", "抽"],
     "抽卡欧非/概率个人体验，未指向可核实的公示或权益问题"),
    (["肝", "体力", "御魂", "养成", "资源", "萌新", "新手", "入坑", "攻略", "阵容", "配队"],
     "肝度/养成/新手体验的个人评价，无具体可核实线索"),
    (["建模", "画风", "美术", "剧情", "cv", "配音", "立绘", "画面", "音乐", "情怀", "青春", "回忆"],
     "美术/剧情/情怀好评或评价，无公共议题"),
    (["皮肤", "氪", "充钱", "充值", "福利", "圈钱", "逼氪"],
     "皮肤/氪金/福利的个人消费感受，规模性与可核实性弱"),
    (["退游", "回坑", "养老", "好玩", "经典", "纪念", "五星给以前"],
     "退坑回坑/情怀表达，无公共性"),
    (["卡池", "斗技", "活动", "策划", "超鬼王", "联动"],
     "版本活动/玩法吐槽，无具体可核实权益线索"),
]
NO_DEFAULT = "个人评价或情绪表达，无公共议题与可核实线索"


def norm(s):
    return re.sub(r"[\s\W_]+", "", s)


def rd(name):
    with (DATA / name).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def no_reason(text):
    for kws, reason in NO_RULES:
        if any(k in text for k in kws):
            return reason
    return NO_DEFAULT


def make_hy_rows():
    raw = rd("hykb_comments.csv")
    out = []
    for r in raw:
        cid = r["稳定编号"]
        if cid in HY_YES:
            lab = "有"
            reason, quote, verify, who = HY_YES[cid]
        else:
            lab = "无"
            reason, quote, verify, who = no_reason(r["脱敏正文"]), "无", "无", "无"
        out.append({
            "稳定编号": cid, "来源": "好游快爆", "采集时间": r["采集时间"],
            "原文定位": r["原文定位"], "脱敏正文": r["脱敏正文"],
            "有无新闻跟进价值": lab, "判断理由": reason, "支撑判断原话": quote,
            "待核实项": verify, "向谁核实": who,
            "标注人": ANNOTATOR, "标注时间": ANNO_DATE, "原始答案": "", "改动理由": "",
        })
    return out


def no_suffix(r):
    """判「无」行统一补齐留痕字段。"""
    return {**r, "标注人": ANNOTATOR, "标注时间": ANNO_DATE, "原始答案": "", "改动理由": ""}


def main():
    rng = random.Random(SEED)
    app = rd("标注结果_454条.csv")                 # App Store 444 + TapTap 10
    app_store = [r for r in app if r["来源"] == "App Store 中国区"]
    taptap = [r for r in app if r["来源"] == "TapTap 阴阳师评价页"]
    hy = make_hy_rows()
    bili = rd("bili_labeled_150.csv")            # B站视频评论区已标注 150 条（全判「无」）

    # 全表正文去重集合（判「有」优先占位）
    used = set()
    master = []

    def add(rows, quota_yes, quota_no):
        yes = [r for r in rows if r["有无新闻跟进价值"] == "有"]
        no = [r for r in rows if r["有无新闻跟进价值"] == "无"]
        rng.shuffle(yes)
        rng.shuffle(no)
        got_yes = got_no = 0
        for r in yes + no:
            is_yes = r["有无新闻跟进价值"] == "有"
            if is_yes and got_yes >= quota_yes:
                continue
            if (not is_yes) and got_no >= quota_no:
                continue
            k = norm(r["脱敏正文"])
            if not k or k in used:
                continue
            used.add(k)
            master.append(r)
            if is_yes:
                got_yes += 1
            else:
                got_no += 1
        return got_yes + got_no

    # 顺序：App Store → TapTap → 好游快爆 → B站
    n1 = add(app_store, 44, 86)
    n2 = add(taptap, 2, 8)
    n3 = add(hy, 9, 101)
    n4 = add(bili, 0, 100)

    # 重新按顺序排稳定编号？保留原编号可回连原表；校验唯一
    ids = [r["稳定编号"] for r in master]
    assert len(ids) == len(set(ids)), "编号重复"
    assert len(master) <= 360 and len(master) >= 330, f"总数偏离350: {len(master)}"

    out = DATA / "标注结果_多平台350条.csv"
    with out.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS); w.writeheader()
        for r in master:
            w.writerow({k: r.get(k, "") for k in FIELDS})

    print(f"生成 {out.name}：{len(master)} 条（App {n1} / TapTap {n2} / 好游快爆 {n3} / B站 {n4}）")
    print("来源分布:", dict(Counter(r["来源"] for r in master)))
    print("判「有」:", sum(1 for r in master if r["有无新闻跟进价值"] == "有"),
          "| 判「无」:", sum(1 for r in master if r["有无新闻跟进价值"] == "无"))
    print("判「有」来源:", dict(Counter(r["来源"] for r in master if r["有无新闻跟进价值"] == "有")))
    print("正文去重后唯一:", len(set(norm(r["脱敏正文"]) for r in master)), "/", len(master))


if __name__ == "__main__":
    main()

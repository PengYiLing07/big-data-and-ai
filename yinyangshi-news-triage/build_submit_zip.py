"""按老师 12/31 截图【提交内容】严格打包提交 zip（可复现）。

截图要求（学习通上传 1 个压缩包，内含）：
1. 可运行源代码、DATA_CARD.md、MODEL_CARD.md、README.md（含复现命令）及脱敏后的分析表与结果表；
2. 简明《评测与审计报告》PDF（把阶梯对照、混淆矩阵、分组审计、20 条盲测原始凭证与边界清单汇集清楚；
   重证据轻篇幅）；
3. 12 月 31 日汇报演示文稿（PPT 或 PDF）。

打包口径（2026-12-31 用户定案「只留点名文件」）：包内严格只放上面三类点名文件 + 让它们「能跑、能核」的
最小配套集，共 16 个文件，包内路径为根相对（不再套 yinyangshi-news-triage/ 目录层）：
- 根目录：DATA_CARD.md、MODEL_CARD.md、README.md（含复现命令 python run_eval.py）、
  可运行源代码（爆款概率分类器.py、run_eval.py）、评测与审计报告.pdf、
  第七组_剪辑实习生选题助手_演示文稿.pptx（源：12月31日汇报演示文稿.pptx）；
- data/：脱敏分析表（A 线 348 条主表、156 条 1:1 平衡主表、391 条底表）+ 结果表
  （三档对照 / 分组审计 / 错因归类 / 混淆矩阵与指标 / 抽检核实 A、B 线）。
- 20 条盲测原始凭证已汇集进《评测与审计报告》PDF；`盲测原始凭证/` 文件夹、`数据测验表/` 文件夹、
  生成脚本（build_*.py、ui_template.html）、抓取脚本、旧 391 口径留档、过程文档与演示素材
  全部留在 GitHub 仓库，不进包。
"""
import zipfile
from pathlib import Path

base = Path(".")
out = base / "单人组_剪辑实习生选题助手_分类器建模与评测.zip"

# ├─ 根目录：三张卡片 + README（含复现命令）+ 可运行源代码 + 报告 PDF + 汇报 PPT
root_files = [
    "README.md", "DATA_CARD.md", "MODEL_CARD.md",
    "爆款概率分类器.py", "run_eval.py",
    "评测与审计报告.pdf",
]

# ├─ 脱敏分析表与结果表（老师截图第 1 项要的「脱敏后的分析表与结果表」）
data_files = [
    # 脱敏分析表
    ("data/标注结果_多平台350条.csv", "data/分析表_A线_四平台评论348条_脱敏.csv"),
    ("data/bilibili_videos_balance156.csv", "data/分析表_爆款建模_156条_1比1.csv"),
    ("data/bilibili_videos.csv", "data/分析表_爆款底表_391条.csv"),
    # 结果表
    ("data/评测结果_三档对照.csv", "data/结果表_三档对照.csv"),
    ("data/评测结果_分组审计.csv", "data/结果表_分组审计.csv"),
    ("data/评测结果_20条错因归类.csv", "data/结果表_错因归类.csv"),
    ("data/评测结果_混淆矩阵与指标.txt", "data/结果表_混淆矩阵与指标.txt"),
    ("data/抽检核实表_A线.csv", "data/结果表_抽检核实_A线.csv"),
    ("data/抽检核实表_B线.csv", "data/结果表_抽检核实_B线.csv"),
]

pairs = []
for f in root_files:
    pairs.append((f, f))
# 汇报演示文稿：源文件沿用仓库名，包内按老师「组号_项目简称_演示文稿」命名
pairs.append(("12月31日汇报演示文稿.pptx", "第七组_剪辑实习生选题助手_演示文稿.pptx"))
for src, dst in data_files:
    pairs.append((src, dst))

miss = [src for src, _ in pairs if not (base / src).exists()]
assert not miss, f"缺失文件: {miss}"

with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for src, dst in pairs:
        z.write(base / src, dst)

print("已打包", out.name, out.stat().st_size, "字节,", len(pairs), "个文件")
with zipfile.ZipFile(out) as z:
    assert z.testzip() is None, "zip 完整性失败"
    print("zip 完整性 OK")
    for n in z.namelist():
        print("  ", n)

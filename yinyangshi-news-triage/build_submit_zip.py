"""按老师 12/31 截图【提交内容】严格打包提交 zip（可复现）。

截图要求（学习通上传 1 个压缩包，内含）：
1. 可运行源代码、DATA_CARD.md、MODEL_CARD.md、README.md（含复现命令）及脱敏后的分析表与结果表；
2. 简明《评测与审计报告》PDF（把阶梯对照、混淆矩阵、分组审计、20 条盲测原始凭证与边界清单汇集清楚；
   重证据轻篇幅）；
3. 12 月 31 日汇报演示文稿（PPT 或 PDF）。

打包口径（2026-12-31 终版）：只打截图点名的三类文件 + 让它们「能跑、能核」的最小配套集：
- 根目录：三张卡片 + README（含复现命令）+ 两个可运行入口 + 报告 PDF + 汇报 PPT；
- data/：脱敏分析表（A 线 348 条主表、156 条 1:1 平衡主表、391 条底表）+ 结果表（三档对照 /
  分组审计 / 20 条错因归类 / 混淆矩阵与指标）+ 抽检核实。
- 20 条盲测原始凭证：`盲测原始凭证/` 下 20 题逐条真值（密钥）+ 两轮盲测卷（xlsx）+ 4 张带任务栏
  时间戳截图（17:15 / 17:25 / 17:33 / 17:44）。
- 数据测验表：`数据测验表/` 下 20 题考卷、我的两轮答案（密封）、AI 作答、答题程序、判卷程序与结果。
- 其余开发脚手架（build_*.py、ui_template.html、旧 391 留档、旧截图、演示 GIF/二维码、过程文档、
  线上演示链接等）全部留在 GitHub 仓库，不进包。
"""
import zipfile
from pathlib import Path

base = Path(".")
out = base / "单人组_剪辑实习生选题助手_分类器建模与评测.zip"

# ├─ 根目录：卡片 + 源码（可运行入口）+ 报告 + PPT
root_files = [
    "README.md", "DATA_CARD.md", "MODEL_CARD.md",
    "爆款概率分类器.py", "run_eval.py",
    "评测与审计报告.pdf", "12月31日汇报演示文稿.pptx",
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

# ├─ 20 条盲测原始凭证（老师截图第 2 项：20 条盲测原始凭证）
blind_files = [
    ("data/盲测包_20条_1比1_真值密钥.csv", "盲测原始凭证/20条盲测_真值密钥（20题逐条答案）.csv"),
    ("data/盲测包_20条_1比1_模型分数_第1轮后再看.csv", "盲测原始凭证/20条盲测_分类器分数（第1轮后再看）.csv"),
    ("数据表/盲测卷_20条_1比1_两轮.xlsx", "盲测原始凭证/20条盲测卷_两轮（我填的原始卷）.xlsx"),
    ("数据表/留存_第1轮已填快照_20261231_1725.xlsx", "盲测原始凭证/留存_第1轮已填快照_20261231_1725.xlsx"),
    ("数据表/留存_第2轮已填原始快照_20261231_1744.xlsx", "盲测原始凭证/留存_第2轮已填原始快照_20261231_1744.xlsx"),
    ("数据表/盲测原始凭证_20261231/01_第1轮开始_1715.png", "盲测原始凭证/01_第1轮开始_1715.png"),
    ("数据表/盲测原始凭证_20261231/02_第1轮填完_1725.png", "盲测原始凭证/02_第1轮填完_1725.png"),
    ("数据表/盲测原始凭证_20261231/03_第2轮开始_1733.png", "盲测原始凭证/03_第2轮开始_1733.png"),
    ("数据表/盲测原始凭证_20261231/04_第2轮填完_1744.png", "盲测原始凭证/04_第2轮填完_1744.png"),
]

# ├─ 数据测验表（考卷制：01 考卷 → 02 答案密封 → 03 AI 作答 → 05 判卷 → 06/07/08 结果）
dt_files = [
    "数据测验表/00_说明.md",
    "数据测验表/01_考卷_给AI作答.csv",
    "数据测验表/02_我的答案_密封.csv",
    "数据测验表/03_AI作答_分类器.csv",
    "数据测验表/04_AI答题程序.py",
    "数据测验表/05_判卷程序.py",
    "数据测验表/06_逐条判卷表.csv",
    "数据测验表/07_最终准确率汇总.csv",
    "数据测验表/08_测验报告.txt",
    "数据测验表/09_导入考卷与我的答案.py",
    "数据测验表/数据测验表_最终结果.docx",
]

# 构造 (源路径, 包内路径) 列表：根目录文件保持原名，其余按上面的映射改名
pairs = []
for f in root_files:
    pairs.append((f, f))
for src, dst in data_files + blind_files:
    pairs.append((src, dst))
for f in dt_files:
    pairs.append((f, f))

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

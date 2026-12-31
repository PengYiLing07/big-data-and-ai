"""按老师命名规范打包最终提交 zip（可复现）。

口径（2026-12-31 精简）：只打“老师要求递交的三项 + 数据测验表 + 数据表 + 演示素材”，
其余开发脚手架（build_*.py、ui_template.html、旧 391 盲测留档、A 线评论表、旧版截图等）
全部留在 GitHub 仓库，不入包。数据表/ 与 data/ 下的数据文件不做任何改动。
"""
import zipfile
from pathlib import Path

base = Path(".")
out = base / "单人组_剪辑实习生选题助手_分类器建模与评测.zip"

# 根目录：卡片 + 源码（主线）+ 报告 + PPT + 演示素材
root_files = [
    "README.md", "DATA_CARD.md", "MODEL_CARD.md", "网址与出处清单.md",
    "答辩后修订说明.md", "自我复查与取舍记录.md",
    "爆款概率分类器.py", "run_eval.py", "抽检工具.py", "阴阳师爆款概率分类器.html",
    "评测与审计报告.pdf", "12月31日汇报演示文稿.pptx",
    "在线演示二维码.png", "在线演示运行效果.gif",
]

# data/：主表 + 评测结果 + 抽检 + 判卷所需真值/卷面分数 + 旧 391 口径留档（报告引用的 4 个小文本）
data_files = [
    "data/bilibili_videos.csv", "data/bilibili_videos_balance156.csv",
    "data/评测结果_三档对照.csv", "data/评测结果_分组审计.csv",
    "data/评测结果_20条错因归类.csv", "data/评测结果_混淆矩阵与指标.txt",
    "data/抽检核实表_A线.csv", "data/抽检核实表_B线.csv", "data/抽检核实说明.txt",
    "data/盲测包_20条_1比1_模型分数_第1轮后再看.csv", "data/盲测包_20条_1比1_真值密钥.csv",
    "data/旧391口径/评测结果_三档对照.csv", "data/旧391口径/评测结果_分组审计.csv",
    "data/旧391口径/评测结果_20条错因归类.csv", "data/旧391口径/评测结果_混淆矩阵与指标.txt",
]

# 数据测验表/：考卷制全流程（01 考卷 → 05 判卷程序 → 06/07/08 结果 + 结果 docx）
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

# 数据表/：不动（1:1 平衡数据表 + 两轮盲测卷 + 两个时点快照 + 4 张时间戳截图）
dt2_files = [
    "数据表/00_本次改造说明.md",
    "数据表/阴阳师爆款预测_正式样本_156条_1比1.xlsx",
    "数据表/盲测卷_20条_1比1_两轮.xlsx",
    "数据表/留存_第1轮已填快照_20261231_1725.xlsx",
    "数据表/留存_第2轮已填原始快照_20261231_1744.xlsx",
    "数据表/盲测原始凭证_20261231/01_第1轮开始_1715.png",
    "数据表/盲测原始凭证_20261231/02_第1轮填完_1725.png",
    "数据表/盲测原始凭证_20261231/03_第2轮开始_1733.png",
    "数据表/盲测原始凭证_20261231/04_第2轮填完_1744.png",
]

miss = [f for f in root_files + data_files + dt_files + dt2_files if not (base / f).exists()]
assert not miss, f"缺失文件: {miss}"
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for f in root_files + data_files + dt_files + dt2_files:
        z.write(f, "yinyangshi-news-triage/" + f)
print("已打包", out.name, out.stat().st_size, "字节,", len(root_files) + len(data_files) + len(dt_files) + len(dt2_files), "个文件")
with zipfile.ZipFile(out) as z:
    assert z.testzip() is None, "zip 完整性失败"
    print("zip 完整性 OK")

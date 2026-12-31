"""按老师命名规范打包最终提交 zip（可复现）。"""
import zipfile
from pathlib import Path

base = Path(".")
out = base / "单人组_剪辑实习生选题助手_分类器建模与评测.zip"

root_files = [
    "网址与出处清单.md", "岗位与出处.md", "提交指引.md",
    "答辩后修订说明.md", "自我复查与取舍记录.md",
    "DATA_CARD.md", "MODEL_CARD.md", "README.md",
    "爆款概率分类器.py", "run_eval.py", "build_ui.py", "ui_template.html", "阴阳师爆款概率分类器.html",
    "爆款预测标注规范.md", "爆款预测prompt.txt",
    "抽检工具.py", "盲测算分.py", "盲测操作指引.md", "build_blind_excel.py",
    "评测与审计报告.pdf", "12月31日汇报演示文稿.pptx",
    "网易游戏新媒体剪辑实习生_作业准备说明.docx",
    "build_report_pdf.py", "build_slides.py", "build_test_docx.py",
    "build_balance156.py", "build_blind_pack_1to1.py",
    "在线演示二维码.png", "在线演示二维码.svg", "在线演示页面截图.png",
    "在线演示运行效果.gif", "运行效果_示例1_77.9.png", "运行效果_示例3_48.4.png",
]
data_files = [
    "data/bilibili_videos.csv", "data/bilibili_videos_balance156.csv",
    "data/盲测包_20条_1比1匿名样本.csv", "data/盲测包_20条_1比1_模型分数_第1轮后再看.csv", "data/盲测包_20条_1比1_真值密钥.csv",
    "data/爆款预测标注样本_模板.csv", "data/爆款预测标注样本_32条.csv",
    "data/标注结果_多平台350条.csv",
    "data/抽检核实表_A线.csv", "data/抽检核实表_B线.csv", "data/抽检核实说明.txt",
    "data/评测结果_三档对照.csv", "data/评测结果_分组审计.csv", "data/评测结果_20条错因归类.csv",
    "data/评测结果_混淆矩阵与指标.txt",
    "data/盲测包_20条匿名样本.csv", "data/盲测包_模型建议对照_步骤一完成后再打开.csv",
    "data/盲测判断表_20条_本人填写.xlsx", "data/盲测判断表_20条_含本人结果.csv", "data/盲测结果统计.txt", "data/盲测步骤一_原始凭证_20261230.txt",
    "data/盲测原始凭证/凭证说明.txt",
    "data/盲测原始凭证/01_步骤一_213417.png", "data/盲测原始凭证/02_步骤一_213735.png",
    "data/盲测原始凭证/03_步骤二_214500.png", "data/盲测原始凭证/04_步骤二_214508.png",
    "data/盲测原始凭证/05_步骤二_214811.png", "data/盲测原始凭证/06_步骤二_215216.png",
    "data/旧391口径/评测结果_三档对照.csv", "data/旧391口径/评测结果_分组审计.csv",
    "data/旧391口径/评测结果_20条错因归类.csv", "data/旧391口径/评测结果_混淆矩阵与指标.txt",
]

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

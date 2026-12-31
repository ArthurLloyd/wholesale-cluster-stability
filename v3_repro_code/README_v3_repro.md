# 批发客户名单稳定性实验

请在 Windows 上使用 Python 3.12、Arial 和微软雅黑。将压缩包解压到较短、可写的路径，在本目录运行以下命令。

~~~powershell
python -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt
& $py -X utf8 reproduce_v3.py
~~~

如只需一个统一入口，也可运行同目录的 run.py。程序先检查原始数据和基线，再计算多种子重抽、客户归属及扰动对照。p0_multiseed、p0_customer_drift 和 p1_perturbations 分别存放对应结果。对照程序检查抽样记录、逐群统计和质心距离差。

图 1 是 Visio 流程图。v3_figures/flowchart 中保存可编辑源文件及导出件，绘图程序核对文件摘要后复制导出件。统计图由 Python 绘制。重新生成统计图不需要安装 Visio。如需另绘流程图，可在安装了 Microsoft Visio、pywin32 和 PyMuPDF 的 Windows 环境下单独运行 flowchart 下的 flow.py，输出到新建的 redraw 目录。正文式与行内公式的 LaTeX 源文件为 equations.tex。

### 名单重合度的分解

第 1 群的参考名单有 81 家。记保留人数为 r、新增人数为 a，则 J = r / (81 + a)。以 J < 0.65 为低分，新增至少 44 家时，即使原成员全部保留也会低于界限。保留不超过 52 家时，即使没有新增也会低于界限。两项条件允许同时成立。

运行入口会调用 low_overlap.py，按种子分别输出 p0_customer_drift/low_overlap_rounds.csv 和 low_overlap_summary.csv，用于复核表 B.4。四类互斥轮数依次为仅新增人数足够、仅移出人数足够、任一项单独均足够、两项合并后才足够。additions_share 以低分轮数为分母，from3_share 以低分轮次的新增户次为分母。该分解只检查给定名单的计数关系，不重新拟合聚类。

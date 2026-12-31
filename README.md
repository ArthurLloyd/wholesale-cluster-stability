# 批发客户聚类结果的稳定性与业务可执行性

## 论文复现入口

[下载完整复现包](./v3_repro_code.zip) · [SHA-256](./v3_repro_code.zip.sha256) · [浏览代码](./v3_repro_code/) · [运行说明](./v3_repro_code/README_v3_repro.md)

在原始三群参考划分上增加了多种子审计、逐客户名单漂移、抽样与观测扰动对照、质心距离差探索，以及 Visio 流程图和 Python 统计图。复现包与课程提交包中的“复现代码.zip” 逐字节一致。仅需运行下列一个入口，它会先核查固定的基线快照，再生成扩展实验及图表。

在 Windows 下用 Python 3.12（实测 3.12.16）、Arial 和微软雅黑。下载并解压上方 ZIP，或克隆仓库，然后从包含 v3_repro_code 文件夹的目录运行：

~~~powershell
cd v3_repro_code
python -m venv .venv312
$py = ".\.venv312\Scripts\python.exe"
& $py -m pip install -r requirements.txt
& $py -X utf8 reproduce_v3.py
~~~

安装依赖后可离线运行。保留 Python 断言，成功时最后输出 `V3 ALL REPRO CHECKS PASS`。脚本会在该目录下生成结果，建议使用新解压的副本。核查包括 13 项扩展输出、2 项几何结果和 12 项图源输入的 SHA-256。


### 名单重合度的分解

第 1 群的参考名单有 81 家。记保留人数为 r、新增人数为 a，则 J = r / (81 + a)。以 J < 0.65 为低分，新增至少 44 家时，即使原成员全部保留也会低于界限。保留不超过 52 家时，即使没有新增也会低于界限。两项条件允许同时成立。

运行入口会调用 low_overlap.py，按种子分别输出 p0_customer_drift/low_overlap_rounds.csv 和 low_overlap_summary.csv，用于复核表 B.4。四类互斥轮数依次为仅新增人数足够、仅移出人数足够、任一项单独均足够、两项合并后才足够。additions_share 以低分轮数为分母，from3_share 以低分轮次的新增户次为分母。该分解只检查给定名单的计数关系，不重新拟合聚类。

### 如何解读结果

- 每个独立种子分别重抽 100 轮，组内计算 J 的中位数和第 10 百分位数。按两项分别不低于 0.80、0.65 的筛选规则，三群在 10 组中的达标次数为 0、3、0。第 2 群的判断对随机序列敏感。
- 基线种子 2026 下，第 1 群有 22 轮 J 低于 0.65。新增的 1,703 户次中，1,241 户次来自原第 3 群。客户可在多轮出现。客户频率表中 `gap` 表示入袋频率减袋外频率。
- [几何分析](./v3_repro_code/v3_figures/geometry.py)中的 `gap` 指次近与最近质心的距离差。它与进入第 1 群频率的秩相关在原群内为 0.848，在原群外为 0.001。仅用于同一数据集上的探索，不代表因果关系或对未来订单的验证。
- [Visio 流程图](./v3_repro_code/v3_figures/flowchart/fig_1.vsdx)随包提供。[Python 绘图程序](./v3_repro_code/v3_figures/draw.py)校验图 1 的导出件，并将其余图形输出为 PNG、PDF 和 SVG。图 1 至 5 为正文图，S1 至 S3 为附录图，S4 为补充核对图。

## 历史基线 r8-v2.0

以下为原始版本说明。根目录的 `reproduce.py` 仅复核原始实验，固定快照仍指向 [aebec66a44ef](https://github.com/ArthurLloyd/wholesale-cluster-stability/tree/aebec66a44efec24a99d495886b3285d87bbc54a)。

论文配套版本 [r8-v2.0](https://github.com/ArthurLloyd/wholesale-cluster-stability/tree/r8-v2.0) · [下载代码、数据和论文插图](https://codeload.github.com/ArthurLloyd/wholesale-cluster-stability/zip/refs/tags/r8-v2.0)

固定三簇，用 440 家批发客户的六类年度支出检验一个问题。初次聚类中人数最少的 81 家客户，在改变初始中心、重抽客户或减少输入品类后，还会被分到一起吗？

![图 1　客户分群对照与稳定性判定流程](论文插图/图1.png)

## 主要结果

每组各做 100 轮。调整兰德指数（ARI）比较整体分区，成员交并比（Jaccard，记为 J）比较对应的单个客群。下表的 J 仅针对原来的 81 家客户。

| 实验条件 | ARI 中位数 | J 中位数 | J 第 10 百分位 | J 低于 0.65 的轮数 |
|---|---:|---:|---:|---:|
| 固定客户，每轮启动一次 | 0.950 | 0.964 | 0.272 | 34 |
| 固定客户，每轮启动十次择优 | 0.990 | 0.976 | 0.964 | 0 |
| 重抽客户，每轮启动十次择优 | 0.875 | 0.825 | 0.387 | 22 |

多次启动缓解了选取初始中心带来的波动。重抽客户后，中位数达到预设的 0.80，但第 10 百分位低于 0.65，暂缓按该名单长期备货。两道门槛反映本研究的业务取舍。年度支出无法直接推断复购或库存损失。

![图 2　三种训练条件下第 1 群的 Jaccard 相似度分布](论文插图/图2.png)

删去生鲜或冷冻，目标群 J 的配对降幅中位数分别为 0.320 和 0.262。固定全体客户，仅保留生鲜重分群，匹配的簇保留 34 家、新增 13 家，J 为 34 / (81 + 13) ≈ 0.362。仅凭生鲜不足以重建原名单。

## 快速复核

下载或克隆仓库，在仓库根目录以 Python 3.12 创建虚拟环境。依赖安装完成后，核验程序使用本地文件，按原始数据重算并与存档比较。请使用默认 Python 模式，保留断言。

~~~powershell
python -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt
& $py reproduce.py
~~~

已有合适的环境时，直接执行 `python reproduce.py`。五个检查程序全部正常退出后会显示 `R8 ALL CHECKS PASS`。原实验在 Windows 上运行。复算要核对脚本和数据的字节摘要，请保留仓库中的文件编码与换行。

## 数据与许可

Cardoso, M. (2013). [Wholesale customers](https://archive.ics.uci.edu/dataset/292/wholesale%2Bcustomers). UCI Machine Learning Repository. [DOI 10.24432/C5030X](https://doi.org/10.24432/C5030X). 数据集采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。

[wholesale.zip](wholesale.zip) 是未经修改的 [UCI 原始下载包](https://archive.ics.uci.edu/static/public/292/wholesale+customers.zip)。其中 440 行均保留。派生文件包括客户行号、分群、重抽样索引、统计表及图形。许可说明针对 UCI 数据。表中的行号用于复算，原表没有商户名称。

## 复现设计与文件

- [聚类实现](core.py) 与 [主实验](audit.py) 仅用六项年度支出，先做 log(1+x) 变换，再标准化。Channel、Region 不参与拟合。固定三个簇，选择初始参考划分中人数最少的簇。每轮有放回抽取 440 行，用抽中样本估计标准化参数和中心，再对全部客户分群。
- [主记录](复跑_20261228_204046/) 保存种子 2026 对应的抽样索引、参考成员、簇画像和 800 条逐轮记录。每轮在完整输入和删列输入之间共用抽样行与启动种子，以一一匹配最大化三簇 J 之和。[核验程序](verify_r8.py) 枚举三簇的六种排列检查匹配。
- [等次数对照](复跑_20261228_204046/等次数对照_20261228_204641/三组核对.csv) 区分启动次数与客户重抽样的影响。[单品类重建](复跑_20261228_204046/特征补充_20261228_223233_834822/全样本对照.csv) 检查品类单独使用时的识别能力。
- [补充统计](补充统计/) 来自原有逐轮记录的配对与敏感性分析。重抽轮次没有时间含义。袋外指标使用同一参考划分，不能当作独立外部验证。

## 论文插图与源文件

| 图号 | 论文内容 | 来源 |
|---|---|---|
| [图 1](论文插图/图1.png) | 客户分群对照与稳定性判定流程 | [可编辑的 Visio 流程图](论文插图/图1.vsdx) |
| [图 2](论文插图/图2.png) | 三种训练条件下的成员重合度分布 | [配对明细](复跑_20261228_204046/等次数对照_20261228_204641/配对明细.csv) |
| [图 3](论文插图/图3.png) | 逐项删列后的重合度与同轮降幅 | [逐轮结果](复跑_20261228_204046/逐轮结果.csv) |
| [图 4](论文插图/图4.png) | 只用生鲜分群时的名单构成 | [全样本成员](复跑_20261228_204046/特征补充_20261228_223233_834822/全样本成员.csv) |
| [图 5](论文插图/图5.png) | 各群年度支出高于全体同品类中位数的客户比例 | [各群年度支出对照](复跑_20261228_204046/品类核对_20261228_205555/各群年度支出对照.csv) |

图 1 可用 Microsoft Visio 编辑。运行下列命令即可用现有记录重绘图 2 至图 5。[绘图程序](paper_charts.py) 使用 Arial 和微软雅黑，输出 600 dpi 的 PNG 文件。字体差异可能影响排版。

~~~powershell
& $py paper_charts.py --output "插图_复核"
~~~

如只需重绘图 4，可运行 [plot_fresh.py](plot_fresh.py)，依次传入特征补充目录和输出文件名。复跑目录里的诊断图属于实验记录，论文插图统一见上表。

## 重新拟合并绘图

以下命令在新目录建立另一套记录。按顺序执行，结束后可与已有目录下的表比对。

~~~powershell
& $py audit.py
$r = (Get-ChildItem -Directory -Filter '复跑_*' | Sort-Object LastWriteTime | Select-Object -Last 1).Name
& $py fixed_starts.py $r
& $py spend_profile.py $r
& $py feature_check.py $r
$c = (Get-ChildItem $r -Directory -Filter '等次数对照_*' | Sort-Object Name | Select-Object -Last 1).FullName
$s = (Get-ChildItem $r -Directory -Filter '品类核对_*' | Sort-Object Name | Select-Object -Last 1).FullName
$f = (Get-ChildItem $r -Directory -Filter '特征补充_*' | Sort-Object Name | Select-Object -Last 1).FullName
& $py verify_r8.py $r --control $c --full
& $py spend_profile.py $r --check $s
& $py check_spending.py $r
& $py feature_check.py $r --check $f
& $py robustness.py $r "补充统计" --check
& $py robustness.py $r "补充统计_$r"
& $py paper_charts.py --run $r --output "插图_$r"
~~~

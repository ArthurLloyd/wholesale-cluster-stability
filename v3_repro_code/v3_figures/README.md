# R8 v3 图版复现

按总控最新裁定使用 v3_outputs/v3_figures，保留封版 v2。图目、取舍、图题、数据表和统计口径见 captions.md。图1至5为主图，S1至S4供按需选用。主图宽161.5 mm，高依次为40、63、65.9、69、60 mm。保留纵横比，建议 Word 采用通栏 PNG，关闭图片压缩。PDF 嵌入字体，SVG 文字可编辑，编辑端须有 Arial 与 Microsoft YaHei。

## 运行

在 Windows、Python 3.12.16、Arial 与微软雅黑环境中解压，进入本目录。可复用已锁定的 R8 环境。若另建环境，先运行 python -m pip install -r requirements.txt。

~~~powershell
python -B -X utf8 geometry.py
python -B -X utf8 draw.py
python -B -X utf8 verify.py
~~~

末行应为 V3 FIGURES PASS。若 PATH 提供 pdffonts 和 pdftotext，verify.py 另查 PDF 所有字体的嵌入、子集及 Unicode 映射，检查中文提取。本次交付已执行这两项。PNG 600 dpi。overview.png 仅供快速浏览。sha256.txt 记录交付时的字节摘要，重绘后 PDF 时间戳和 SVG 自动标识可能变化，数值与显示须按 verify.py 和图注核对。

## 输入及边界

data 内中文文件取自固定提交 aebec66a44efec24a99d495886b3285d87bbc54a 的复跑_20261228_204046 及其对应子目录。英文文件来自已验收的 p0_multiseed、p0_customer_drift 与 p1_perturbations。origin_sha256.csv 给出各文件在项目中的原始相对路径及摘要。本包可单独重绘，不重新拟合。客户行号沿用原表1起始顺序。完整实验另按基线和扩充代码复现。

geometry.py 在冻结的参考群和原始六维支出上做确定性事后分析，无新随机抽样。verify.py 不调用绘图或几何脚本，以不同写法从标签、原始支出和逐轮记录复算。不得把客户进入某簇称作真实订单或复购。最终报告若使用这些图，附录和 README 应指向本包脚本，更新旧绘图说明。
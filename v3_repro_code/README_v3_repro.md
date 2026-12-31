# v3 离线独立复现代码包使用说明

本代码包随期末报告 v3 终稿提交包一并附带，内置未经修改的原 R8 固定提交（`aebec66a44efec24a99d495886b3285d87bbc54a`）52 文件快照、全部扩展实验脚本、事后几何距差脚本与全套 Python 出版级图表代码（含图 1 研究设计流程图，不依赖 Visio 或未推送远端分支）。

## 环境要求

- 操作系统：Windows（含 Arial 与微软雅黑字体用于中英混排图形；PDF 内嵌字体，SVG 文本可编辑）
- Python 版本：3.12（锁定环境实测 3.12.16）
- 六项锁定依赖：见根目录 `requirements.txt`

## 一键运行命令（Windows PowerShell）

```powershell
python -m venv .venv312
$py = ".\.venv312\Scripts\python.exe"
& $py -m pip install -r requirements.txt
& $py -X utf8 reproduce_v3.py
```

## 预期输出与验收标志

1. `R8 ALL CHECKS PASS`（原基线 5 项校验脚本全部通过）
2. `PASS`（Wave 2 全量 2,400 行扰动抽样、三频率与元数据哈希校验通过）
3. `Synced and verified 12/12 v3_figures/data inputs (SHA-256 exact match).`
4. `V3 FIGURES PASS`（全套 9 张 Python 出版级图表 600 dpi PNG / 矢量 PDF / SVG 及独立数值回核全部通过）
5. `Verified 13/13 deterministic Wave 2 CSV/NPY outputs` 与 `Verified 2/2 deterministic v3 geometry CSV outputs`
6. 末行输出 `V3 ALL REPRO CHECKS PASS` 且退出码为 0。

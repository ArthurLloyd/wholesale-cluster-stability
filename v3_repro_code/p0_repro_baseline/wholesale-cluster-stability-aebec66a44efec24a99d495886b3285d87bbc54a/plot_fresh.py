"""单独重绘论文图 4，复用整套图表的绘图函数。"""

from pathlib import Path
import argparse
import hashlib
import json

from paper_charts import fresh


def draw(folder, filename):
    source = folder / "全样本成员.csv"
    info = json.loads((folder / "记录.json").read_text(encoding="utf-8"))
    assert hashlib.sha256(source.read_bytes()).hexdigest() == info["files"][source.name]
    filename.parent.mkdir(parents=True, exist_ok=True)
    fresh(folder, filename)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="包含全样本成员表的特征补充目录")
    parser.add_argument("output", type=Path, nargs="?", default=Path("图4.png"))
    args = parser.parse_args()
    draw(args.directory, args.output)

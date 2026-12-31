"""从已归档的 R8 逐轮记录绘制论文图 2–5。图 1 为 Visio 研究流程。"""

import argparse
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib as mpl

mpl.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.ticker import PercentFormatter

BLUE = "#365FA5"
TEAL = "#14867F"
AMBER = "#C96D23"
INK = "#202F42"
GRAY = "#596F85"
GRID = "#DAE2EB"
LIGHT = "#E8F0FB"
SUBTLE = "#F3F6FA"
WIDTH = 6.36
mpl.rcParams.update(
    {
        "font.family": ["Arial", "Microsoft YaHei", "DejaVu Sans"],
        "font.size": 8.6,
        "axes.titlesize": 8.8,
        "axes.labelsize": 8.4,
        "xtick.labelsize": 7.6,
        "ytick.labelsize": 7.8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.axisbelow": True,
        "axes.linewidth": 0.58,
        "axes.edgecolor": GRAY,
        "axes.labelcolor": INK,
        "axes.titlepad": 6,
        "axes.labelpad": 4,
        "xtick.color": INK,
        "ytick.color": INK,
        "text.color": INK,
        "xtick.major.pad": 3,
        "ytick.major.pad": 3,
        "xtick.major.size": 2.6,
        "ytick.major.size": 2.6,
        "xtick.major.width": 0.55,
        "ytick.major.width": 0.55,
        "grid.linewidth": 0.45,
        "grid.color": GRID,
        "grid.alpha": 1,
        "lines.linewidth": 1.12,
        "axes.unicode_minus": False,
        "savefig.facecolor": "white",
        "figure.facecolor": "white",
        "pdf.fonttype": 42,
        "svg.fonttype": "none",
    }
)


def save(fig, folder, number):
    fig.savefig(folder / f"图{number}.png", dpi=600)
    plt.close(fig)


def single_folder(run, prefix):
    matches = list(run.glob(prefix + "_*"))
    if len(matches) != 1:
        raise ValueError(f"{run} 下应有一个{prefix}子目录，请明确指定所用的复跑记录。")
    return matches[0]


def stability(control, folder):
    trial = pd.read_csv(control / "配对明细.csv")
    assert len(trial) == trial.轮次.nunique() == 100
    fig, axes = plt.subplots(1, 3, figsize=(WIDTH, 2.184), sharey=True)
    fig.subplots_adjust(left=0.102, bottom=0.239, right=0.974, top=0.827, wspace=0.138)
    names = ["固定客户，单次启动", "固定客户，十次择优", "重抽客户，十次择优"]
    x = np.arange(1, 101)
    for i, col in enumerate(["单次J", "十次J", "重抽十次J"]):
        ax = axes[i]
        y = np.sort(trial[col].to_numpy())
        low = y < 0.65
        assert low.sum() == [34, 0, 22][i]
        ax.set_title(f"({chr(97 + i)})  " + names[i], fontsize=8.35)
        ax.axhspan(0, 0.65, facecolor="#FBF5EC", zorder=0)
        ax.axhline(0.65, color=AMBER, lw=0.92, ls=(0, (4, 2)))
        ax.axhline(0.80, color=GRAY, lw=0.94, ls=(0, (1.1, 1.75)))
        ax.plot(x, y, color=BLUE, lw=1.06, zorder=3)
        ax.scatter(x[~low], y[~low], color=BLUE, s=2.7, edgecolor="none", zorder=4)
        ax.scatter(x[low], y[low], color=AMBER, s=6.2, edgecolor="none", zorder=4)
        ax.set(
            xlim=(0, 102),
            ylim=(0, 1.045),
            xticks=[1, 25, 50, 75, 100],
            yticks=[0, 0.25, 0.5, 0.65, 0.8, 1],
            yticklabels=["0", "0.25", "0.50", "0.65", "0.80", "1.00"],
        )
        ax.text(
            0.955,
            0.079,
            f"低于 0.65   {low.sum()} 轮",
            ha="right",
            fontsize=8,
            transform=ax.transAxes,
            color=INK,
        )
        ax.grid(axis="x", lw=0.42)
    axes[0].set_ylabel("第 1 群重合度 J")
    fig.supxlabel("组内位次（按重合度由低到高排列）", x=0.535, y=0.021, fontsize=8.35)
    save(fig, folder, 2)


def ablation(run, folder):
    table = pd.read_csv(run / "逐轮结果.csv")
    variables = ["完整", "生鲜", "牛奶", "杂货", "冷冻", "清洁纸品", "熟食"]
    jac = table.pivot(index="repeat", columns="scenario", values="jaccard")[variables]
    # 存档的 J 和降幅各自保留七位小数。先用整数家数复算，再按存档精度逐项对照。
    exact = table.assign(ratio=table.retained / (81 + table.added)).pivot(
        index="repeat", columns="scenario", values="ratio"
    )
    np.testing.assert_allclose(exact[variables].round(7), jac, atol=1e-12, rtol=0)
    paired = exact[variables[1:]].rsub(exact["完整"], axis=0)
    observed = table.pivot(index="repeat", columns="scenario", values="drop")
    drop = observed[variables[1:]]
    np.testing.assert_allclose(paired.round(7), drop, atol=1e-12, rtol=0)
    assert len(jac) == 100 and not jac.isna().any().any()
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 2.595))
    fig.subplots_adjust(left=0.135, right=0.88, bottom=0.148, top=0.843, wspace=0.236)
    for j, (ax, frame) in enumerate(zip(axes, [jac, drop])):
        names = frame.columns.tolist()
        pos = [variables.index(key) for key in names]
        for k in [1, 4]:
            ax.axhspan(k - 0.47, k + 0.47, fc="#EBF5F3", zorder=-2)
        ax.grid(axis="x", color=GRID, zorder=-1)
        ax.axvline([0.65, 0.20][j], ls=(0, (3.5, 2)), color=AMBER, lw=1, zorder=1)
        if j:
            ax.axvline(0, color=GRAY, lw=0.72, zorder=0)
        bp = ax.boxplot(
            frame.values,
            positions=pos,
            orientation="horizontal",
            widths=0.53,
            whis=(10, 90),
            showfliers=True,
            patch_artist=True,
            medianprops={"color": INK, "linewidth": 1.16},
            whiskerprops={"color": GRAY, "linewidth": 0.76},
            capprops={"color": GRAY, "linewidth": 0.76},
            flierprops={
                "markersize": 2.2,
                "markeredgewidth": 0.5,
                "markerfacecolor": "white",
                "markeredgecolor": GRAY,
            },
        )
        for patch, index in zip(bp["boxes"], pos):
            patch.set_facecolor("#83C7B8" if index in (1, 4) else "#B5CBE9")
            patch.set_edgecolor(TEAL if index in (1, 4) else BLUE)
            patch.set_linewidth(0.78)
        ax.set(ylim=(6.55, -0.58), yticks=range(7))
        ax.tick_params(axis="y", length=0, pad=5)
        ax.spines["left"].set_visible(False)
        ax.set_yticklabels(["六项齐全"] + ["删" + s for s in variables[1:]] if not j else [""] * 7)
        ax.set_title(["(a)  第 1 群重合度 J", "(b)  同轮配对降幅"][j])
        if j:
            ax.set(xlim=(-1.04, 1.04), xticks=[-1, -0.5, 0, 0.5, 1])
            ax.text(
                0,
                0,
                "完整模型为基准",
                ha="center",
                va="center",
                fontsize=7.5,
                color=GRAY,
                bbox=dict(boxstyle="square,pad=.12", lw=0, facecolor="white"),
            )
            ax.text(
                1.185,
                1.075,
                "中位数",
                transform=ax.transAxes,
                va="center",
                ha="center",
                fontsize=8.3,
            )
            for i, k in enumerate(names, 1):
                ax.text(
                    1.19,
                    i,
                    f"{frame[k].median():.3f}",
                    ha="center",
                    va="center",
                    fontsize=8.15,
                    color=TEAL if i in (1, 4) else INK,
                    transform=ax.get_yaxis_transform(),
                    weight="bold" if i in (1, 4) else "normal",
                )
        else:
            ax.set(xlim=(-0.03, 1.04), xticks=np.arange(0, 1.01, 0.2))
    save(fig, folder, 3)


def fresh(feature_dir, output_file):
    clients = pd.read_csv(feature_dir / "全样本成员.csv")
    assert clients.原行号.nunique() == len(clients) == 440
    assert clients.参考群.eq(1).sum() == 81
    rows = []
    for _, part in clients.groupby("仅生鲜"):
        kept = part.参考群.eq(1).sum()
        rows.append((part.生鲜.min(), part.生鲜.max(), kept, len(part) - kept))
    rows.sort()
    assert sum(row[2] for row in rows) == 81 and rows[0][2:] == (34, 13)
    fig, ax = plt.subplots(figsize=(WIDTH, 1.646))
    fig.subplots_adjust(left=0.005, right=0.995, top=0.99, bottom=0.015)
    ax.set(xlim=(-201, 365), ylim=(-0.55, 3.43))
    ax.axis("off")
    for x, title, col in [
        (-139, "生鲜支出范围", INK),
        (-40, "原名单内", BLUE),
        (102, "原名单外", TEAL),
        (286, "合计（家）", INK),
        (344, "J", INK),
    ]:
        ax.text(x, 3.01, title, ha="center", va="center", color=col, fontsize=8.6)
    ax.axhline(2.55, color=GRAY, lw=0.72)
    ax.axhline(-0.48, color=GRAY, lw=0.72)
    ax.axvspan(-0.4, 0.4, ymin=0.018, ymax=0.78, fc=GRAY)
    for y, (low, high, kept, extra) in zip([2, 1, 0], rows):
        if y == 2:
            ax.axhspan(1.53, 2.51, color=SUBTLE, zorder=-2)
        ax.text(-139, y, f"{low:,} – {high:,}", ha="center", va="center")
        ax.barh(y, -kept, height=0.48, color=BLUE)
        ax.barh(y, extra, height=0.48, color="#61B6A8", edgecolor=TEAL, linewidth=0.42)
        ax.text(-kept - 6, y, str(kept), ha="right", va="center", color=BLUE, weight="bold")
        ax.text(extra + 6, y, str(extra), ha="left", va="center", color=INK)
        ax.text(286, y, str(kept + extra), ha="center", va="center")
        ax.text(
            344,
            y,
            f"{kept / (81 + extra):.3f}",
            ha="center",
            va="center",
            weight="bold" if y == 2 else "normal",
        )
    ax.plot([0, 0], [-0.46, 2.52], color=GRAY, lw=0.61)
    fig.savefig(output_file, dpi=600)
    plt.close(fig)


def profile(profile_dir, folder):
    table = pd.read_csv(profile_dir / "各群年度支出对照.csv")
    fig, axes = plt.subplots(1, 3, figsize=(WIDTH, 2.287), sharey=True)
    fig.subplots_adjust(left=0.099, right=0.988, top=0.835, bottom=0.156, wspace=0.15)
    for ax, (k, g) in zip(axes, table.groupby("群"), strict=True):
        z = g.高于 / g.客户数
        assert np.allclose(z, g.高于占比) and len(z) == 6
        color = [BLUE, TEAL, "#7462A0"][k - 1]
        ax.set_title(f"第 {k} 群（{g.客户数.iloc[0]} 家）", fontsize=8.6)
        ax.set(
            xlim=(-0.04, 1.44),
            ylim=(5.53, -0.53),
            yticks=range(6),
            yticklabels=g.品类,
            xticks=[0, 0.5, 1],
        )
        ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        ax.tick_params(axis="both", length=0, pad=4)
        ax.spines[:].set_visible(False)
        for i, val in enumerate(z):
            ax.plot([0, 1], [i, i], c="#E2E8EF", lw=2.5, solid_capstyle="round")
            ax.plot([0, val], [i, i], c=color, lw=2.5, solid_capstyle="round")
            ax.scatter([val], [i], s=24, facecolor=color, edgecolor="white", lw=0.55, zorder=4)
            ax.text(1.41, i, f"{val:.1%}", fontsize=8.2, ha="right", va="center")
        ax.axvline(0.5, ls=(0, (3, 2)), lw=0.96, color=AMBER, zorder=3)
    save(fig, folder, 5)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=Path(__file__).parent / "复跑_20261228_204046")
    parser.add_argument("--output", type=Path, required=True, help="图 2 至图 5 的输出目录")
    args = parser.parse_args()
    control = single_folder(args.run, "等次数对照")
    feature_dir = single_folder(args.run, "特征补充")
    profile_dir = single_folder(args.run, "品类核对")
    args.output.mkdir(parents=True, exist_ok=True)
    stability(control, args.output)
    ablation(args.run, args.output)
    fresh(feature_dir, args.output / "图4.png")
    profile(profile_dir, args.output)
    print("图 2 至图 5 已生成", args.output)

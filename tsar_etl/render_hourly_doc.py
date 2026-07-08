"""任务3 按小时汇总指标 → 可视化文档（PNG，零外部依赖，仅 matplotlib）。

内容：汇总概览、每小时 avg/max 走势折线、采样数分布柱状、Top 指标排行。
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .config import schema
from .io import read_all
from .tasks import hourly

BG = "#0d1117"
PANEL = "#161b22"
GREEN = "#39ff14"
GREEN2 = "#2ea043"
WHITE = "#ffffff"
MUTE = "#c9d1d9"

_DOC_W, _DOC_H = 13.0, 18.0


def _pick_font() -> str:
    from matplotlib.font_manager import fontManager

    avail = {f.name for f in fontManager.ttflist}
    for f in ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "Arial Unicode MS"]:
        if f in avail:
            return f
    return "DejaVu Sans"


def render(out_path: Path, data_dir: Path = None, agg_strategy: str = "groupby",
           group_keys=None) -> Path:
    data_dir = Path(data_dir or Path(__file__).resolve().parent.parent)
    out_path = Path(out_path or "results/hourly_report.png")
    font = _pick_font()
    plt.rcParams["font.sans-serif"] = [font]
    plt.rcParams["axes.unicode_minus"] = False

    raw = read_all(data_dir)
    parts = []
    for name in schema.FACT_TABLES:
        df = hourly.aggregate_hourly(raw[name], strategy=agg_strategy, group_keys=group_keys)
        df["source"] = name
        parts.append(df)
    all_df = pd.concat(parts, ignore_index=True)
    all_df["hour_bucket"] = pd.to_datetime(all_df["hour_bucket"])

    n_buckets = all_df["hour_bucket"].nunique()
    tmin, tmax = all_df["hour_bucket"].min(), all_df["hour_bucket"].max()
    sources = all_df["source"].unique().tolist()

    fig = plt.figure(figsize=(_DOC_W, _DOC_H), dpi=150)
    fig.patch.set_facecolor(BG)
    gs = fig.add_gridspec(4, 2, height_ratios=[0.7, 1.8, 1.9, 1.9], hspace=0.55, wspace=0.3)

    ax_head = fig.add_subplot(gs[0, :])
    ax_head.axis("off")
    ax_head.set_facecolor(BG)
    ax_head.text(0.01, 0.78, "按小时汇总指标可视化报告", color=GREEN, fontsize=18, fontweight="bold")
    ax_head.text(0.01, 0.36,
                 f"聚合策略：{agg_strategy}  |  分组维度：{', '.join(group_keys or ['hostid','mod'])}",
                 color=MUTE, fontsize=10)
    ax_head.text(0.01, 0.04,
                 f"时间跨度：{tmin:%Y-%m-%d %H:00} ~ {tmax:%Y-%m-%d %H:00}（{n_buckets} 个小时桶，"
                 f"{len(all_df):,} 行汇总，来源：{', '.join(sources)}）",
                 color=WHITE, fontsize=10)

    # 每小时 avg 走势
    ax_avg = fig.add_subplot(gs[1, :])
    ax_avg.set_facecolor(PANEL)
    for src, g in all_df.groupby("source"):
        s = g.groupby("hour_bucket")["avg"].mean()
        ax_avg.plot(s.index, s.values, marker="o", ms=3, label=src,
                    color=GREEN if src == "disk_tsar" else GREEN2)
    ax_avg.set_title("每小时平均指标走势（avg）", color=WHITE, fontsize=11, loc="left")
    ax_avg.tick_params(colors=MUTE, rotation=45)
    ax_avg.set_ylabel("avg", color=MUTE)
    ax_avg.legend(facecolor=PANEL, edgecolor="#30363d", labelcolor=WHITE, fontsize=8)
    for sp in ["top", "right"]:
        ax_avg.spines[sp].set_visible(False)

    # 每小时 max 走势
    ax_max = fig.add_subplot(gs[2, 0])
    ax_max.set_facecolor(PANEL)
    for src, g in all_df.groupby("source"):
        s = g.groupby("hour_bucket")["max"].max()
        ax_max.plot(s.index, s.values, marker="o", ms=3, label=src,
                    color=GREEN if src == "disk_tsar" else GREEN2)
    ax_max.set_title("每小时最大指标走势（max）", color=WHITE, fontsize=11, loc="left")
    ax_max.tick_params(colors=MUTE, rotation=45)
    ax_max.set_ylabel("max", color=MUTE)
    ax_max.legend(facecolor=PANEL, edgecolor="#30363d", labelcolor=WHITE, fontsize=8)
    for sp in ["top", "right"]:
        ax_max.spines[sp].set_visible(False)

    # 每小时采样数
    ax_samp = fig.add_subplot(gs[2, 1])
    ax_samp.set_facecolor(PANEL)
    samp = all_df.groupby("hour_bucket")["samples"].sum()
    ax_samp.bar(samp.index, samp.values, color=GREEN, alpha=0.85, width=0.03)
    ax_samp.set_title("每小时采样数（samples）", color=WHITE, fontsize=11, loc="left")
    ax_samp.tick_params(colors=MUTE, rotation=45)
    ax_samp.set_ylabel("samples", color=MUTE)
    for sp in ["top", "right"]:
        ax_samp.spines[sp].set_visible(False)

    # Top 指标排行（按 avg 均值）
    ax_top = fig.add_subplot(gs[3, :])
    ax_top.set_facecolor(PANEL)
    top = (all_df.groupby(["source", "mod"])["avg"].mean()
           .sort_values(ascending=False).head(12))
    labels = [f"{s.split('_')[0]}·{m}" for (s, m) in top.index]
    ypos = np.arange(len(top))[::-1]
    ax_top.barh(ypos, top.values, color=GREEN2)
    ax_top.set_yticks(ypos)
    ax_top.set_yticklabels(labels, color=MUTE, fontsize=8)
    ax_top.set_title("Top 12 指标（按平均值的均值）", color=WHITE, fontsize=11, loc="left")
    ax_top.tick_params(colors=MUTE)
    ax_top.set_xlabel("avg(均值)", color=MUTE)
    for sp in ["top", "right"]:
        ax_top.spines[sp].set_visible(False)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, facecolor=BG, bbox_inches="tight")
    plt.close(fig)
    return out_path

"""任务2 时间戳解析 → 可视化文档（PNG，零外部依赖，仅 matplotlib）。

内容：解析示例（毫秒 → 年月日 时分）、数据时间跨度、每日采样分布、小时采集节律。
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from .config import schema
from .io import read_all
from .tasks import timestamp

BG = "#0d1117"
PANEL = "#161b22"
GREEN = "#39ff14"
WHITE = "#ffffff"
MUTE = "#c9d1d9"

_DOC_W, _DOC_H = 13.0, 17.0


def _pick_font() -> str:
    from matplotlib.font_manager import fontManager

    avail = {f.name for f in fontManager.ttflist}
    for f in ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "Arial Unicode MS"]:
        if f in avail:
            return f
    return "DejaVu Sans"


def render(out_path: Path, data_dir: Path = None, ts_strategy: str = "zone") -> Path:
    data_dir = Path(data_dir or Path(__file__).resolve().parent.parent)
    out_path = Path(out_path or "results/timestamp_report.png")
    font = _pick_font()
    plt.rcParams["font.sans-serif"] = [font]
    plt.rcParams["axes.unicode_minus"] = False

    raw = read_all(data_dir)
    frames = []
    for name in schema.FACT_TABLES:
        df = timestamp.add_time_columns(raw[name], strategy=ts_strategy)
        df["source"] = name
        frames.append(df)
    all_df = pd.concat(frames, ignore_index=True)
    all_df["dt"] = pd.to_datetime(all_df["dt"])

    tz_note = "Asia/Shanghai (+08:00)" if ts_strategy == "zone" else (
        "本地时区" if ts_strategy == "stdlib" else "UTC(原始)")

    fig = plt.figure(figsize=(_DOC_W, _DOC_H), dpi=150)
    fig.patch.set_facecolor(BG)
    gs = fig.add_gridspec(4, 2, height_ratios=[0.8, 1.6, 1.8, 1.8], hspace=0.55, wspace=0.3)

    ax_head = fig.add_subplot(gs[0, :])
    ax_head.axis("off")
    ax_head.set_facecolor(BG)
    tmin, tmax = all_df["dt"].min(), all_df["dt"].max()
    span_days = (tmax - tmin).days + 1
    ax_head.text(0.01, 0.75, "时间戳解析可视化报告", color=GREEN, fontsize=18, fontweight="bold")
    ax_head.text(0.01, 0.32,
                 f"原始格式：毫秒级大整数  |  解析策略：{ts_strategy}（{tz_note}）",
                 color=MUTE, fontsize=10)
    ax_head.text(0.01, 0.05,
                 f"时间跨度：{tmin:%Y-%m-%d %H:%M}  ~  {tmax:%Y-%m-%d %H:%M}（共 {span_days} 天，"
                 f"{len(all_df):,} 条采样）",
                 color=WHITE, fontsize=10)

    ax_ex = fig.add_subplot(gs[1, 0])
    ax_ex.set_facecolor(PANEL)
    ax_ex.set_title("解析示例（毫秒 → 年月日 时分）", color=WHITE, fontsize=11, loc="left")
    sample = all_df[["ts", "ymd", "hhmm", "source"]].head(8).copy()
    sample["ts"] = sample["ts"].astype("int64")
    tbl = ax_ex.table(
        cellText=sample.values,
        colLabels=["原始毫秒(ts)", "日期(ymd)", "时间(hhmm)", "来源"],
        cellLoc="center", loc="center", bbox=[0, 0, 1, 1],
    )
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(8)
    for (r, c), cell in tbl.get_celld().items():
        cell.set_edgecolor("#30363d")
        cell.set_facecolor(PANEL if r else GREEN)
        cell.get_text().set_color(WHITE if r else BG)
    ax_ex.axis("off")

    ax_formula = fig.add_subplot(gs[1, 1])
    ax_formula.set_facecolor(PANEL)
    ax_formula.set_title("解析规则", color=WHITE, fontsize=11, loc="left")
    ax_formula.axis("off")
    lines = [
        "毫秒 ÷ 1000 = Unix 秒",
        "datetime.fromtimestamp(秒) → 本地时间",
        "",
        "输出字段：",
        "  dt         完整 datetime（含时区）",
        "  ymd        年-月-日",
        "  hhmm       时:分",
        "  hour_bucket 年-月-日 时:00（聚合分桶键）",
    ]
    ax_formula.text(0.05, 0.92, "\n".join(lines), color=MUTE, fontsize=9.5,
                   va="top", family="monospace")

    ax_day = fig.add_subplot(gs[2, :])
    ax_day.set_facecolor(PANEL)
    daily = all_df.groupby("ymd").size()
    daily.index = pd.to_datetime(daily.index)
    ax_day.bar(daily.index, daily.values, width=0.8, color=GREEN, alpha=0.85)
    ax_day.set_title("每日采样数分布", color=WHITE, fontsize=11, loc="left")
    ax_day.tick_params(colors=MUTE)
    ax_day.set_ylabel("采样数", color=MUTE)
    for sp in ["top", "right"]:
        ax_day.spines[sp].set_visible(False)
    ax_day.tick_params(axis="x", rotation=45)
    ax_day.set_ylim(0, daily.values.max() * 1.15)

    ax_hour = fig.add_subplot(gs[3, :])
    ax_hour.set_facecolor(PANEL)
    hourly = all_df.copy()
    hourly["h"] = hourly["dt"].dt.hour
    hc = hourly.groupby("h").size().reindex(range(24), fill_value=0)
    ax_hour.bar(hc.index, hc.values, color="#2ea043", alpha=0.9)
    ax_hour.set_title("小时采集节律（一天内各小时采样数）", color=WHITE, fontsize=11, loc="left")
    ax_hour.set_xticks(range(0, 24, 2))
    ax_hour.set_xlabel("小时 (0-23)", color=MUTE)
    ax_hour.set_ylabel("采样数", color=MUTE)
    ax_hour.tick_params(colors=MUTE)
    for sp in ["top", "right"]:
        ax_hour.spines[sp].set_visible(False)
    ax_hour.set_ylim(0, hc.values.max() * 1.15)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, facecolor=BG, bbox_inches="tight")
    plt.close(fig)
    return out_path

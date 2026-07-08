"""任务2 / 任务3 文字报告（Markdown），零外部依赖。

任务2：时间戳解析文字报告
任务3：按小时汇总指标文字报告
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .config import schema
from .io import read_all
from .tasks import hourly, timestamp


def _md_table(df: pd.DataFrame, cols=None, max_rows=None) -> str:
    df = df if cols is None else df[cols]
    if max_rows is not None and len(df) > max_rows:
        df = df.head(max_rows)
    headers = list(df.columns)
    widths = [max(len(str(h)), *(len(str(v)) for v in df[h])) for h in headers]
    line = "| " + " | ".join(str(h).ljust(widths[i]) for i, h in enumerate(headers)) + " |"
    sep = "| " + " | ".join("-" * widths[i] for i in range(len(headers))) + " |"
    body = "\n".join(
        "| " + " | ".join(str(r[c]).ljust(widths[i]) for i, c in enumerate(headers)) + " |"
        for _, r in df.iterrows()
    )
    return f"{line}\n{sep}\n{body}"


def build_timestamp_report(data_dir: Path = None, ts_strategy: str = "zone") -> str:
    data_dir = Path(data_dir or Path(__file__).resolve().parent.parent)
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
    tmin, tmax = all_df["dt"].min(), all_df["dt"].max()
    span = (tmax - tmin).days + 1

    sample = all_df[["ts", "ymd", "hhmm", "source"]].head(10).copy()
    sample["ts"] = sample["ts"].astype("int64")

    daily = all_df.groupby("ymd").size().reset_index(name="采样数")
    hourly = all_df.copy()
    hourly["h"] = hourly["dt"].dt.hour
    hc = hourly.groupby("h").size().reindex(range(24), fill_value=0).reset_index(name="采样数")
    hc.columns = ["小时", "采样数"]

    out = []
    out.append("# 任务2 · 时间戳解析文字报告\n")
    out.append(f"- 原始格式：毫秒级大整数时间戳（`ts` 列）")
    out.append(f"- 解析策略：`{ts_strategy}`（{tz_note}）")
    out.append(f"- 时间跨度：{tmin:%Y-%m-%d %H:%M} ~ {tmax:%Y-%m-%d %H:%M}（共 {span} 天）")
    out.append(f"- 总采样数：{len(all_df):,}\n")
    out.append("## 1. 解析示例（毫秒 → 年月日 时分）\n")
    out.append(_md_table(sample, max_rows=10))
    out.append("\n## 2. 每日采样数分布\n")
    out.append(_md_table(daily))
    out.append("\n## 3. 小时采集节律（一天内各小时采样数）\n")
    out.append(_md_table(hc))
    out.append("\n## 4. 解析说明\n")
    out.append("毫秒 ÷ 1000 = Unix 秒；`datetime.fromtimestamp(秒)` 得到本地时间。")
    out.append("输出字段：`dt`(完整 datetime，含时区)、`ymd`(年-月-日)、`hhmm`(时:分)、"
               "`hour_bucket`(年-月-日 时:00，作为任务3 按小时聚合的分桶键)。")
    return "\n".join(out)


def build_hourly_report(data_dir: Path = None, agg_strategy: str = "groupby",
                        group_keys=None) -> str:
    data_dir = Path(data_dir or Path(__file__).resolve().parent.parent)
    raw = read_all(data_dir)
    parts = []
    for name in schema.FACT_TABLES:
        df = hourly.aggregate_hourly(raw[name], strategy=agg_strategy, group_keys=group_keys)
        df["source"] = name
        parts.append(df)
    all_df = pd.concat(parts, ignore_index=True)
    all_df["hour_bucket"] = pd.to_datetime(all_df["hour_bucket"])

    gk = group_keys or ["hostid", "mod"]
    tmin, tmax = all_df["hour_bucket"].min(), all_df["hour_bucket"].max()
    n_buckets = all_df["hour_bucket"].nunique()

    overview = (all_df.groupby("source")
                .agg(行数=("avg", "size"), avg均值=("avg", "mean"),
                     max峰值=("max", "max"), 总采样数=("samples", "sum"))
                .reset_index())

    top = (all_df.groupby(["source", "mod"])["avg"].mean()
           .sort_values(ascending=False).head(12).reset_index(name="avg均值"))

    detail = all_df[["source"] + gk + ["hour_bucket", "avg", "max", "samples"]].copy()
    detail["hour_bucket"] = detail["hour_bucket"].dt.strftime("%Y-%m-%d %H:00")

    out = []
    out.append("# 任务3 · 按小时汇总指标文字报告\n")
    out.append(f"- 聚合策略：`{agg_strategy}`")
    out.append(f"- 分组维度：`{', '.join(gk)}`")
    out.append(f"- 时间跨度：{tmin:%Y-%m-%d %H:00} ~ {tmax:%Y-%m-%d %H:00}（{n_buckets} 个小时桶）")
    out.append(f"- 汇总行数：{len(all_df):,}\n")
    out.append("## 1. 整体概览（按来源）\n")
    out.append(_md_table(overview))
    out.append("\n## 2. Top 12 指标（按平均值的均值）\n")
    out.append(_md_table(top))
    out.append("\n## 3. 每小时汇总明细（前 30 行）\n")
    out.append(_md_table(detail, max_rows=30))
    out.append(f"\n> 共 {len(detail):,} 行，此处仅展示前 30 行；完整数据见 "
               f"`results/hourly_disk_tsar.csv` 与 `results/hourly_pref_tsar.csv`。")
    return "\n".join(out)


def render(out_dir: Path, data_dir: Path = None, ts_strategy: str = "zone",
           agg_strategy: str = "groupby", group_keys=None) -> tuple:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    ts_path = out_dir / "timestamp_report.md"
    h_path = out_dir / "hourly_report.md"
    ts_path.write_text(build_timestamp_report(data_dir, ts_strategy), encoding="utf-8")
    h_path.write_text(build_hourly_report(data_dir, agg_strategy, group_keys), encoding="utf-8")
    return ts_path, h_path

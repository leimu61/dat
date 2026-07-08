"""任务3：按小时汇总指标。

对每个事实表做：一小时一小时的 平均值 / 最大值 / 分钟级采样数。

三种策略：
- resample : DatetimeIndex.resample('h')，语义最清晰
- groupby  : 先生成 hour_bucket 列再 groupby，可控性最强
- pure     : 纯 Python dict 聚合，零 pandas 依赖（演示替代实现）
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Dict, List

import pandas as pd

from .timestamp import make_parser

DEFAULT_GROUP_KEYS = ["hostid", "mod"]


class HourlyAggregator(ABC):
    @abstractmethod
    def aggregate(self, df: pd.DataFrame, group_keys: List[str]) -> pd.DataFrame:
        ...

    def _metrics(self, g) -> Dict[str, float]:
        v = g["value"]
        return {"avg": v.mean(), "max": v.max(), "samples": int(v.count())}


class ResampleAggregator(HourlyAggregator):
    def aggregate(self, df, group_keys=None) -> pd.DataFrame:
        group_keys = group_keys or DEFAULT_GROUP_KEYS
        tmp = df.copy()
        tmp["dt"] = pd.to_datetime(tmp["ts"], unit="ms")
        tmp = tmp.set_index("dt")
        rows = []
        for keys, g in tmp.groupby(group_keys):
            if not isinstance(keys, tuple):
                keys = (keys,)
            res = g["value"].resample("h")
            for bucket, series in res:
                rows.append(
                    dict(
                        zip(group_keys, keys),
                        hour_bucket=bucket.strftime("%Y-%m-%d %H:00"),
                        avg=series.mean(),
                        max=series.max(),
                        samples=int(series.count()),
                    )
                )
        return pd.DataFrame(rows)


class GroupbyAggregator(HourlyAggregator):
    def aggregate(self, df, group_keys=None) -> pd.DataFrame:
        group_keys = group_keys or DEFAULT_GROUP_KEYS
        tmp = df.copy()
        tmp["dt"] = pd.to_datetime(tmp["ts"], unit="ms")
        tmp["hour_bucket"] = tmp["dt"].dt.strftime("%Y-%m-%d %H:00")
        return tmp.groupby(group_keys + ["hour_bucket"], as_index=False).agg(
            avg=("value", "mean"), max=("value", "max"), samples=("value", "count")
        )


class PurePythonAggregator(HourlyAggregator):
    def aggregate(self, df, group_keys=None) -> pd.DataFrame:
        group_keys = group_keys or DEFAULT_GROUP_KEYS
        parser = make_parser("pandas")
        buckets: Dict[tuple, List[float]] = {}
        order: List[tuple] = []
        for _, row in df.iterrows():
            dt = parser.to_datetime(row["ts"])
            hb = dt.strftime("%Y-%m-%d %H:00")
            key = tuple(row[k] for k in group_keys) + (hb,)
            if key not in buckets:
                buckets[key] = []
                order.append(key)
            buckets[key].append(float(row["value"]))
        rows = []
        for key in order:
            vals = buckets[key]
            base = dict(zip(group_keys, key[:-1]))
            base["hour_bucket"] = key[-1]
            base["avg"] = sum(vals) / len(vals)
            base["max"] = max(vals)
            base["samples"] = len(vals)
            rows.append(base)
        return pd.DataFrame(rows)


_AGGREGATORS = {
    "resample": ResampleAggregator,
    "groupby": GroupbyAggregator,
    "pure": PurePythonAggregator,
}


def aggregate_hourly(df: pd.DataFrame, strategy: str = "groupby", group_keys=None) -> pd.DataFrame:
    return _AGGREGATORS[strategy]().aggregate(df, group_keys)

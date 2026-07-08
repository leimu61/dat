"""任务2：时间戳解析。

把毫秒大整数变成 年月日 时分（以及完整 datetime）。

三种策略：
- stdlib  : 纯标准库 datetime，零依赖
- pandas  : pd.to_datetime(unit='ms')，向量化最快
- zone    : 时区感知（默认 Asia/Shanghai），避免 UTC 偏差
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Union

import pandas as pd

MsScalar = Union[int, float]
DEFAULT_TZ = "Asia/Shanghai"


class TimestampParser(ABC):
    @abstractmethod
    def to_datetime(self, ms): ...

    def to_label(self, ms) -> str:
        dt = self.to_datetime(ms)
        return dt.strftime("%Y-%m-%d %H:%M")

    def to_components(self, ms) -> dict:
        dt = self.to_datetime(ms)
        return {
            "year": dt.year,
            "month": dt.month,
            "day": dt.day,
            "hour": dt.hour,
            "minute": dt.minute,
        }


class StdlibParser(TimestampParser):
    from datetime import datetime, timezone

    def to_datetime(self, ms):
        return self.datetime.fromtimestamp(ms / 1000)


class PandasParser(TimestampParser):
    def to_datetime(self, ms):
        return pd.to_datetime(ms, unit="ms")


class ZoneAwareParser(TimestampParser):
    def __init__(self, tz: str = DEFAULT_TZ):
        self.tz = tz

    def to_datetime(self, ms):
        return pd.to_datetime(ms, unit="ms", utc=True).tz_convert(self.tz).to_pydatetime()


_PARSERS = {
    "stdlib": StdlibParser,
    "pandas": PandasParser,
    "zone": ZoneAwareParser,
}


def make_parser(strategy: str = "zone", **kwargs) -> TimestampParser:
    return _PARSERS[strategy](**kwargs)


def parse_column(series: pd.Series, strategy: str = "zone") -> pd.Series:
    parser = make_parser(strategy)
    return series.apply(parser.to_datetime)


def add_time_columns(df: pd.DataFrame, ts_col: str = "ts", strategy: str = "zone") -> pd.DataFrame:
    parser = make_parser(strategy)
    out = df.copy()
    out["dt"] = parse_column(out[ts_col], strategy)
    out["ymd"] = out["dt"].apply(lambda d: d.strftime("%Y-%m-%d"))
    out["hhmm"] = out["dt"].apply(lambda d: d.strftime("%H:%M"))
    out["hour_bucket"] = out["dt"].apply(lambda d: d.strftime("%Y-%m-%d %H:00"))
    return out

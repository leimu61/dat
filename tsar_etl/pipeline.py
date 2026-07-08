"""三件事的编排层：读取 -> ER -> 时间戳解析 -> 小时汇总。"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

import pandas as pd

from . import tasks
from .config import schema
from .io import read_all
from .model.tables import Dataset


@dataclass
class PipelineResult:
    er_diagram: str
    parsed_samples: Dict[str, pd.DataFrame]
    hourly: Dict[str, pd.DataFrame]


def run(
    data_dir: Path,
    er_strategy: str = "mermaid",
    ts_strategy: str = "zone",
    agg_strategy: str = "groupby",
    group_keys: List[str] = None,
) -> PipelineResult:
    raw = read_all(Path(data_dir))
    dataset = Dataset(
        host_detail=raw["host_detail"],
        mod_detail=raw["mod_detail"],
        disk_tsar=raw["disk_tsar"],
        pref_tsar=raw["pref_tsar"],
    )

    er = tasks.er_diagram.render_er(er_strategy)

    parsed: Dict[str, pd.DataFrame] = {}
    for name in schema.FACT_TABLES:
        parsed[name] = tasks.timestamp.add_time_columns(dataset.facts()[name], strategy=ts_strategy)

    hourly: Dict[str, pd.DataFrame] = {}
    for name in schema.FACT_TABLES:
        hourly[name] = tasks.hourly.aggregate_hourly(
            dataset.facts()[name], strategy=agg_strategy, group_keys=group_keys
        )

    return PipelineResult(er_diagram=er, parsed_samples=parsed, hourly=hourly)

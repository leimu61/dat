"""表结构与关联关系的单一事实来源（配置驱动）。

新增表/指标只需改这里，引擎零改动。
"""

from dataclasses import dataclass, field
from typing import List


@dataclass(frozen=True)
class Column:
    name: str
    dtype: str
    pk: bool = False
    description: str = ""


@dataclass(frozen=True)
class Relationship:
    name: str
    from_table: str
    from_columns: List[str]
    to_table: str
    to_columns: List[str]
    cardinality: str
    description: str = ""


@dataclass(frozen=True)
class TableDef:
    name: str
    file: str
    role: str
    columns: List[Column] = field(default_factory=list)
    primary_key: List[str] = field(default_factory=list)


TABLES: List[TableDef] = [
    TableDef(
        name="host_detail",
        file="host_detail.dat",
        role="主机维度表（主表）",
        primary_key=["hostid"],
        columns=[
            Column("hostid", "string", pk=True, description="主机ID"),
            Column("hostname", "string", description="主机名/FQDN"),
            Column("owner", "string", description="负责人"),
            Column("model", "string", description="机型"),
            Column("location1", "string", description="一级位置/机房"),
            Column("location2", "string", description="二级位置/机柜"),
        ],
    ),
    TableDef(
        name="mod_detail",
        file="mod_detail.dat",
        role="指标字典表（主表）",
        primary_key=["mod"],
        columns=[
            Column("mod", "string", pk=True, description="指标代码"),
            Column("type", "string", description="指标大类"),
            Column("desc", "string", description="指标中文描述"),
            Column("unit", "string", description="单位"),
            Column("tag", "string", description="聚合标签"),
        ],
    ),
    TableDef(
        name="disk_tsar",
        file="disk_tsar.dat",
        role="磁盘时序（事实表）",
        columns=[
            Column("ts", "int64", description="毫秒时间戳"),
            Column("hostid", "string", description="主机ID(外键)"),
            Column("type", "string", description="指标大类"),
            Column("mod", "string", description="指标代码(外键)"),
            Column("value", "float64", description="采样值"),
            Column("tag", "string", description="聚合标签"),
        ],
    ),
    TableDef(
        name="pref_tsar",
        file="pref_tsar.dat",
        role="性能时序（事实表）",
        columns=[
            Column("ts", "int64", description="毫秒时间戳"),
            Column("hostid", "string", description="主机ID(外键)"),
            Column("type", "string", description="指标大类"),
            Column("mod", "string", description="指标代码(外键)"),
            Column("value", "float64", description="采样值"),
            Column("tag", "string", description="聚合标签"),
        ],
    ),
]

RELATIONSHIPS: List[Relationship] = [
    Relationship(
        name="host_disk",
        from_table="disk_tsar",
        from_columns=["hostid"],
        to_table="host_detail",
        to_columns=["hostid"],
        cardinality="N:1",
        description="一台主机有多条磁盘采样",
    ),
    Relationship(
        name="host_pref",
        from_table="pref_tsar",
        from_columns=["hostid"],
        to_table="host_detail",
        to_columns=["hostid"],
        cardinality="N:1",
        description="一台主机有多条性能采样",
    ),
    Relationship(
        name="mod_disk",
        from_table="disk_tsar",
        from_columns=["mod", "type", "tag"],
        to_table="mod_detail",
        to_columns=["mod", "type", "tag"],
        cardinality="N:1",
        description="一个指标代码对应一条字典定义",
    ),
    Relationship(
        name="mod_pref",
        from_table="pref_tsar",
        from_columns=["mod", "type", "tag"],
        to_table="mod_detail",
        to_columns=["mod", "type", "tag"],
        cardinality="N:1",
        description="一个指标代码对应一条字典定义",
    ),
]

FACT_TABLES = ["disk_tsar", "pref_tsar"]
DIMENSION_TABLES = ["host_detail", "mod_detail"]


def get_table(name: str) -> TableDef:
    for t in TABLES:
        if t.name == name:
            return t
    raise KeyError(f"unknown table: {name}")

"""数据读取层：把 .dat（TSV）安全加载为 DataFrame。

编码回退顺序：utf-8 -> gbk -> gb18030，避免中文乱码。
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List

import pandas as pd

from ..config import schema

_ENCODING_FALLBACK = ["utf-8", "gbk", "gb18030"]


def _detect_encoding(path: Path) -> str:
    raw = path.read_bytes()
    for enc in _ENCODING_FALLBACK:
        try:
            raw.decode(enc)
            return enc
        except UnicodeDecodeError:
            continue
    return "utf-8"


def read_table(table: schema.TableDef, data_dir: Path) -> pd.DataFrame:
    path = data_dir / table.file
    enc = _detect_encoding(path)
    df = pd.read_csv(
        path,
        sep="\t",
        encoding=enc,
        dtype={c.name: c.dtype for c in table.columns if c.dtype.startswith(("string", "int", "float"))},
        keep_default_na=True,
    )
    return df


def read_all(data_dir: Path) -> Dict[str, pd.DataFrame]:
    return {t.name: read_table(t, data_dir) for t in schema.TABLES}


def list_files(data_dir: Path) -> List[Path]:
    return [data_dir / t.file for t in schema.TABLES]

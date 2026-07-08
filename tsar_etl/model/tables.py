"""4 张表的领域模型（轻量封装，便于类型提示与后续扩展）。"""

from dataclasses import dataclass
from typing import Dict

import pandas as pd


@dataclass
class Dataset:
    host_detail: pd.DataFrame
    mod_detail: pd.DataFrame
    disk_tsar: pd.DataFrame
    pref_tsar: pd.DataFrame

    def facts(self) -> Dict[str, pd.DataFrame]:
        return {"disk_tsar": self.disk_tsar, "pref_tsar": self.pref_tsar}

    def dimensions(self) -> Dict[str, pd.DataFrame]:
        return {"host_detail": self.host_detail, "mod_detail": self.mod_detail}

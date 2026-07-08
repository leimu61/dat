"""数据库 ER 实体关系图渲染器（零外部依赖，仅 matplotlib）。

规格：
- 暗黑背景，4 张表 2x2 排布（左上 HOST_DETAIL，右上 MOD_DETAIL，
  左下 DISK_TSAR，右下 PREF_TSAR）。
- 每张表：亮绿色细边框矩形卡片，深灰底，白字；无深色实心表头。
- 表内每行 4 列：字段类型、字段名、PK/FK 标识、中文字段释义。
- 连接线用乌鸦脚(Crow's Foot)基数符号，连线中部标注中文业务关系文案。
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

_CJK_FONTS = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "Arial Unicode MS"]
BG = "#0d1117"
CARD_BG = "#161b22"
GREEN = "#39ff14"
GREEN_SOFT = "#2ea043"
WHITE = "#ffffff"
MUTE = "#c9d1d9"

TW = 9.5
HEADER_H = 0.6
ROW_H = 0.42
GX = 2.6
GY = 3.4
PAD = 0.3
OX, OY = 1.0, 1.0

CARD_H = HEADER_H + 6 * ROW_H + PAD


def _pick_font() -> str:
    from matplotlib.font_manager import fontManager

    avail = {f.name for f in fontManager.ttflist}
    for f in _CJK_FONTS:
        if f in avail:
            return f
    return "DejaVu Sans"


ER_SPEC = {
    "HOST_DETAIL": {
        "pos": (OX, OY),
        "rows": [
            ("varchar(32)", "hostid", "PK", "主机ID"),
            ("varchar(128)", "hostname", "", ""),
            ("varchar(64)", "owner", "", ""),
            ("varchar(64)", "model", "", ""),
            ("varchar(32)", "location1", "", ""),
            ("varchar(32)", "location2", "", ""),
        ],
    },
    "MOD_DETAIL": {
        "pos": (OX + TW + GX, OY),
        "rows": [
            ("varchar(64)", "mod", "PK", "指标代码"),
            ("varchar(16)", "type", "", ""),
            ("varchar(128)", "desc", "", ""),
            ("varchar(32)", "unit", "", ""),
            ("varchar(64)", "tag", "", ""),
        ],
    },
    "DISK_TSAR": {
        "pos": (OX, OY + CARD_H + GY),
        "rows": [
            ("bigint", "ts", "", "毫秒时间戳"),
            ("varchar(32)", "hostid", "FK", "FK关联HOST_DETAIL.hostid"),
            ("varchar(16)", "type", "", "（备注固定为disk）"),
            ("varchar(64)", "mod", "FK", "FK关联MOD_DETAIL.mod"),
            ("varchar(64)", "value", "", ""),
            ("varchar(64)", "tag", "", ""),
        ],
    },
    "PREF_TSAR": {
        "pos": (OX + TW + GX, OY + CARD_H + GY),
        "rows": [
            ("bigint", "ts", "", "毫秒时间戳"),
            ("varchar(32)", "hostid", "FK", "FK关联HOST_DETAIL.hostid"),
            ("varchar(16)", "type", "", "（备注固定为pref）"),
            ("varchar(64)", "mod", "FK", "FK关联MOD_DETAIL.mod"),
            ("varchar(64)", "value", "", ""),
            ("varchar(64)", "tag", "", ""),
        ],
    },
}

REL_SPECS = [
    ("HOST_DETAIL", "DISK_TSAR", "1主机→N磁盘采集（5分钟/次）"),
    ("MOD_DETAIL", "DISK_TSAR", "1指标→N次出现在磁盘采集"),
    ("HOST_DETAIL", "PREF_TSAR", "1主机→N性能采集（1小时/次）"),
    ("MOD_DETAIL", "PREF_TSAR", "1指标→N次出现在性能采集"),
]


def _draw_cardinality(ax, anchor, outward, kind):
    out = np.array(outward, dtype=float)
    out = out / np.linalg.norm(out)
    perp = np.array([-out[1], out[0]])
    s = 0.24
    if kind == "one":
        a = anchor + perp * s
        b = anchor - perp * s
        ax.plot([a[0], b[0]], [a[1], b[1]], color=GREEN, lw=2.2, zorder=4)
    else:
        L = 0.4
        inner = anchor - out * L
        ax.plot([inner[0], anchor[0]], [inner[1], anchor[1]], color=GREEN, lw=2.0, zorder=4)
        ax.plot([inner[0], anchor[0] + perp[0] * s], [inner[1], anchor[1] + perp[1] * s],
                color=GREEN, lw=2.0, zorder=4)
        ax.plot([inner[0], anchor[0] - perp[0] * s], [inner[1], anchor[1] - perp[1] * s],
                color=GREEN, lw=2.0, zorder=4)


def _card_box(name):
    x0, y0 = ER_SPEC[name]["pos"]
    return x0, y0, TW, CARD_H


def _card_center(name):
    x0, y0, w, h = _card_box(name)
    return np.array([x0 + w / 2, y0 + h / 2])


def render(er_text=None, out_path: Path = None) -> Path:
    out_path = Path(out_path or "results/er.png")
    font = _pick_font()
    plt.rcParams["font.sans-serif"] = [font]
    plt.rcParams["axes.unicode_minus"] = False

    fig_w = 2 * TW + GX + 2 * OX
    fig_h = 2 * CARD_H + GY + 2 * OY

    fig, ax = plt.subplots(figsize=(fig_w, fig_h), dpi=170)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    ax.set_xlim(0, fig_w)
    ax.set_ylim(0, fig_h)
    ax.invert_yaxis()
    ax.axis("off")

    # 关系连线（先画，置于卡片之下）
    y_gap1 = OY + CARD_H + GY * 0.32
    y_gap2 = OY + CARD_H + GY * 0.68
    routes = {
        ("HOST_DETAIL", "DISK_TSAR"): [
            (OX + TW / 2, OY + CARD_H), (OX + TW / 2, OY + CARD_H + GY)],
        ("MOD_DETAIL", "PREF_TSAR"): [
            (OX + TW + GX + TW / 2, OY + CARD_H), (OX + TW + GX + TW / 2, OY + CARD_H + GY)],
        ("HOST_DETAIL", "PREF_TSAR"): [
            (OX + TW / 2, OY + CARD_H), (OX + TW / 2, y_gap1),
            (OX + TW + GX, y_gap1), (OX + TW + GX, OY + CARD_H + GY + CARD_H / 2)],
        ("MOD_DETAIL", "DISK_TSAR"): [
            (OX + TW + GX + TW / 2, OY + CARD_H), (OX + TW + GX + TW / 2, y_gap2),
            (OX + TW, y_gap2), (OX + TW, OY + CARD_H + GY + CARD_H / 2)],
    }
    for a, b, label in REL_SPECS:
        pts = routes[(a, b)]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        ax.plot(xs, ys, color=GREEN, lw=1.6, zorder=1)
        ca = np.array(pts[0])
        cb = np.array(pts[-1])
        oa = ca - _card_center(a)
        ob = cb - _card_center(b)
        _draw_cardinality(ax, ca, oa, "one")
        _draw_cardinality(ax, cb, ob, "many")
        midx = (xs[0] + xs[-1]) / 2
        midy = (ys[0] + ys[-1]) / 2
        ax.text(midx, midy, label, fontsize=8.5, color=WHITE, ha="center", va="center",
                zorder=5, bbox=dict(boxstyle="round,pad=0.3", fc=BG, ec=GREEN, lw=0.8))

    # 卡片
    for name, spec in ER_SPEC.items():
        x0, y0 = spec["pos"]
        ax.add_patch(Rectangle((x0, y0), TW, CARD_H, fc=CARD_BG, ec=GREEN,
                               lw=1.6, zorder=2))
        ax.add_patch(Rectangle((x0, y0), TW, HEADER_H, fc="none", ec="none", zorder=2))
        ax.plot([x0, x0 + TW], [y0 + HEADER_H, y0 + HEADER_H], color=GREEN, lw=1.0, zorder=2)
        ax.text(x0 + TW / 2, y0 + HEADER_H / 2, name, color=GREEN, fontsize=12,
                fontweight="bold", ha="center", va="center", zorder=3)

        col_type = x0 + 0.2
        col_name = x0 + 3.0
        col_badge = x0 + 5.0
        col_mean = x0 + 6.2
        for i, (ftype, fname, flag, meaning) in enumerate(spec["rows"]):
            ty = y0 + HEADER_H + i * ROW_H + ROW_H / 2 + 0.05
            ax.text(col_type, ty, ftype, fontsize=8, color=MUTE, ha="left", va="center", zorder=3)
            ax.text(col_name, ty, fname, fontsize=9, color=WHITE, ha="left", va="center", zorder=3)
            if flag == "PK":
                ax.add_patch(Rectangle((col_badge, ty - 0.14), 0.62, 0.28, fc=GREEN, ec="none", zorder=3))
                ax.text(col_badge + 0.31, ty, "PK", color=BG, fontsize=7, fontweight="bold",
                        ha="center", va="center", zorder=4)
            elif flag == "FK":
                ax.add_patch(Rectangle((col_badge, ty - 0.14), 0.62, 0.28, fill=False, ec=GREEN, lw=1.2, zorder=3))
                ax.text(col_badge + 0.31, ty, "FK", color=GREEN, fontsize=7, fontweight="bold",
                        ha="center", va="center", zorder=4)
            if meaning:
                ax.text(col_mean, ty, meaning, fontsize=8, color=MUTE, ha="left", va="center", zorder=3)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, facecolor=BG, bbox_inches="tight")
    plt.close(fig)
    return out_path

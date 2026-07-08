"""命令行入口：演示/验证三件事的可运行入口。"""

from __future__ import annotations

import argparse
from pathlib import Path

from . import pipeline


def _default_data_dir() -> Path:
    return Path(__file__).resolve().parent.parent


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Tsar 四表：ER / 时间戳解析 / 小时汇总")
    p.add_argument("--data-dir", type=Path, default=_default_data_dir(), help=".dat 文件目录")
    p.add_argument("--er", choices=["mermaid", "graphviz", "dbml"], default="mermaid")
    p.add_argument("--ts", choices=["stdlib", "pandas", "zone"], default="zone")
    p.add_argument("--agg", choices=["resample", "groupby", "pure"], default="groupby")
    p.add_argument("--group-keys", nargs="+", default=["hostid", "mod"])
    p.add_argument("--out", type=Path, default=None, help="结果输出目录")
    p.add_argument("--png", action="store_true", help="把 ER 图渲染为 results/er.png")
    p.add_argument("--ts-doc", action="store_true", help="生成时间戳解析可视化文档 results/timestamp_report.png")
    p.add_argument("--hourly-doc", action="store_true", help="生成按小时汇总可视化文档 results/hourly_report.png")
    p.add_argument("--txt", action="store_true", help="生成任务2/3 文字报告（Markdown）")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    result = pipeline.run(
        data_dir=args.data_dir,
        er_strategy=args.er,
        ts_strategy=args.ts,
        agg_strategy=args.agg,
        group_keys=args.group_keys,
    )

    print("=" * 60)
    print("1) ER 关系图")
    print("=" * 60)
    print(result.er_diagram)

    print("\n" + "=" * 60)
    print("2) 时间戳解析示例（每条事实表前 3 行）")
    print("=" * 60)
    for name, df in result.parsed_samples.items():
        print(f"\n--- {name} ---")
        print(df[["ts", "dt", "ymd", "hhmm", "hour_bucket"]].head(3).to_string(index=False))

    print("\n" + "=" * 60)
    print("3) 按小时汇总示例（每条事实表前 5 行）")
    print("=" * 60)
    for name, df in result.hourly.items():
        print(f"\n--- {name} ---")
        print(df.head(5).to_string(index=False))

    out_dir = args.out or (Path.cwd() / "results")
    if args.png or args.ts_doc or args.hourly_doc or args.txt or args.out:
        out_dir.mkdir(parents=True, exist_ok=True)
        if args.png or args.out:
            (out_dir / "er.txt").write_text(result.er_diagram, encoding="utf-8")
            from .render_er_image import render

            png = render(out_path=out_dir / "er.png")
            print(f"\nER 图已渲染: {png}")
        if args.ts_doc or args.out:
            from .render_timestamp_doc import render as render_ts

            ts_doc = render_ts(out_dir / "timestamp_report.png", data_dir=args.data_dir, ts_strategy=args.ts)
            print(f"时间戳解析文档已渲染: {ts_doc}")
        if args.hourly_doc or args.out:
            from .render_hourly_doc import render as render_hourly

            h_doc = render_hourly(out_dir / "hourly_report.png", data_dir=args.data_dir,
                                  agg_strategy=args.agg, group_keys=args.group_keys)
            print(f"按小时汇总文档已渲染: {h_doc}")
        if args.txt or args.out:
            from .render_text_report import render as render_text

            ts_p, h_p = render_text(out_dir, data_dir=args.data_dir,
                                    ts_strategy=args.ts, agg_strategy=args.agg,
                                    group_keys=args.group_keys)
            print(f"文字报告已生成: {ts_p}")
            print(f"文字报告已生成: {h_p}")
        for name, df in result.parsed_samples.items():
            df.to_csv(out_dir / f"parsed_{name}.csv", index=False, encoding="utf-8-sig")
        for name, df in result.hourly.items():
            df.to_csv(out_dir / f"hourly_{name}.csv", index=False, encoding="utf-8-sig")
        print(f"\n结果已写入: {out_dir}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""从论坛抓取结果 CSV 重建本 skill 的索引数据。

默认读取工作区的 forum-scrape 目录，复制最近一次的抓取结果到 data/。

用法:
    python3 refresh.py                       # 自动找最新的两个 CSV
    python3 refresh.py --source <目录>        # 指定来源目录
    python3 refresh.py --all <all.csv> --weapons <weapons.csv>
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DEFAULT_SOURCE = Path(
    r"C:\Users\Administrator\Documents\deepseek-harness\default-workspace\forum-scrape"
)


def newest(folder: Path, pattern: str, exclude: str | None = None) -> Path | None:
    if not folder.exists():
        return None
    cands = [p for p in folder.glob(pattern) if p.is_file()]
    if exclude:
        cands = [p for p in cands if exclude not in p.name]
    return max(cands, key=lambda p: p.stat().st_mtime) if cands else None


def copy(src: Path, name: str) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    dst = DATA_DIR / name
    shutil.copyfile(src, dst)
    print(f"{src.name} -> {dst}  ({dst.stat().st_size / 1024:.0f} KB)")


def main() -> int:
    ap = argparse.ArgumentParser(description="重建军事论坛主题索引")
    ap.add_argument("--source", default=str(DEFAULT_SOURCE), help="抓取结果所在目录")
    ap.add_argument("--all", dest="all_csv", help="指定全量主题 CSV")
    ap.add_argument("--weapons", dest="weapons_csv", help="指定武器主题 CSV")
    args = ap.parse_args()

    if args.all_csv and args.weapons_csv:
        all_csv, weapons_csv = Path(args.all_csv), Path(args.weapons_csv)
    else:
        src = Path(args.source)
        all_csv = newest(src, "top81-f474-*.csv", exclude="weapons")
        weapons_csv = newest(src, "weapons-topics-*.csv")
        if not all_csv or not weapons_csv:
            sys.exit(
                f"在 {src} 没找到抓取结果。\n"
                "先跑论坛抓取脚本（scrape-topics.ps1 / categorize.ps1），或用 --all/--weapons 指定文件。"
            )

    for p in (all_csv, weapons_csv):
        if not p.exists():
            sys.exit(f"文件不存在: {p}")

    copy(all_csv, "topics-all.csv")
    copy(weapons_csv, "topics-weapons.csv")
    print("\n索引已更新。用 query.py --stats 查看分布。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

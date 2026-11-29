#!/usr/bin/env python3
"""检索鼎盛论坛军事装备主题索引。

用法:
    python3 query.py "DF-61"                   # 关键词搜索
    python3 query.py --category 军舰 --limit 20
    python3 query.py "导弹" --since 2026-06 --min-replies 20
    python3 query.py --stats                   # 只看统计

输出为紧凑表格，每条带 tid 与可访问 URL，便于后续抓正文。
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

try:  # Windows 控制台默认 GBK，强制 UTF-8 避免中文乱码
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
FORUM = "http://www.top81cn.cn"
CATEGORIES = ("飞行器", "导弹", "坦克装甲车", "军舰")


def load(name: str) -> list[dict]:
    path = DATA_DIR / name
    if not path.exists():
        sys.exit(f"索引文件不存在: {path}\n先运行 refresh.py 重建索引。")
    with path.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        try:
            r["replies"] = int(r.get("replies") or 0)
        except ValueError:
            r["replies"] = 0
        r["categories"] = r.get("categories") or ""
        r["url"] = f"{FORUM}/forum.php?mod=viewthread&tid={r.get('tid','')}"
    return rows


def month_key(s: str) -> str:
    """把 2026-11-27 或 2026-11-27 09:09 归一成 2026-11。"""
    m = re.match(r"(\d{4})-(\d{1,2})", s or "")
    return f"{m.group(1)}-{int(m.group(2)):02d}" if m else ""


def date_key(s: str) -> str:
    m = re.match(r"(\d{4})-(\d{1,2})-(\d{1,2})", s or "")
    return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}" if m else ""


def main() -> int:
    ap = argparse.ArgumentParser(description="检索军事装备主题索引")
    ap.add_argument("keywords", nargs="*", help="关键词，多个为 AND 关系，支持正则")
    ap.add_argument("--category", choices=CATEGORIES, help="按武器类别过滤")
    ap.add_argument("--since", help="起始月份或日期，如 2026-06 或 2026-06-01")
    ap.add_argument("--until", help="截止月份或日期")
    ap.add_argument("--min-replies", type=int, default=0, help="最少回复数")
    ap.add_argument("--limit", type=int, default=15, help="最多返回条数（默认 15）")
    ap.add_argument("--sort", choices=("replies", "date", "title"), default="replies")
    ap.add_argument("--all", action="store_true", help="检索全部主题，而不只是武器相关")
    ap.add_argument("--json", action="store_true", help="输出 JSON 而非表格")
    ap.add_argument("--stats", action="store_true", help="只输出索引统计")
    args = ap.parse_args()

    rows = load("topics-all.csv" if args.all else "topics-weapons.csv")

    if args.stats:
        by_cat: dict[str, int] = {}
        for r in rows:
            for c in filter(None, r["categories"].split(";")):
                by_cat[c] = by_cat.get(c, 0) + 1
        months: dict[str, int] = {}
        for r in rows:
            months[month_key(r.get("lastpost", ""))] = months.get(month_key(r.get("lastpost", "")), 0) + 1
        out = {
            "scope": "all" if args.all else "weapons",
            "count": len(rows),
            "by_category": dict(sorted(by_cat.items(), key=lambda kv: -kv[1])),
            "by_month": dict(sorted(months.items())),
        }
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0

    if args.keywords:
        try:
            patterns = [re.compile(k, re.IGNORECASE) for k in args.keywords]
        except re.error as exc:
            sys.exit(f"关键词不是合法正则: {exc}")
    else:
        patterns = []

    hit = []
    for r in rows:
        if args.category and args.category not in r["categories"]:
            continue
        if r["replies"] < args.min_replies:
            continue
        d = date_key(r.get("lastpost", ""))
        if args.since:
            if (args.since.count("-") == 1 and month_key(d) < args.since) or (
                args.since.count("-") == 2 and d < args.since
            ):
                continue
        if args.until:
            if (args.until.count("-") == 1 and month_key(d) > args.until) or (
                args.until.count("-") == 2 and d > args.until
            ):
                continue
        if any(not p.search(r["title"]) for p in patterns):
            continue
        hit.append(r)

    if args.sort == "replies":
        hit.sort(key=lambda r: (-r["replies"], r.get("lastpost", "")))
    elif args.sort == "date":
        hit.sort(key=lambda r: r.get("lastpost", ""), reverse=True)
    else:
        hit.sort(key=lambda r: r["title"])

    total = len(hit)
    shown = hit[: args.limit]

    if args.json:
        print(json.dumps({"total": total, "items": shown}, ensure_ascii=False, indent=2))
        return 0

    print(f"命中 {total} 条，显示前 {len(shown)} 条（排序: {args.sort}）\n")
    for i, r in enumerate(shown, 1):
        cats = r["categories"].replace(";", "/") or "-"
        print(f"{i:>2}. [{cats}] {r['title']}")
        print(f"    {r.get('lastpost','')} · {r['replies']} 回复 · {r.get('author','')} · tid={r['tid']}")
        print(f"    {r['url']}")
    if total > len(shown):
        print(f"\n还有 {total - len(shown)} 条未显示，用 --limit 调整。")
    print("\n提示：这是标题索引，正文需另行抓取；内容为公开论坛讨论，未经核实。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

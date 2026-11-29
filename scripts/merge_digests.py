#!/usr/bin/env python3
"""把逐批产出的摘要合并成按类别组织的知识库文档。

输入：work/digests.jsonl（每行一条摘要记录）
输出：digests/by-category.md、digests/by-equipment.md、digests/timeline.md

摘要记录字段：
    tid, title, date, category, replies, url,
    equipment(list), summary(str), confidence(A-E), note(str, 可选)

用法:
    python3 merge_digests.py
    python3 merge_digests.py --check     # 只做完整性检查，不写文件
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

SKILL = Path(__file__).resolve().parent.parent
WORK = SKILL / "work"
OUT = SKILL / "digests"
CATS = ("飞行器", "导弹", "坦克装甲车", "军舰")
CONF_LABEL = {
    "A": "官方转述",
    "B": "可交叉验证",
    "C": "单一来源",
    "D": "明显推测",
    "E": "情绪/立场",
}


def load_digests(path: Path) -> list[dict]:
    rows: list[dict] = []
    seen: dict[str, int] = {}
    with path.open(encoding="utf-8") as fh:
        for i, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except Exception as exc:
                print(f"  第 {i} 行不是合法 JSON：{exc}")
                continue
            tid = str(rec.get("tid", "")).strip()
            if not tid:
                continue
            if tid in seen:
                rows[seen[tid]] = rec  # 后写覆盖先写
            else:
                seen[tid] = len(rows)
                rows.append(rec)
    return rows


def month(date: str) -> str:
    m = re.match(r"(\d{4})-(\d{1,2})", date or "")
    return f"{m.group(1)}-{int(m.group(2)):02d}" if m else "未知"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(WORK / "digests.jsonl"))
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--expect", type=int, default=0, help="期望条数，用于完整性检查")
    args = ap.parse_args()

    src = Path(args.src)
    if not src.exists():
        sys.exit(f"摘要文件不存在：{src}")
    if src.is_dir():
        parts = sorted(src.glob("*.jsonl"))
        if not parts:
            sys.exit(f"目录里没有 *.jsonl 分片：{src}")
        rows = []
        seen_ids = set()
        for p in parts:
            for r in load_digests(p):
                if str(r.get("tid")) not in seen_ids:
                    seen_ids.add(str(r.get("tid")))
                    rows.append(r)
        print(f"读取 {len(parts)} 个分片")
    else:
        rows = load_digests(src)

    by_cat: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        cats = r.get("categories") or ([r["category"]] if r.get("category") else [])
        if isinstance(cats, str):
            cats = [c for c in cats.split(";") if c]
        for c in cats or ["未分类"]:
            by_cat[c].append(r)

    conf = Counter((r.get("confidence") or "?").upper() for r in rows)
    equip = Counter(e for r in rows for e in (r.get("equipment") or []))

    print(f"摘要 {len(rows)} 条")
    for c in CATS:
        print(f"  {c:<8} {len(by_cat.get(c, [])):>4} 条")
    print("  可信度分布：" + "，".join(f"{k} {v}" for k, v in sorted(conf.items())))
    print(f"  装备型号 {len(equip)} 个，出现最多：" + "，".join(f"{k}({v})" for k, v in equip.most_common(8)))

    missing = [r for r in rows if not (r.get("summary") or "").strip()]
    if missing:
        print(f"  警告：{len(missing)} 条缺摘要（tid: " + ", ".join(str(m['tid']) for m in missing[:5]) + " ...）")
    if args.expect and len(rows) < args.expect:
        print(f"  进度：{len(rows)}/{args.expect}（{len(rows)/args.expect*100:.0f}%）")

    if args.check:
        return 0

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    src_note = "> 数据来源：鼎盛论坛「军事天地」公开帖子（2025-11 ~ 2026-11）。**内容未经核实**，仅供线索参考。"

    # 按类别
    lines = ["# 分类摘要", "", src_note, ""]
    for c in CATS:
        items = sorted(by_cat.get(c, []), key=lambda r: -(int(r.get("replies") or 0)))
        if not items:
            continue
        lines.append(f"## {c}（{len(items)} 条）")
        lines.append("")
        for r in items:
            eq = "、".join(r.get("equipment") or []) or "—"
            lines.append(f"### {r.get('title','')}")
            lines.append(
                f"- {r.get('date','')} · {r.get('replies',0)} 回复 · "
                f"可信度 {r.get('confidence','?')}（{CONF_LABEL.get((r.get('confidence') or '').upper(),'未标注')}）"
            )
            lines.append(f"- 装备：{eq}")
            lines.append(f"- 摘要：{r.get('summary','')}")
            if r.get("note"):
                lines.append(f"- 备注：{r['note']}")
            lines.append(f"- 原帖：{r.get('url','')}")
            lines.append("")
    (out / "by-category.md").write_text("\n".join(lines), encoding="utf-8")

    # 按装备型号
    eq_map: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        for e in r.get("equipment") or []:
            e = e.strip()
            if e:
                eq_map[e].append(r)
    lines = ["# 装备型号索引", "", src_note, ""]
    for e, items in sorted(eq_map.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        lines.append(f"## {e}（{len(items)} 条）")
        for r in sorted(items, key=lambda r: r.get("date", ""), reverse=True):
            lines.append(f"- {r.get('date','')} [{r.get('title','')}]({r.get('url','')}) — {r.get('summary','')[:80]}")
        lines.append("")
    (out / "by-equipment.md").write_text("\n".join(lines), encoding="utf-8")

    # 时间线
    tl: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        tl[month(r.get("date", ""))].append(r)
    lines = ["# 时间线", "", src_note, ""]
    for m in sorted(tl):
        lines.append(f"## {m}（{len(tl[m])} 条）")
        for r in sorted(tl[m], key=lambda r: r.get("date", "")):
            lines.append(f"- {r.get('date','')} [{r.get('title','')}]({r.get('url','')})")
        lines.append("")
    (out / "timeline.md").write_text("\n".join(lines), encoding="utf-8")

    print(f"\n已写出：{out}\\by-category.md、by-equipment.md、timeline.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

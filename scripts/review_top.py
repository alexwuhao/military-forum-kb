#!/usr/bin/env python3
"""把自动摘录中回复数最高的一批挑出来，附正文节选，供人工升级为精读摘要。"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
AUTO = SKILL / "work" / "parts" / "batch-auto.jsonl"
SRC = Path(
    r"C:\Users\Administrator\Documents\deepseek-harness\default-workspace\forum-scrape\bodies\threads.jsonl"
)
OUT = SKILL / "work" / "review-top.md"

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

n = int(sys.argv[1]) if len(sys.argv) > 1 else 40

rows = []
for line in AUTO.read_text(encoding="utf-8").splitlines():
    line = line.strip()
    if line:
        rows.append(json.loads(line))
rows.sort(key=lambda r: -int(r.get("replies") or 0))
pick = rows[:n]
ids = {str(r["tid"]) for r in pick}

bodies = {}
with SRC.open(encoding="utf-8") as fh:
    for line in fh:
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except Exception:
            continue
        if str(r.get("tid")) in ids:
            bodies[str(r["tid"])] = re.sub(r"\s+", " ", (r.get("body") or "")).strip()[:380]

lines = [f"# 待升级 {len(pick)} 条（按回复数降序）", ""]
for r in pick:
    lines.append(f"## tid={r['tid']} | {r.get('date','')} | {r.get('replies',0)} 回复 | {';'.join(r.get('categories') or [])}")
    lines.append(f"标题：{r.get('title','')}")
    lines.append(bodies.get(str(r["tid"]), "")[:380])
    lines.append("")
OUT.write_text("\n".join(lines), encoding="utf-8")
print(f"写出 {OUT}（{len(pick)} 条）")
print("回复数范围：", pick[0].get("replies"), "~", pick[-1].get("replies"))

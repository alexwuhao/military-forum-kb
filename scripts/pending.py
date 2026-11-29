#!/usr/bin/env python3
"""把压缩批次里「尚未做摘要」的条目单独挑出来，避免重复劳动。"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
PARTS = SKILL / "work" / "parts"
COMPACT = SKILL / "work" / "compact"
OUT = SKILL / "work" / "todo"

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

done: set[str] = set()
for p in PARTS.glob("*.jsonl"):
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            done.add(str(json.loads(line)["tid"]))
        except Exception:
            pass

OUT.mkdir(parents=True, exist_ok=True)
for old in OUT.glob("*.md"):
    old.unlink()

total_new = 0
for f in sorted(COMPACT.glob("batch-*.md")):
    text = f.read_text(encoding="utf-8")
    chunks = re.split(r"(?m)^## tid=", text)
    header = chunks[0]
    keep = []
    for c in chunks[1:]:
        tid = c.split(" ", 1)[0].strip()
        if tid not in done:
            keep.append("## tid=" + c)
    if keep:
        out = OUT / f.name
        out.write_text(header + "".join(keep), encoding="utf-8")
        total_new += len(keep)
        print(f"{f.name}: {len(keep)} 条未做")

print(f"\n已完成 {len(done)} 条，待做 {total_new} 条")

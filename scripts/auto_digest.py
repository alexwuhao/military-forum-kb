#!/usr/bin/env python3
"""为尚未做摘要的条目生成「自动摘录」草稿。

只做机械提取：正文前两句 + 正则匹配的装备型号 + 默认可信度 D。
生成的文件单独标注，后续可由人工升级为精读摘要。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

WORKSPACE = Path("/root/workspace")
SKILL = Path(__file__).resolve().parent.parent
PARTS = SKILL / "work" / "parts"
SRC = WORKSPACE / "forum-scrape" / "bodies" / "threads.jsonl"
OUT = PARTS / "batch-auto.jsonl"

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

EQUIP_PATTERNS = [
    r"歼-?\d{1,2}[A-Z]?", r"J-?\d{2}", r"轰-?\d[A-Z]?", r"运-?\d{1,2}[A-Z]?", r"直-?\d{1,2}[A-Z]?",
    r"空警-?\d{3}", r"攻击-?\d{1,2}", r"无侦-?\d{1,2}", r"翼龙-?\d*", r"彩虹-?\d+",
    r"东风-?\d{1,2}[A-Z]?", r"DF-?\d{1,2}", r"鹰击-?\d{1,2}[A-Z]?", r"霹雳-?\d{1,2}[A-Z]?",
    r"红旗-?\d{1,2}[A-Z]?", r"巨浪-?\d", r"惊雷-?\d", r"长剑-?\d+", r"红箭-?\d+", r"HJ-?\d+",
    r"(?:051|052|053|054|055|056|071|075|076)(?:[A-Z]{1,2})?(?![0-9])", r"(?:091|092|093|094|095|096|039)[A-Z]?(?![0-9])",
    r"99A", r"96B", r"15式", r"100式", r"VT-?4", r"T-\d{2}", r"M1A\d", r"F-\d{2}[A-Z]?",
    r"苏-?\d{2}", r"米格-?\d+", r"AH-\d+", r"UH-\d+", r"MQ-?\d+", r"X-?\d+B", r"B-\d{1,2}",
    r"F-?35", r"F-?22", r"航空母舰", r"福建舰", r"山东舰", r"辽宁舰", r"四川舰",
]
EQUIP_RE = re.compile("|".join(EQUIP_PATTERNS), re.I)


def sentences(text: str, n: int = 3, limit: int = 320) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    parts = re.split(r"(?<=[。！？!?])", text)
    out = "".join(parts[:n]).strip()
    if len(out) > limit:
        out = out[:limit].rstrip() + "……"
    return out


done: set[str] = set()
for p in PARTS.glob("*.jsonl"):
    if p.name == OUT.name:
        continue
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            try:
                done.add(str(json.loads(line)["tid"]))
            except Exception:
                pass

rows = []
seen = set()
with SRC.open(encoding="utf-8") as fh:
    for line in fh:
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except Exception:
            continue
        tid = str(r.get("tid", ""))
        if not tid or tid in done or tid in seen:
            continue
        body = (r.get("body_md") or r.get("body") or "").strip()   # 优先用 mdclean 的干净正文
        if len(body) < 120:
            continue
        seen.add(tid)
        title = r.get("title", "")
        eq = []
        for m in EQUIP_RE.finditer(title + " " + body[:600]):
            v = m.group(0).strip()
            if v and v not in eq:
                eq.append(v)
        rows.append(
            {
                "tid": tid,
                "title": title,
                "date": (r.get("post_date") or "")[:10],
                "categories": [c for c in (r.get("category") or "").split(";") if c],
                "replies": int(r.get("replies") or 0),
                "url": r.get("url", ""),
                "equipment": eq[:8],
                "summary": sentences(body),
                "confidence": "D",
                "note": "自动摘录：正文前两句 + 型号正则匹配，未逐句精读",
            }
        )

# 累加写：保留已有条目，按 tid 去重，避免每次重跑把历史摘录冲掉
existing: list[dict] = []
if OUT.exists():
    for line in OUT.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            try:
                existing.append(json.loads(line))
            except Exception:
                pass
have = {str(r.get("tid")) for r in existing}
rows = [r for r in rows if str(r["tid"]) not in have]
merged = existing + rows
merged.sort(key=lambda x: -int(x.get("replies") or 0))
with OUT.open("w", encoding="utf-8") as fh:
    for r in merged:
        fh.write(json.dumps(r, ensure_ascii=False) + "\n")
rows = rows

print(f"已生成自动摘录 {len(rows)} 条 -> {OUT}")
print("其中回复数最高的 10 条：")
for r in rows[:10]:
    print(f"  {r['replies']:>3} 回复  {r['title'][:40]}")

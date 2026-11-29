#!/usr/bin/env python3
"""把抓到的正文切成适合逐批阅读的分片。

按回复数从高到低排序（优先处理讨论最热的），过滤图片帖，每批控制在大约
--batch-chars 字符以内，输出到 work/batch-NN.md，方便逐批阅读并写摘要。

用法:
    python3 make_batches.py                    # 默认每批 40000 字符
    python3 make_batches.py --batch-chars 60000
    python3 make_batches.py --min-chars 200    # 只看正文较长的
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

SKILL = Path(__file__).resolve().parent.parent
DEFAULT_SRC = Path(
    r"C:\Users\Administrator\Documents\deepseek-harness\default-workspace\forum-scrape\bodies\threads.jsonl"
)
WORK = SKILL / "work"


def load(path: Path) -> list[dict]:
    rows: list[dict] = []
    seen: set[str] = set()
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except Exception:
                continue
            tid = str(rec.get("tid", ""))
            if not tid or tid in seen:
                continue
            seen.add(tid)
            rows.append(rec)
    return rows


def trim(body: str, limit: int) -> str:
    body = re.sub(r"\n{2,}", "\n", body).strip()
    if len(body) <= limit:
        return body
    return body[:limit].rstrip() + " …（已截断）"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(DEFAULT_SRC))
    ap.add_argument("--out", default=str(WORK))
    ap.add_argument("--batch-chars", type=int, default=40000)
    ap.add_argument("--per-post", type=int, default=1200, help="每条正文最多保留字符")
    ap.add_argument("--min-chars", type=int, default=120, help="低于此字数视为图片帖，跳过")
    args = ap.parse_args()

    src = Path(args.src)
    if not src.exists():
        sys.exit(f"正文文件不存在: {src}\n先运行 fetch_bodies.py")

    rows = load(src)
    image_only = [r for r in rows if int(r.get("chars") or 0) < args.min_chars]
    usable = [r for r in rows if int(r.get("chars") or 0) >= args.min_chars]
    usable.sort(key=lambda r: (-int(r.get("replies") or 0), r.get("post_date", "")))

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("batch-*.md"):
        old.unlink()

    batches: list[list[dict]] = []
    cur: list[dict] = []
    cur_chars = 0
    for r in usable:
        n = min(len(r.get("body") or ""), args.per_post)
        if cur and cur_chars + n > args.batch_chars:
            batches.append(cur)
            cur, cur_chars = [], 0
        cur.append(r)
        cur_chars += n + 120
    if cur:
        batches.append(cur)

    for i, batch in enumerate(batches, 1):
        lines = [
            f"# 批次 {i:02d}（{len(batch)} 条）",
            "",
            "> 论坛正文，未核实。请为每条产出：装备型号、3-5 句摘要、可信度 A–E、原帖链接。",
            "",
        ]
        for r in batch:
            lines.append(f"## tid={r['tid']} | {r.get('post_date','')} | {r.get('replies',0)} 回复 | {r.get('category','')}")
            lines.append(f"标题：{r.get('title','')}")
            lines.append(f"链接：{r.get('url','')}")
            lines.append("")
            lines.append(trim(r.get("body") or "", args.per_post))
            lines.append("")
        (out_dir / f"batch-{i:02d}.md").write_text("\n".join(lines), encoding="utf-8")

    total_chars = sum(min(len(r.get("body") or ""), args.per_post) for r in usable)
    print(f"正文文件 {src}")
    print(f"  记录 {len(rows)} 条：可用 {len(usable)} 条，图片帖（<{args.min_chars} 字）{len(image_only)} 条")
    print(f"  分 {len(batches)} 批，总字符 ≈ {total_chars:,}（约 {total_chars/1.5/1000:.0f}k tokens）")
    print(f"  输出目录 {out_dir}")
    for i, b in enumerate(batches, 1):
        chars = sum(min(len(r.get('body') or ''), args.per_post) for r in b)
        print(f"    batch-{i:02d}.md  {len(b):>3} 条  {chars:>6,} 字符")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

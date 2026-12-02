#!/usr/bin/env python3
"""把群聊装备发言整理成知识库文档。

输入：data/group/*.jsonl（group_extract.py 产出）、data/group/curated-notes.json
输出：digests/group-dingcheng1.md

用法:
    python3 group_digest.py [--src data/group/dingcheng1-raw.jsonl] [--title 鼎盛①群]
"""
from __future__ import annotations
import argparse, collections, json
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
CAT_ORDER = ("飞行器", "军舰", "导弹", "坦克装甲车", "无人装备", "其他")


def load_jsonl(p: Path) -> list[dict]:
    rows = []
    with p.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except Exception:
                    continue
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(SKILL / "data/group/military-all.jsonl"))
    ap.add_argument("--title", default="鼎盛系军事群")
    ap.add_argument("--source-file", default="data/group/military-all.jsonl")
    args = ap.parse_args()

    rows = load_jsonl(Path(args.src))
    notes = {}
    np = SKILL / "data/group/curated-notes.json"
    if np.exists():
        notes = json.loads(np.read_text(encoding="utf-8"))

    eq_count = collections.Counter()
    eq_speakers = collections.defaultdict(collections.Counter)
    eq_months = collections.defaultdict(collections.Counter)
    eq_samples = collections.defaultdict(list)
    cat_count = collections.Counter()

    for r in rows:
        for e in r.get("equipment", []):
            eq_count[e] += 1
            eq_speakers[e][r.get("speaker", "")] += 1
            if r.get("date"):
                eq_months[e][r["date"][:7]] += 1
        for c in r.get("categories", []):
            cat_count[c] += 1
        for e in r.get("equipment", []):
            if len(r.get("text", "")) >= 30:
                eq_samples[e].append(r)

    dates = sorted(r["date"] for r in rows if r.get("date"))
    speakers = {r.get("speaker") for r in rows}
    months = collections.Counter(r["date"][:7] for r in rows if r.get("date"))

    out = []
    w = out.append
    w(f"# {args.title} 武器装备讨论索引\n")
    w("> 来源：微信群聊天记录（本地库解密导出），由 `scripts/group_extract.py` 抽取，"
      "`scripts/group_digest.py` 生成。**全部为群友转述、个人判断与推测，未经核实。**\n")
    w("## 数据概况\n")
    w("| 项 | 值 |")
    w("|---|---|")
    w(f"| 抽取范围 | {args.title} 全量聊天记录 |")
    w(f"| 时间跨度 | {dates[0]} ~ {dates[-1]} |")
    w(f"| 装备相关发言 | {len(rows)} 条 |")
    w(f"| 提及的装备型号 | {len(eq_count)} 个 |")
    w(f"| 发言人数 | {len(speakers)} 人 |")
    w("")
    w("类别分布（可重叠）：" + " · ".join(f"{c} {cat_count[c]}"
                                        for c in CAT_ORDER if cat_count[c]) + "\n")
    chat_cnt = collections.Counter(r.get("chat", "") for r in rows)
    w("覆盖群聊：" + " · ".join(f"{k} {v}" for k, v in chat_cnt.most_common()) + "\n")
    w("按月：" + " · ".join(f"{m} {n}" for m, n in sorted(months.items())) + "\n")

    eq2cat = {}
    for c in CAT_ORDER:
        for e, n in eq_count.items():
            pass
    # 依据记录里的 categories 反推装备归类
    for r in rows:
        for c in r.get("categories", []):
            for e in r.get("equipment", []):
                eq2cat.setdefault(e, c)

    w("## 按类别\n")
    for cat in CAT_ORDER:
        items = [(e, n) for e, n in eq_count.most_common() if eq2cat.get(e) == cat]
        if not items:
            continue
        w(f"### {cat}\n")
        for e, n in items:
            w(f"#### {e}（{n} 条）\n")
            note = notes.get(e)
            if note:
                w(note + "\n")
            sp = "、".join(f"{k or '（空）'}" for k, _ in eq_speakers[e].most_common(3))
            mm = "、".join(f"{k}({v})" for k, v in sorted(eq_months[e].items())[-4:])
            w(f"- 高频发言人：{sp}")
            w(f"- 近期分布：{mm}")
            w("- 代表发言：")
            best = sorted(eq_samples[e], key=lambda x: -len(x.get("text", "")))[:3]
            for s in best:
                t = s["text"].replace("\n", " ")[:140]
                w(f"  - `{s.get('date','')}` {s.get('speaker','')}：{t}")
            w("")
    (SKILL / "digests").mkdir(exist_ok=True)
    dst = SKILL / "digests/group-dingcheng1.md"
    dst.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"写入 {dst}（{len(out)} 行，{len(rows)} 条记录，{len(eq_count)} 个型号）")


if __name__ == "__main__":
    main()

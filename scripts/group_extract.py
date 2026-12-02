#!/usr/bin/env python3
"""从导出的群聊 JSONL 中抽取武器装备相关发言，输出结构化数据。

用法:
    python3 group_extract.py <输入.jsonl> <输出.jsonl> [--source 鼎盛①]

输入字段: time, name, kind, body
输出字段: id, source, date, speaker, categories, equipment, text, kind
"""
from __future__ import annotations
import argparse, hashlib, json, re, sys, datetime
from pathlib import Path

EQUIP = {
    # 飞行器
    "歼-20": r"歼[-]?20|J[-]?20(?![0-9])",
    "歼-35": r"歼[-]?35|J[-]?35",
    "歼-16": r"歼[-]?16|J[-]?16",
    "歼-10": r"歼[-]?10|J[-]?10",
    "歼-15": r"歼[-]?15|J[-]?15",
    "苏-57": r"苏[-]?57|SU[-]?57",
    "轰-20": r"轰[-]?20|H[-]?20(?!\d)",
    "轰-6": r"轰[-]?6|H[-]?6",
    "运-20": r"运[-]?20|Y[-]?20",
    "20A": r"\b20A\b|歼20A|J20A",
    "空警": r"空警[-]?\d+",
    "攻击-11": r"攻击[-]?11|GJ[-]?11",
    "彩虹无人机": r"彩虹[-]?\d+",
    "翼龙无人机": r"翼龙[-]?\d*",
    "直-20": r"直[-]?20|Z[-]?20",
    "武直-10": r"武直[-]?10|直[-]?10",
    "六代机": r"六代机|六代",
    "航空发动机": r"涡扇[-]?\d*|太行|峨眉|航发|航空发动机",
    # 军舰
    "福建舰": r"福建舰|003型|003舰",
    "山东舰": r"山东舰",
    "辽宁舰": r"辽宁舰",
    "076两栖舰": r"(?<!\d)076(?!\d)",
    "075两栖舰": r"(?<!\d)075(?!\d)",
    "055驱逐舰": r"(?<!\d)055(?!\d)|055型",
    "052D驱逐舰": r"(?<!\d)052D|052型",
    "054A/B护卫舰": r"(?<!\d)054[A-Z]?(?!\d)",
    "核潜艇": r"核潜艇|攻击核潜|弹道导弹核潜|战略核潜",
    "潜艇": r"潜艇|常规潜艇|AIP",
    "补给舰": r"补给舰|综合补给",
    # 导弹
    "东风-17": r"东风[-]?17|DF[-]?17",
    "东风-21": r"东风[-]?21|DF[-]?21",
    "东风-26": r"东风[-]?26|DF[-]?26",
    "东风-41": r"东风[-]?41|DF[-]?41",
    "东风-61": r"东风[-]?61|DF[-]?61",
    "鹰击-18": r"鹰击[-]?18|YJ[-]?18",
    "鹰击-21": r"鹰击[-]?21|YJ[-]?21",
    "鹰击-12": r"鹰击[-]?12|YJ[-]?12",
    "红旗-9": r"红旗[-]?9|HQ[-]?9",
    "红旗-19": r"红旗[-]?19|HQ[-]?19",
    "霹雳-15": r"霹雳[-]?15|PL[-]?15",
    "霹雳-17": r"霹雳[-]?17|PL[-]?17",
    "高超音速武器": r"高超音速|高超",
    # 陆军
    "99A坦克": r"(?<!\d)99A(?!\d)",
    "15式坦克": r"15式坦克|ZTQ-15",
    "远火": r"远火|远箱火|PHL[-]?\d+",
    "自行火炮": r"自行火炮|自行榴|155炮|双35",
    # 无人与新型
    "无人机": r"无人机",
    "无人艇": r"无人艇|无人船",
    "巡飞弹": r"巡飞弹",
    "机器狗": r"机器狗|四足",
}
CATEGORY = {
    "飞行器": ["歼-20","歼-35","歼-16","歼-10","歼-15","苏-57","轰-20","轰-6","运-20","20A","空警","攻击-11","彩虹无人机","翼龙无人机","直-20","武直-10","六代机","航空发动机"],
    "军舰": ["福建舰","山东舰","辽宁舰","076两栖舰","075两栖舰","055驱逐舰","052D驱逐舰","054A/B护卫舰","核潜艇","潜艇","补给舰"],
    "导弹": ["东风-17","东风-21","东风-26","东风-41","东风-61","鹰击-18","鹰击-21","鹰击-12","红旗-9","红旗-19","霹雳-15","霹雳-17","高超音速武器"],
    "坦克装甲车": ["99A坦克","15式坦克","远火","自行火炮"],
    "无人装备": ["无人机","无人艇","巡飞弹","机器狗"],
}
EQ2CAT = {e: c for c, es in CATEGORY.items() for e in es}
COMPILED = {k: re.compile(v, re.I) for k, v in EQUIP.items()}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("dst")
    ap.add_argument("--source", default="鼎盛系军事群")
    ap.add_argument("--since", default="", help="只保留该日期之后的发言，如 2023-12-02")
    args = ap.parse_args()
    kept = 0; total = 0
    out = []
    with open(args.src, encoding="utf-8") as fh, open(args.dst, "w", encoding="utf-8") as fo:
        for line in fh:
            line = line.strip()
            if not line: continue
            try: r = json.loads(line)
            except Exception: continue
            total += 1
            body = (r.get("body") or r.get("text") or "").strip()
            if len(body) < 6 or "不支持展示" in body: continue
            # 图片/文件消息的 aeskey 十六进制串会把 "055"、"99A" 之类误命中：
            # 只保留可提取的标题，其余整条丢弃
            if "<sysmsg" in body or "sysmsgtemplate" in body:
                continue
            body = re.sub(r"^[A-Za-z0-9_\-@.]{3,64}:\n", "", body, count=1)
            if "aeskey=" in body or "<img" in body or "<msg>" in body:
                m = re.search(r"<title>(.*?)</title>", body, re.S)
                body = re.sub(r"<!\[CDATA\[|\]\]>", "", m.group(1)).strip() if m else ""
                if not body: continue
            hits = [k for k, rx in COMPILED.items() if rx.search(body)]
            if not hits: continue
            ts = r.get("time") or 0
            if args.since and ts:
                if datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d") < args.since:
                    continue
            date = datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d") if ts else ""
            chat = r.get("chat_name") or r.get("chat") or ""
            rec = {
                "id": hashlib.md5(f"{r.get('name')}{ts}{body[:40]}".encode()).hexdigest()[:12],
                "source": args.source,
                "date": date,
                "speaker": r.get("name") or r.get("sender_name") or "",
                "categories": sorted({EQ2CAT.get(h, "其他") for h in hits}),
                "equipment": hits,
                "kind": r.get("kind") or "text",
                "chat": chat,
                "text": body[:400],
            }
            out.append(rec); kept += 1
            fo.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"扫描 {total} 条，命中装备相关 {kept} 条 -> {args.dst}")

if __name__ == "__main__":
    main()

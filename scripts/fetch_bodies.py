#!/usr/bin/env python3
"""批量抓取主题的主帖正文，输出 JSONL（可断点续跑）。

用 curl 抓（本机 urllib 会超时且编码异常），Python 只做解析与落盘。

用法:
    python3 fetch_bodies.py                 # 全量，自动跳过已抓
    python3 fetch_bodies.py --limit 20       # 试跑
    python3 fetch_bodies.py --delay 0.5      # 放慢，避免被限流
"""
from __future__ import annotations

import argparse
import csv
import html
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

WORKSPACE = Path("/root/workspace")
if str(WORKSPACE) not in sys.path:
    sys.path.insert(0, str(WORKSPACE))

SKILL = Path(__file__).resolve().parent.parent
INDEX = SKILL / "data" / "topics-weapons.csv"
DEFAULT_OUT = WORKSPACE / "forum-scrape" / "bodies" / "threads.jsonl"
DEFAULT_JAR = Path.home() / "AppData" / "Local" / "Temp" / "top81-cookies.txt"
BASE = "http://www.top81cn.cn"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"

TITLE_RE = re.compile(r"<title>(.*?)</title>", re.S)
DATE_RE = re.compile(r"发表于\s*(\d{4}-\d{1,2}-\d{1,2}(?:\s+\d{1,2}:\d{2})?)")
BODY_RE = re.compile(r'<td class="t_f" id="postmessage_\d+">([\s\S]*?)</td>')
LOGIN_RE = re.compile(r"member\.php\?mod=logging&amp;action=login")


def curl_bin() -> str | None:
    for name in ("curl", "curl.exe"):
        found = shutil.which(name)
        if found:
            return found
    return None


def fetch_one_mobile(tid: str) -> dict:
    """手机版页面 + mdclean 剪枝：拿到干净正文与 markdown（无需 curl）。"""
    import top81_fetch as T
    d = T.fetch(tid)
    if d.get("error"):
        raise RuntimeError(d["error"])
    posts = d.get("posts") or []
    main = posts[0] if posts else {}
    md = main.get("md") or ""
    text = main.get("text") or ""
    return {
        "tid": tid,
        "url": d.get("url", f"{BASE}/forum.php?mod=viewthread&tid={tid}"),
        "title": d.get("title", ""),
        "post_date": main.get("date", ""),
        "body": text,
        "body_md": md,
        "chars": len(text),
    }


def clean(fragment: str) -> str:
    text = re.sub(r"<script[\s\S]*?</script>", " ", fragment)
    text = re.sub(r"<style[\s\S]*?</style>", " ", text)
    # 先剥掉事件属性与 javascript: 伪协议——它们内含 ">"，会让标签提前闭合，残留 JS 片段
    text = re.sub(r"""\son\w+\s*=\s*"[^"]*" """.strip(), " ", text, flags=re.I)
    text = re.sub(r"""\son\w+\s*=\s*'[^']*'""", " ", text, flags=re.I)
    text = re.sub(r"""javascript:[^"'\s<>]*""", " ", text, flags=re.I)
    text = re.sub(r"<br\s*/?>", "\n", text)
    text = re.sub(r"</p>", "\n", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    text = text.replace("\u3000", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    # 再兜一层：丢掉纯代码残留行（无中文且含 JS 特征）与附件提示行
    kept: list[str] = []
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        if s in ("下载附件", "附件", "本帖最后由"): 
            continue
        if re.fullmatch(r"[\w\-.]+\.(?:jpe?g|png|gif|webp|bmp)(?:\s*\(.*?\))?", s, re.I):
            continue
        s = re.sub(r"\(\s*[\d.]+\s*KB[,，]\s*下载次数[:：]\s*\d+\s*\)", "", s).strip()
        if not s:
            continue
        has_cjk = re.search(r"[\u4e00-\u9fff]", s) is not None
        looks_code = re.search(
            r"(this\.|function\s*\(|offsetWidth|document\.|window\.|addEventListener|=>\s*\{)", s
        ) is not None
        if looks_code and not has_cjk:
            continue
        kept.append(s)
    return "\n".join(kept).strip()


def load_index() -> list[dict]:
    with INDEX.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def done_ids(out: Path) -> set[str]:
    ids: set[str] = set()
    if not out.exists():
        return ids
    with out.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
                if rec.get("body"):
                    ids.add(str(rec["tid"]))
            except Exception:
                continue
    return ids


def fetch_one(curl: str, jar: Path, tid: str) -> dict:
    url = f"{BASE}/forum.php?mod=viewthread&tid={tid}"
    proc = subprocess.run(
        [curl, "-sS", "--max-time", "40", "-b", str(jar), "-A", UA, url],
        capture_output=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.decode("gbk", "replace").strip() or "curl 失败")
    page = proc.stdout.decode("gbk", errors="replace")
    if "postmessage_" not in page and LOGIN_RE.search(page):
        raise RuntimeError("被重定向到登录页（Cookie 失效）")
    title = TITLE_RE.search(page)
    date = DATE_RE.search(page)
    body = BODY_RE.search(page)
    text = clean(body.group(1)) if body else ""
    return {
        "tid": tid,
        "url": url,
        "title": html.unescape(title.group(1).split(" - ")[0].strip()) if title else "",
        "post_date": date.group(1).strip() if date else "",
        "body": text,
        "chars": len(text),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="抓取主帖正文")
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--cookie", default=str(DEFAULT_JAR))
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--days", type=int, default=0, help="只抓 lastpost 距今 N 天内的主题（周报用 7）")
    ap.add_argument("--delay", type=float, default=0.4)
    args = ap.parse_args()

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = load_index()
    seen = done_ids(out)
    todo = [r for r in rows if str(r["tid"]) not in seen]
    if args.days:
        import datetime as _dt
        cut = _dt.date.today() - _dt.timedelta(days=args.days)
        def _fresh(r):
            m = re.match(r"(\d{4}-\d{1,2}-\d{1,2})", r.get("lastpost") or "")
            if not m:
                return False
            y, mo, d = (int(x) for x in m.group(1).split("-"))
            return _dt.date(y, mo, d) >= cut
        todo = [r for r in todo if _fresh(r)]
    if args.limit:
        todo = todo[: args.limit]

    print(f"索引 {len(rows)} 条，已有正文 {len(seen)} 条，本次待抓 {len(todo)} 条")
    if not todo:
        print("没有需要抓取的主题。")
        return 0

    curl = curl_bin()
    jar = Path(args.cookie)
    if curl is None:
        print("未找到 curl，改用手机版页面 + mdclean 抓取（输出含 body_md）")
    elif not jar.exists():
        print(f"Cookie 文件不存在: {jar}，改用手机版抓取")
        curl = None

    ok = fail = empty = 0
    with out.open("a", encoding="utf-8") as fh:
        for i, row in enumerate(todo, 1):
            tid = str(row["tid"])
            try:
                rec = fetch_one_mobile(tid) if curl is None else fetch_one(curl, jar, tid)
                rec["category"] = row.get("categories", "")
                rec["replies"] = int(row.get("replies") or 0)
                rec["lastpost"] = row.get("lastpost", "")
                if not rec["body"]:
                    empty += 1
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                fh.flush()
                ok += 1
                if i % 25 == 0 or i == len(todo):
                    print(f"  {i}/{len(todo)}  成功 {ok} 空 {empty} 失败 {fail}")
            except Exception as exc:
                fail += 1
                print(f"  失败 tid={tid}: {exc}")
                if fail >= 8 and ok == 0:
                    sys.exit("连续失败，Cookie 可能失效，停止。")
            time.sleep(args.delay)

    print(f"\n完成：成功 {ok}，空正文 {empty}，失败 {fail}")
    print(f"输出：{out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

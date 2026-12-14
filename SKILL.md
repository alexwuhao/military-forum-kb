---
name: military-forum-kb
version: "0.1.0"
description: "查询鼎盛论坛过去一年的军事装备主题索引（飞行器/导弹/坦克装甲车/军舰），返回标题、时间、回复数与链接；用于梳理某型装备在公开论坛被怎么讨论。内容未经核实。"
argument-hint: 'military-forum-kb 东风61 | military-forum-kb 055 | military-forum-kb --category 军舰 --min-replies 40'
allowed-tools: Bash, Read, Write
user-invocable: true
license: 数据来自公开论坛，仅供个人研究参考
---

# 军事论坛主题索引

一个**只检索标题、不编造内容**的索引工具。数据来自鼎盛论坛「军事天地」版块
（`fid=474`）过去一年公开帖子的标题抓取，共 **1,921 条**武器相关主题；另附 **877 条**
结构化摘要（截至 2026-12-14，每周一增量更新）。

## 先读这一条

**这是未经核实的大众讨论，不是情报。**

索引只能回答「论坛里有没有人聊过、聊了多少、什么时候聊的」。任何具体性能参数、
时间节点、型号细节，都必须标注来源为「据论坛讨论」并给出链接，不得作为事实陈述。
不要用这些数据推断真实军事能力。

详见 `references/boundaries.md`。

## 数据覆盖

| 项 | 值 |
|---|---|
| 来源 | 鼎盛论坛 军事天地（`www.top81cn.cn/forum.php?mod=forumdisplay&fid=474`） |
| 时间窗 | 2025-11-26 ~ 2026-11-27（按主帖发帖时间，tid ≥ 1,330,000） |
| 主题数 | 武器相关 1,921 条；全量 6,319 条 |
| 字段 | tid、标题、作者、回复数、浏览量、最后回复时间、类别 |
| 类别 | 飞行器 937 · 军舰 656 · 导弹 334 · 坦克装甲车 226（可重叠） |
| 周报增量 | 2026-12-01 起每周抓取新帖，摘要库已覆盖至 **2026-12-14**（每周一 09:00 自动跑） |

**没有正文。** 索引只有标题；正文需要按 tid 另行抓取（见下文）。

## 知识库（digests）

`digests/` 下是 2025-11 ~ 2026-12 共 **877 条**有文字主帖的结构化摘要，按两档质量标注：

| 档位 | 数量 | 判据 | 标注位置 |
|---|---|---|---|
| **精读摘要** | 539 条 | 3–5 句、逐条人工阅读，含可信度判断依据 | `note` 无「自动摘录」字样 |
| **自动摘录** | 338 条 | 正文前 3 句节选 + 型号正则匹配 | `note` 含「自动摘录」 |

2026-11-29 用户确认接受当时的 357 / 333 分档，不要求把自动摘录升级为精读；此后每周
周报新增条目一律按精读写（`work/parts/live-<日期>.jsonl`，无「自动摘录」字样）。
如需继续升级旧条目，按 `RESUME.md` 的四步操作即可，升级后会自动重排档位。

引用时优先用精读摘要；引用自动摘录要额外说明「仅为节选，未精读全文」。

| 文件 | 内容 |
|---|---|
| `digests/by-category.md` | 按飞行器/导弹/坦克装甲车/军舰归类，含装备、可信度、备注、原帖链接 |
| `digests/by-equipment.md` | 1,202 个型号索引，按出现频次排序 |
| `digests/timeline.md` | 按月份排列的时间线 |
| `digests/daily/<日期>.md` | 周报增量汇总（每周一份：表格 + 摘要 + 链接 + 可信度） |
| `digests/topic-外销挂架.md` | 专题：外销机挂架（通用挂梁 / 复合挂架 / 多级挂架）+ 挂点承重 + 明确未证实项 |

摘要原始数据在 `work/parts/*.jsonl`（每行一条），可用 `merge_digests.py` 重新生成三份文档：

## 群聊来源：鼎盛系军事群

除了论坛帖子，本技能还收了一路**群聊数据**：鼎盛系 6 个军事群近三年（2024-01 起）的
聊天记录中涉及武器装备的发言，共 **5,602 条 / 50 个型号 / 259 位发言人**。

| 项 | 值 |
|---|---|
| 覆盖群 | 鼎盛群2023-3、鼎盛2024-1、鼎盛①、航展拍摄交流群鼎盛④、鼎盛④群备份群、鼎盛南京 |
| 原始数据 | `data/group/military-all.jsonl`（每行一条发言） |
| 人工要点 | `data/group/curated-notes.json`（按型号写的一两句话概括） |
| 成品文档 | `digests/group-dingcheng1.md` |
| 抽取脚本 | `scripts/group_extract.py` |
| 生成脚本 | `scripts/group_digest.py` |

字段：`id / source / date / speaker / chat / categories / equipment / kind / text`。
`categories` 取值 飞行器·军舰·导弹·坦克装甲车·无人装备；一条发言可命中多个型号。

与论坛那套的区别，用之前必须知道：

- 论坛是**主帖标题**，群聊是**对话碎片**，后者更碎、更情绪化、更像传闻。
- 群里同一个型号可能只是被顺口提一句，`equipment` 命中不等于在讨论它。
- 群里转述的「专家说法」「外媒报道」几乎都没给原始出处，可信度按 **D（明显推测）** 看待。
- 抽取是正则匹配，图片消息的 `aeskey` 十六进制串、系统提示、抖音链接里的长数字
  都曾造成误命中，已在脚本里加边界与排除规则；新增型号时注意同样问题。

查询（直接 grep 最快）：

```bash
grep -i "歼-35" data/group/military-all.jsonl | head
grep "2026-11" data/group/military-all.jsonl | grep "无人机" | wc -l
```

重新生成（改了 `curated-notes.json` 之后）：

```bash
python3 scripts/group_extract.py <群聊导出.jsonl> data/group/military-all.jsonl --since 2023-12-02
python3 scripts/group_digest.py
```

群聊数据需要先从微信本地库解密导出，流程见 `references/group-source.md`。

## 群内说法台账（claims）

`references/claims.md` 专门收群里那种**带具体数字、几年后能验真假**的说法：075/071/903A
的建造数量与节点、舰艇舷号序列、单价、列装总数等。每条都留原文、说话人、时间、群，
外加一份自洽性检查（算术对不对、口径是否统一、跟已知事实冲不冲突）。

只看结论别当情报：里面全部是 D 级传闻，价值在于**两年后对账**——谁在靠谱、谁在编，
一查就知道。看到下水、入列、IOC 的新闻，回来翻这张表。

## 近三天快照

`digests/recent-2026-12-01_03.md` 是一次全量增量的样本：鼎盛论坛军事天地
2026-12-01 ~ 12-03 的**全部 232 条新帖**逐帖抓正文（232/232 成功，无失败），
加上同期军事群聊，按主题写成八节。配套数据在 `data/forum/recent-2026-12-01_03.jsonl`
（每条含 tid、日期、标题、作者、装备命中、正文 1500 字内）。

这三天的主轴是珠海航展布展：055 183「珠海舰」、歼-20A 首次参展、歼-35AE、
歼-15T、直-20 五个改型、FH-97A 与翼龙-X、VT-4B 三套反无人机手段、
HQ-9B/C 混装、054B 第七艘。

**重抓同一窗口的做法**（论坛列表页不显示时间，只能逐帖确认）：

```bash
python3 /root/workspace/forum_recent.py 3          # 抓近 3 天新帖清单（tid + 日期）
python3 /root/workspace/fetch_recent3d.py          # 逐帖抓正文 → forum_recent_bodies.jsonl
```

`forum_recent.py` 按 `filter=dateline&orderby=dateline` 排序，再逐帖读「发表于」
时间，遇到早于 cutoff 的帖子就停；单帖间隔 0.35 秒。群聊侧用
`scripts/group_extract.py` 加 `--since` 过滤导出文件即可。

## 怎么用

### 1. 检索

```bash
python3 scripts/query.py "东风" "61"          # 多个关键词为 AND
python3 scripts/query.py "055" --limit 20     # 提高返回条数
python3 scripts/query.py --category 军舰 --min-replies 40
python3 scripts/query.py "导弹" --since 2026-06 --sort date
python3 scripts/query.py --stats              # 看看分布

标题命中不到时先看专题页：`digests/topic-*.md`（目前有「外销挂架」），跨帖汇总比单帖更容易命中。
python3 scripts/query.py "航母" --json        # 机器可读
```

参数：

| 参数 | 作用 |
|---|---|
| `关键词...` | 标题匹配，支持正则；多个为 AND |
| `--category` | 飞行器 / 导弹 / 坦克装甲车 / 军舰 |
| `--since` `--until` | `2026-06` 或 `2026-06-01` |
| `--min-replies` | 只看讨论过一定轮次的 |
| `--sort` | `replies`（默认）/ `date` / `title` |
| `--all` | 检索全部 6,319 条，而非仅武器相关 |
| `--stats` `--json` | 统计 / 结构化输出 |

**Windows 注意**：本机 `python3` 是个 `.bat` 转发脚本，经 `cmd` 二次解析后，
含 `|` 的正则会碎裂。解决办法：用多个关键词做 AND（`query.py "东风" "61"`），
或直接调 `python` 而不是 `python3`。

### 2. 抓正文（可选）

索引不含正文。需要读具体帖子时，用 `curl` 带 cookie 抓单帖，或让用户手工打开链接。
论坛**必须登录**才能看内容，未经授权的抓取会得到登录页。

抓取要点：

- 单帖地址：`http://www.top81cn.cn/forum.php?mod=viewthread&tid=<tid>`
- 页面是 **GBK** 编码，要按 cp936 解码
- 主帖时间在 `发表于 YYYY-MM-DD HH:MM` 附近
- 请求之间保持 ≥ 0.3 秒间隔，别并发

### 3. 汇总时的固定格式

每条结论都要带来源：

```
【据论坛讨论】<一句话>
来源：<标题>（<日期>，<回复数> 回复）
http://www.top81cn.cn/forum.php?mod=viewthread&tid=<tid>
```

出现互相矛盾的说法时，**并列呈现**，不要替用户选一个「更可信」的。

## 更新索引

论坛每周都有新帖。重建步骤：

1. 用工作区的抓取脚本重抓（`forum-scrape/scrape-topics.ps1` 抓全量、
   `categorize.ps1` 分类）
2. 回来执行：

```bash
python3 scripts/refresh.py            # 自动取 forum-scrape 里最新的两个 CSV
python3 scripts/query.py --stats      # 确认条数变化
```

`refresh.py` 默认从
`C:\Users\Administrator\Documents\deepseek-harness\default-workspace\forum-scrape`
读取，也可用 `--all` / `--weapons` 指定文件。

## 什么时候不要用

| 场景 | 原因 |
|---|---|
| 问具体性能参数（射程、推力、装甲厚度） | 论坛数据不可核实，且多为猜测 |
| 问「是否已列装」「何时服役」 | 官方信息才有意义，论坛只有传闻 |
| 需要权威引用 | 应查官方白皮书、SIPRI、IISS 等 |
| 涉密或现役部署细节 | 不讨论 |

## 参考文件

| 文件 | 内容 |
|---|---|
| `references/boundaries.md` | 信源性质、可信度分级、引用规范 |
| `references/data-schema.md` | 字段定义、抓取参数、tid↔时间校准方法 |

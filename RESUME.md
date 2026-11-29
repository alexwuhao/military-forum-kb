# 续做说明（给下一次会话）

本 skill 的知识库已完成 **690 条**摘要，但分两档质量。本文件说明如何继续把
「自动摘录」升级为「精读摘要」。

## 当前状态

**2026-11-29 用户确认：接受当前分档为最终状态，不再强制升级。**

| 档位 | 数量 | 位置 |
|---|---|---|
| 精读摘要（3-5 句，人工） | 357 | `work/parts/batch-0*`、`work/parts/a-upg-*` |
| 自动摘录（前 3 句节选） | 333 | `work/parts/batch-auto.jsonl` |

本文件保留升级流程，供将来确有需要时使用（例如某个自动摘录条目被频繁引用、
需要补精读）。**默认不需要执行。**

覆盖范围：1,921 条主题中，**1,231 条为纯图片帖**（正文 <120 字，无法提炼文字摘要），
**690 条**有可用正文，已全部覆盖。

## 继续升级的操作步骤

```bash
# 1. 取当前回复数最高的 N 条自动摘录，附正文节选
python3 scripts/review_top.py 25

# 2. 阅读 work/review-top.md（每条约 380 字正文），据此写摘要
#    写入新分片（文件名以 a-upg- 开头，排序在 batch-auto 之前，天然优先）

# 3. 重建自动摘录（会自动排除已升级的 tid）
python3 scripts/auto_digest.py

# 4. 校验总数必须仍是 690
python3 scripts/merge_digests.py --src work/parts --check

# 5. 重新生成三份文档
python3 scripts/merge_digests.py --src work/parts
```

## 写摘要的规范

每条记录字段：

```json
{
  "tid": "1341210",
  "title": "帖子标题",
  "date": "2026-07-09",
  "categories": ["军舰"],
  "replies": 10,
  "url": "http://www.top81cn.cn/forum.php?mod=viewthread&tid=1341210",
  "equipment": ["055南昌舰", "054A安阳舰"],
  "summary": "3-5 句，写清楚：谁做了什么 / 关键数据 / 争议或存疑处",
  "confidence": "A|B|C|D|E",
  "note": "一句话说明判断依据或存疑点"
}
```

可信度定义见 `references/boundaries.md`。

注意：写 JSONL 时**行末不要加逗号**，否则整行解析失败、该条会被静默跳过。

## 已知的经验教训

| 问题 | 处置 |
|---|---|
| 正文混入 JS 片段（`onload="javascript:if(...)"`） | `fetch_bodies.py` 已加清洗 |
| 图片帖无文字 | 统计时按 `<120 字` 排除，不强行编摘要 |
| 同一事件多帖重复 | 摘要中用 `note` 标注“与 XXX 重复” |
| AI 生成内容混入（作者自述“AI 搜出来的”） | 标 E 级并在 note 说明 |
| 关键词分类噪声（无侦-7 被标“导弹”） | 摘要 note 中注明正确类别 |

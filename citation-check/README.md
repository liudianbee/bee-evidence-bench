# citation-check — 引用硬校验 / Deterministic Citation Verification

纯确定性代码，不调用任何大模型。输入一份引用清单，逐条判「通过 / 拒绝 /
待人工」并给出每道门的证据。

Pure deterministic code, no LLM calls. Given a reference list, it returns
pass / reject / needs-human-review for each entry, with per-gate evidence,
checked against CrossRef and OpenAlex.

## 用法 / Usage

```bash
cd citation-check
python3 check.py test_set.json            # 跑验收集，结果写 results.json
python3 check.py my_refs.json -o out.json # 查自己的清单 / check your own list
```

输入 JSON 是列表，每条：`{"id": 1, "doi": "10.xxxx/xxxx", "title": "英文题名",
"first_author": "姓氏", "year": 2024}`。`doi` 可空（走标题双库检索）；
arXiv 预印本写 `"doi": "arXiv:2609.37845"`。

Input is a JSON list of `{"id", "doi", "title", "first_author", "year"}`.
`doi` may be empty (title search in both databases) or an arXiv ID.

## 五道门 / The five gates

1. **存在 Existence**（自动）：DOI 在 CrossRef 解析，查不到再查 OpenAlex；
   无 DOI 用标题查 CrossRef + OpenAlex 两库；arXiv 走 arXiv API。
2. **一致 Consistency**（自动）：题名相似度 ≥0.9（归一化后 difflib），或期望
   题名是实际题名的前缀（省副标题的正常著录）；第一作者姓氏相同；年份差
   ≤1（在线年/期号年都算）。
3. **未撤稿 Not retracted**（自动）：CrossRef update-to/relation 含
   retraction，或 OpenAlex `is_retracted` 为真 → 拒绝。
4. **支持论断 Supports the claim**（人工）：输出留 `gate4_evidence_snippet`
   空字段，每条引用须人工附原文页码和证据片段。
5. **人读过 Human has read it**（人工）：输出留 `gate5_read_signature`
   空字段，须人工签名。

## 判决规则 / Verdict rules

- 前 3 道全过 → **通过 pass**（附注门 4/5 待人工）。
- DOI 能解析但题名/作者/年份对不上 → **拒绝 reject**（张冠李戴或著录错误）。
- 已撤稿 → **拒绝 reject**。
- 双库查不到 → **待人工 needs human review**，不判虚构（须人工查出版社页等
  来源后定性）。Not found is never automatically judged fabricated.

## 网络与缓存 / Network and cache

直连 `api.crossref.org`、`api.openalex.org`、`export.arxiv.org`，带 mailto、
限速 0.25 秒/请求，结果缓存到本地 `cache/`（已 gitignore），重跑不重复
请求。删掉 `cache/` 可强制刷新。

## 验收结果 / Acceptance results (2026-12-24)

验收集 `test_set.json`：25 条真文献 + 5 条假引用（编造 DOI、张冠李戴、
错作者错年份、无 DOI 编造题名、Lancet 撤稿文）。
**真文献 25/25 通过；假引用 0/5 通过（拒绝 3、待人工 2）。**
原始结果见 `results.json`。

Test set: 25 real references + 5 fabricated ones (invented DOI, mismatched
title, wrong author/year, invented title without DOI, a retracted Lancet
paper). **Real: 25/25 pass. Fabricated: 0/5 pass (3 rejected, 2 sent to
human review).** Raw output in `results.json`.

已知边界：部分真文献题名由 CrossRef 返回题名回填（`test_set.json` 中
`title_backfilled: true` 已标注），这部分只验了 DOI↔作者↔年份一致；
不在 CrossRef/OpenAlex 覆盖内的文献（如部分中文文献）会判待人工。

Known boundary: some real-reference titles were backfilled from CrossRef
(marked `title_backfilled: true` in `test_set.json`), so those entries
verify DOI↔author↔year consistency only. Literature outside CrossRef /
OpenAlex coverage is sent to human review rather than judged.

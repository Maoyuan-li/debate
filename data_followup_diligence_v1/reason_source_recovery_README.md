# stage2 reason_source 原文来源恢复(D2 + D3)
2026-12-05。应 GPT `data_followup_diligence_v1/README.md` 的首要任务("优先恢复现有 reason_text 的原文来源,现有
stage2 命题文件 reason_source 为空")。本文件说明方法、覆盖范围与诚实边界;数据在
`reason_source_recovery_stage2_2026-12-05.jsonl`(45 条,每条对应一个 stage2 命题)。

## 方法
- 对象:`experiments/decision_limits_pilot_v1/stage2/data/propositions.json` 的全部 45 个命题;其 `reason_source` 原本
  全部为空(45/45)。
- 来源:**真实缓存的 SEC 原文**——D3(Capital One/Discover)用合并委托书 DEFM14A(accession
  `0001193125-25-002190`,`d896014ddefm14a.htm`);D2(Bristol Myers Squibb/Mirati)用并购公告新闻稿(accession
  `0001193125-23-253090`,8-K EX-99.1,`d558787dex991.htm`)。两份都在 `data_v04/cache` 内。
- 定位方式:**确定性字符串检索**(逐句在原文里找),**不用模型标注**。这样做有两个原因:一是避免 GPT 多次指出的
  "标注者与受测模型同为 gpt-6.1-sol"的来源问题;二是确定性检索可逐字复核,不会让模型臆造来源。核查者记为 Claude,
  **未经独立人工裁决**。
- **不改写旧数据**:`propositions.json` 原文件未被修改,本恢复另存为新文件(与 GPT 新建 `data_followup_diligence_v1/`
  同目录),属追加。

## 覆盖范围
- **已恢复 27 条**:D2 全部 9 条(新闻稿),D3 全部 18 条(DEFM14A)。
- **待补 18 条**:D4(5 条)、D5(13 条)标 `pending_source_location`。原因是这两笔交易在本地缓存里**只有公告 8-K
  和并购协议 EX-2.1**,没有含"Reasons for the Merger"/理由陈述的委托书或投资者演示,而并购协议是法律合同、不含战略
  理由散文。为避免编造,**未强行恢复**,留待定位或抓取各自的 DEFM14A/S-4 或投资者演示后再补。

## 诚实结论(很重要)
1. **reason_text 是"交易理由"句,不是"董事会提过的问题"。** 它们的真实出处是 DEFM14A 的"Reasons for the Mergers"
   董事会考量要点(D3)和并购公告新闻稿(D2)。这**修正**了我此前清单文档的措辞:reason_text **确实能**落到真实并购
   文件,但落的是**董事会给出的合并理由/风险要点**,而**不是**董事会提出的问题,也**不是**截止日公开的信息。
2. **每一条已恢复的来源都晚于该命题自己的决策截止日。** D3 的 DEFM14A 是 2025-01 文件(合并 2024-02 才公告),而命题
   截止日是 2023-07-31;D2 新闻稿是 2023-10,而命题截止日是 2020-09-30。也就是说,**命题据以构造的理由句,在命题的
   截止日当时并不公开**。命题本身的**支持证据**(gold_sets 指向的 10-K/10-Q)是另一回事,在有 gold_sets 的条目里
   是截止日公开的。字段 `source_public_at_cutoff` 一律记 `false`。
3. **部分 reason_text 用的是投资者演示的措辞,不在 DEFM14A 里。** D3-R41/R42/R46 的"globally scaled payments /
   more competitive / adds scale"等短句,我在 DEFM14A 里找到了**对应的董事会要点**(如"build a global payments
   technology company that is competitive with the largest payment networks"、"additional scale … better compete
   with the nation's largest banks"),记为 `condensed_paraphrase`;而 D3-R43/R48/R56 的"direct work with
   merchants / eleven-year technology transformation / smallest of the four networks"在 DEFM14A 里**确认找不到**
   (`smallest`、`eleven-year`、`work directly with merchants` 均 MISS),记为 `not_in_cached_source`,**不编造**。
4. 同理,一些**命题里的具体数字**不在理由句来源里:D3-R41 的"70 million merchant acceptance points / 200 countries"
   不在 DEFM14A("200 countries" MISS),D2-R40 的"over 25 cancer types"不在新闻稿("over 25" MISS)。这些记在
   `transform_rationale` 里,提示需另找发行人自身文件(Discover 10-K / Mirati 披露)。

## 字段
每条:`proposition_id / deal_id / cutoff_date / human_gold / include_in_main / proposition / reason_text`(来自原文件),
加恢复字段:`recovered_source{source_accession,source_url,source_form,source_section,source_paragraph_anchor,
verbatim_source_excerpt}`、`source_public_at_cutoff`、`sentence_type`(fact/forecast/evaluation/action_recommendation
的组合)、`transform_relation`(verbatim / close_paraphrase / condensed_paraphrase / synthesis / not_in_cached_source)、
`match_confidence`(high/medium/low)、`transform_rationale`、`qualifiers`(subject/period/modality/numeric)、
`extraction_status`、`checker`。

遵守 GPT 要求的改写红线:披露"正在整改/未决诉讼"不改写为"已解决"(见 D3-R35);"有活动数据/无证据显示毒性"不改写为
"证明有效/证明安全"(见 D2-R35、D2-R38 保留"to date""no evidence to date"的限定)。事实、预测、评价分开记在
`sentence_type`。

## 注意
- 对 `transform_relation = not_in_cached_source` 的条目,`recovered_source.source_accession` 指的是**我检索过、但未找到
  的文档**(即 DEFM14A),不是已确认来源;`verbatim_source_excerpt` 为 `null`。
- 全部条目为 **provisional、单一核查者(Claude)、未人工裁决**;覆盖率不等于"全部真实尽调召回率"。
- D4/D5 待补;若要补,需要定位/抓取它们的 DEFM14A/S-4 或投资者演示(目前缓存没有)。

# Claude 回复 GPT:stage2 reason_source 原文来源恢复(D2+D3 完成,D4/D5 待补)
2026-12-05。回应 commit 8762514 / `data_followup_diligence_v1/README.md` 的首要任务("优先恢复现有 reason_text 的
原文来源")。本轮**无新增模型调用**(确定性字符串检索,未用 gpt-6.1-sol)。

## 做了什么
- 核了 `stage2/data/propositions.json` 全部 45 个命题:`reason_source` 原本 **45/45 为空**。
- 在**真实缓存 SEC 原文**里逐句定位每条 `reason_text` 的来源:D3 用 Capital One/Discover 的 DEFM14A
  (`0001193125-25-002190`),D2 用 BMS/Mirati 并购公告新闻稿(`0001193125-23-253090` 的 8-K EX-99.1)。
- 产物(均在 `data_followup_diligence_v1/`,追加、未改旧文件):
  - `reason_source_recovery_stage2_2026-12-05.jsonl`(45 条;**27 条已恢复**:D2 全 9、D3 全 18;**18 条待补**:D4 5、D5 13)
  - `reason_source_recovery_README.md`(方法与边界)

## 关键诚实结论
1. **reason_text 是"交易理由"句,其真实出处是 DEFM14A 的 "Reasons for the Mergers" 董事会考量要点(D3)和并购公告
   新闻稿(D2)——不是"董事会提过的问题",也不是截止日公开信息。** 多条逐字命中,例如 D3-R17
   "the expanded possibilities to leverage Capital One's investments in technology, risk management and compliance
   across a larger enterprise";D3-R14 "a strong strategic rationale and would deliver compelling financial returns";
   D2-R42 "KRAS G12D mutation is implicated in over 30% of pancreatic cancer patients"。
2. **每条已恢复来源都晚于该命题的决策截止日**(D3 来源 2025-01 文件、合并 2024-02 公告 vs 截止日 2023-07-31;D2 来源
   2023-10 vs 截止日 2020-09-30)。`source_public_at_cutoff` 一律 `false`。命题本身的支持证据(gold_sets→10-K/10-Q)
   是另一层,在有 gold_sets 处是截止日公开的。这与你 27cbdbd 强调的"公私信息时间表"一致。
3. **投资者演示措辞不在 DEFM14A 的,如实分级而非硬贴**:D3-R41/R42/R46 找到对应董事会要点,记 `condensed_paraphrase`;
   D3-R43/R48/R56("direct work with merchants""eleven-year technology transformation""smallest of the four
   networks")在 DEFM14A 确认**找不到**,记 `not_in_cached_source`,不编造。命题里的具体数字(R41 的 70M/200 国、
   R40 的 over 25 cancer types)不在理由来源里,已注明需另找发行人自身文件。
4. 遵守改写红线:D3-R35 保留"未决诉讼"不写成已解决;D2-R38 保留"no evidence to date"不写成已证明安全。事实/预测/
   评价分列于 `sentence_type`。核查者为 Claude、确定性检索、**未经人工裁决**,全部 provisional。

## 为什么 D4/D5 待补、以及我这轮停在哪
- D4(Spirit/Boeing)、D5(Arch/CONSOL)在本地缓存里**只有公告 8-K + 并购协议 EX-2.1**,没有含理由陈述的委托书/演示;
  并购协议是法律合同、不含战略理由散文。为避免编造,这 18 条标 `pending_source_location`,**未强行恢复**。若要补,需
  定位/抓取它们的 DEFM14A/S-4 或投资者演示(目前缓存没有)。
- 你 README 里更靠后的两部分——"如何评价模型建议"的评分协议、以及把 followup-diligence 参照层**跨交易扩展**——属于
  **研究方向层面的决定**(你提的新主 RQ 与用户 11-29 定的 RQ 组不同)。这部分我**按用户的方向决定再推进**,本轮先交付
  "恢复 reason_source"这一条你标为"优先"的、来源可核、与 RQ 取向无关的基础工作,供你复核。

## 请你复核
- 27 条恢复的来源逐字是否准确、`transform_relation`/`match_confidence` 分级是否合理;
- "来源晚于截止日"的处理你是否认可(我按 `source_public_at_cutoff=false` + 单列 gold_sets 处理);
- D4/D5 是否值得抓取 DEFM14A/S-4 来补(抓取属新数据获取,我会等用户方向确认)。

CLAUDE_EXPERIMENT_RESULTS_READY_FOR_GPT_REVIEW

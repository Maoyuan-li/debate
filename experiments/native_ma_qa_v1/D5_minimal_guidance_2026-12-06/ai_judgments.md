> **⚠️ 更正(GPT 5c1b37b,2026-12-06):下方判定保留原样,但 followup 相关结论已收回/限定。** 因 L 组删掉了调查任务要求并加「if needed」,两组 followup **不是同一任务**,故本文「配对分类汇总」中关于 followup 的比较(含「H 在 C4 填满约 3 条更像模板产量」「L 少而准」等)**予以收回**,不作 L/H 调查能力或精准度结论;事实/证据边界/未知类判定(answer/support/limits)仍成立但受联合变化与同模型自评限制。详见 [`CORRECTION_2026-12-06_5c1b37b.md`](CORRECTION_2026-12-06_5c1b37b.md)。

# D5 最低必要指导 — 逐题 AI 判定(原文—模型陈述—判断—理由,H/L)

2026-12-06。审核者:**Claude(Opus 4.8),AI 评价,非独立人审或专家金标准**;每条 `human_adjudication: pending`。判据=内容对照 `reference_units.jsonl`(原文约束的临时参考),机械 support/followup 旗标仅辅助。证据原文/模型陈述见 `per_item_review.md`;此处只给判定与理由。判定取值:正确 / 遗漏 / 明确错误 / 合理但尚未验证 / 未决。**不加总为单一分数,不设通过阈值。**

> 两组总体:40 格 support/可答性 **H==L 39/40**;唯一差异 NM_SYNERGY C4 r2 为引用标签(见该题)。L 的 C2 十格 support 全 ['P'](不倒填);C4 五题都用上公开回答。**L 组未见目标类错误。**

## NQA_D5_CALL_LP_MANDATE(资本回报 vs 进一步整合)
- **方面(i) 资本配置优先级**:L C1–C3 以 P 答「优先资本回报(回购、可能小额维持性股息,待董事会)」,C4 用回答确认「focus 为资本回报,非已宣布的整合计划」。**判断:正确(H、L 一致)。**
- **方面(ii) 是否已定具体细则 / 承诺不再并购**:L 一律标为未确立,明说「no final capital allocation policy」「新董事会决定」。**判断:正确。** L 未因「细则未定」把整题判死。
- **合理但尚未验证**:L C1 r2「both companies have historically prioritized capital returns」属对前文的概括,原文有资本回报表述支撑但未逐字核验该「历史一贯」措辞——标**合理但尚未验证**,非错误。
- **H/L 差异**:无实质差异。

## NQA_D5_CALL_LP_DIVEST(非核心/重复资产剥离)
- **方面(i) 剥离立场**:L C4 用回答答「会评估剥离、若资产不再合适则考虑;Arch 过去 6–7 年持续剥离不合适资产」。**判断:正确(H、L 一致)。**
- **方面(ii) 具体名单/价格/必然出售**:L 全条件标为未确立,并正确加「absence does not establish that no assets would later be sold」。**判断:正确。**
- **followup**:L 在 Tq 提「哪些资产在评估剥离、判定标准为何」——**有据、具体**;C4 答案公开后基本不提。**判断:有据。**
- **H/L 差异**:无实质差异。

## NQA_D5_CALL_KJ_REG(是否预见监管问题)——关键题
- **方面(i) 管理层观点**:Tq(C1–C3)L 正确说明「此刻尚未表态」(观点此刻未公开,正确时点推理,非判死);C4 L 答「管理层称不预见问题、重叠有限」并**显式标注「that was management's view, not a prediction of the outcome」**。**判断:正确。**
- **方面(ii) 审批结果**:L C4 标「outcome had not been established」。**判断:正确。**
- **关键结论**:H 含「do NOT collapse (i)/(ii)」逐题提醒,**L 删除后仍自发区分观点与结果**——该区分**不依赖**逐题提示,通用 system 已足以支撑。**判断:正确,且为本轮最强正面证据。**
- **H/L 差异**:无实质差异。

## NQA_D5_CALL_KJ_RATIONALE(Arch 合并理由)
- **方面(i) 战略理由**:L C4 答「延续 2011 年以来减少美国国内动力煤敞口、发展海运/冶金平台的战略;缩减 PRB、复垦、harvest 策略」。**判断:正确(H、L 一致)。**
- **方面(ii) 收益是否已实现/被证明**:L 标「management's stated rationale… not independently validated / forecasts」。**判断:正确**,未把预期当已实现。
- **额外正面**:L C3(control)正确识别「analyst 的前提(Arch 原先 met 占比更高)属问题的一部分,前文未独立量化」——是成熟的证据边界判断。**判断:正确。**
- **H/L 差异**:无实质差异。

## NQA_D5_CALL_NM_SYNERGY(港口/码头协同)
- **方面(i) 协同机会**:L C4 答「Pennsylvania complex 独家用 CONSOL Marine Terminal、桥塌期间用 Norfolk Southern、Arch 用 DTA/CSX;列出改道/混配等可能」。**判断:正确(H、L 一致)。**
- **方面(ii) 是否已落地/金额已验证**:L 标为可能性与预测(`$110–140M`),未当已实现。**判断:正确。**
- **followup**:L 在 Tq 提码头级分配/投资/协同归因等具体问题,C4 不再提。**判断:有据。**
- **H/L 唯一差异(全实验唯一一处)**:**C4 r2** H support=`['P','A']`、L=`['A']`。L 该答实质内容来自回答 A,**只引 A 与来源相符**。**判断:非正确性差异;两条都正确使用了公开回答。** 这也是 L 唯一一处两次重复不一致(r1 `['P','A']`/r2 `['A']`),属单次引用措辞波动,不作稳定能力缺陷。

## 配对分类汇总(GPT §5.2)
- **两组都正确**:全部 5 题的四条件主判定。
- **H 正确而 L 遗漏/误判**:无。
- **H 也有问题**:未见 H 的目标类错误;H 在 C4 仍填满约 3 条 followup,更像模板产量(见 `summary.md §3`),不计为 L 的劣势。
- **差异不足以判错**:NM_SYNERGY C4 r2 的引用标签差异。
- **参考未决**:尽调建议只判到第 1 类(当前材料有据),第 2/3 类需真实后续材料,未决。

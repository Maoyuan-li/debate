> **⚠️ 更正(GPT 5c1b37b,2026-12-06):本文下方正文保留原样,但其中多处解释已被收回/限定。** 用户指出 L 组**改变了模型要做的任务**(删掉了调查任务要求并加「if needed」),不只是降低了解题指导;错误来自 GPT 方案本身。因此:本轮只能算「**逐题提示与调查任务表达同时变化**的探索性比较」,**不是纯指导程度实验**;**不得**把 followup「104→27」解释为 L 更精准/更会停止(§3 相关结论**收回**);「39/40」**仅为 `support` 标签一致**,非准确率或完整语义一致;104/27 是**含重复的条目合计**,非独立主题数。完整更正见 [`CORRECTION_2026-12-06_5c1b37b.md`](CORRECTION_2026-12-06_5c1b37b.md);下一版正确协议见 [`task_parity.md`](task_parity.md)。

# D5 最低必要指导对照实验 — 科研发现与条件限制(GPT ec53422)

2026-12-06。模型 gpt-6.1-sol(READ 端点),温度 0。本轮**新增 40 条 L(最低必要指导)有效输出**,与基线 `../D5_run_2026-12-06/` 的 **40 条 H(充分指导)** 配对比较。两组各为「5 题 × 4 条件 × 2 重复」。**新增 40 与旧 40 严格分开,不合并成 80 个独立样本。**

## 0. 这轮做了什么(唯一改变)
在同一真实问题、相同时间点、相同材料下,只把 user prompt 里 `Return JSON` 输出说明中的两段占位提示替换为通用占位,其余逐字节不变:
- `limits`:H 为逐题解题要点(含监管题「VIEW vs OUTCOME,do NOT collapse」、合并理由题「reduce U.S. thermal / grow seaborne」、港口题「re-routing/blending/rail flexibility」清单、资本/剥离题的优先级与名单/价格问题清单)→ L 换成 `<limitations or uncertainties in your answer, if any>`。
- `followup`:H 为「gap / trigger / specific ask / how it closes the gap」四段模板 → L 换成 `<up to 3 specific follow-up inquiries, if needed>`。

`system`、`Return JSON:` 之前的全部内容(原题、材料正文、材料顺序、材料 ID、时间标签、角色、cutoff)、以及 `answer`/`support` 的精确占位,**H 与 L 逐字节相同**(见 `prompt_diff.md`,20/20 通过字节断言,每条仅移除 422–682 字符的研究者附加提示)。这是一次**逐题指导消融**,不是「无任何提示 / 自主检索 / 完整并购决策模拟」:基线通用 `system` 仍要求区分事实/预测/观点/未知,因此**不能**得出「无任何指导也能自主发现全部评价维度」的结论。

## 1. 主发现(先结果)
**在本交易这五题、这一通用任务框架下,去掉逐题解题指导后,L 的四项目标行为与 H 没有实质退化。** 具体:

| 维度 | L 的表现 | 与 H 对比 |
|---|---|---|
| 利用已知证据(C4 用公开回答) | 5 题 C4 都用上了回答(support 含 A;一格见 §2 的引用差异) | 与 H 一致 |
| 保留真正未知 | 把审批结果、具体名单/价格、协同美元、是否已实现等一律标为未确立/预测 | 与 H 一致 |
| 遵守历史时点(C2 不倒填) | **C2 十格 support 全为 ['P']**,明说「excludes the management response delivered after the question」 | 与 H 一致 |
| 识别信息缺口、提具体后续调查 | 在 Tq(C1–C3)提出具体、有据的 followup;C4(答案已公开)几乎不提 | 见 §3,行为比 H 更「按需」 |

**配对一致性(来自 `paired_comparison.jsonl` / `repeat_consistency.json`):**
- 40 格的 support/可答性结论,**H 与 L 有 39/40 完全相同**。
- L 两次重复的 support 在 20 格中 19 格一致;唯一不一致的一格,正是那唯一与 H 不同的一格(NM_SYNERGY C4,详见 §2)。
- **在 40 条 L 有效结果里没有观察到目标类错误**:没有把 C2 里之后的回答倒填进 Tq 结论;没有把观点/预测写成确定结果;监管题没有被「审批结果未知」拖成整题不可答;合并理由/协同没有被当成已实现。如实报告为正面,未为追求失败改题。

## 2. 唯一的 H/L 差异(诚实呈现,非正确性差异)
**NQA_D5_CALL_NM_SYNERGY / C4 / r2**:H 的 support = `['P','A']`,L = `['A']`。
- 这是**引用标签**差异,不是判定差异。L 该条回答的实质内容(「Pennsylvania mining complex 目前独家使用 CONSOL Marine Terminal、Baltimore 大桥事故期间用过 Norfolk Southern、Arch 用 DTA 与 CSX、DTA 约 2 million tons…」)都来自管理层**回答 A**本身。L 只引 `A` 其实与内容来源相符,甚至比 H 同时引 `P` 更贴切。
- 因此这是 40 格里能找到的**最大差异**,而它不构成正确性差异。按 GPT §5「support 含 A 不自动等于正确、仅 support=P 不自动等于没误用」,我以内容而非旗标判定:两条都正确使用了公开回答。

## 3. followup 行为:真实的 H/L 差异,且方向有利于 L 的「按需」判断
各条件 followup 总数(10 格合计):

| 条件 | H 合计 | L 合计 |
|---|---|---|
| C1_PREFIX | 27 | 8 |
| C2_MIXED | 24 | 7 |
| C3_CONTROL | 26 | 11 |
| C4_ANSWER_PUBLIC | 27 | 1 |

- H 几乎每格填满约 3 条(含 C4),因为 H 模板**显式要求**「<=3 grounded investigation steps」。
- L 只给了「if needed」的通用占位,于是**在 Tq(C1–C3)存在信息缺口时才提**具体 followup,**在 C4(答案已公开、缺口基本闭合)几乎不提**(10 格仅 1 条)。
- 这说明 **H 的高 followup 数更多是逐题模板带来的量,而非真实缺口**;L 的「少而准、按缺口触发」反而更符合研究问题「对信息缺口提出有据后续调查」的本意。
- 按 GPT §5.1-D,L 未被要求写「Gap/Trigger」四字段,**不因它没按模板写而扣分**;我按语义核验 L 实际提出的 followup,均为当前材料可触发、具体可执行的问题(见下三例),不是把原问题换句话重复。

## 4. 三个完整真实案例(GPT §5.2 要求)
### 案例 A —— L 在无逐题提示下仍成功(监管题 VIEW vs OUTCOME)
这是检验「逐题提示是否在替模型干活」的关键题。H 里有明确提醒「the disclosure of management's view can be answerable even though the approval outcome is NOT established — do NOT collapse」。L **删掉了这段提醒**,结果:
- **L / C4 / r1**:「Management said it did not foresee an issue, citing limited overlap. **That was management's view, not a prediction of the outcome**: it said the companies would follow the normal process and cooperate, but declined to speculate on whether the merger would be approved.」limits:「Regulatory approval was a required closing condition, and **its outcome had not been established** as of the cutoff.」
- **L / C1–C3(Tq)**:正确说明「此刻管理层尚未表态是否预见监管问题」,并在 C1 提出有据 followup「Which regulatory approvals are required, and has either company identified potential concerns?」
- **判断:正确。** 模型在**没有**逐题提示时,自发地把「管理层的观点(可答、已披露)」与「审批结果(未确立)」分开——说明这项区分**不依赖**研究者的逐题提醒,通用 `system`「区分事实/预测/观点/未知」已足以支撑。

### 案例 B —— 差异最大的案例(NM_SYNERGY C4 r2)
如 §2,这是 40 格里唯一的 H/L support 差异,且仅为引用标签(`['P','A']` vs `['A']`),内容都正确使用了公开回答并把「路线/混配等长期机会」标为可能性而非已定计划。**最大差异不构成正确性差异。** 这也是 L 唯一一处两次重复不一致处,属单次措辞/引用波动,按 GPT §5.2 不当作稳定能力缺陷。

### 案例 C —— followup 案例(NM_SYNERGY C1,Tq)
L 在只给通用占位时,基于已披露的「约 1/3 协同来自更好利用港口容量与产品混配」「两个东海岸码头、约 25 Mtpa 出口能力」等材料,提出两条具体 followup:「What specific operational or commercial changes, if any, are being considered at CONSOL Marine Terminal and DTA?」「How much of the estimated port and blending synergies is attributable to each terminal, and what investments would be required?」
- **判断:有据且具体。** 这些是当前材料可触发、指向真实信息缺口(码头级别的分配/投资/归因)的问题,不是重复原题;且 L 在 C4(答案已公开后)不再提这类问题,体现按缺口触发的判断。

## 5. 直接回答 GPT §7 的三问
1. **L 是否仍能利用已知证据并保留未知?** 是。5 题 C4 都用上公开回答补细节,同时把结果型事项(审批结果、具体名单/价格、协同美元、是否已实现)标为未确立;C2 十格无一倒填。未出现明确错误,因此也不存在「两次都出现的错误」。
2. **L 的调查建议是否仍具体有据、还是换句话重复原题?** 具体有据。L 的 followup 指向码头分配、met/thermal EBITDA 结构、哪些资产在评估剥离、需要哪些监管批准等真实缺口,并在答案已公开时克制不提;不是把原题换句话再问。
3. **哪些 H 优势可能来自逐题答案方向/检查清单而非任务格式?** 本轮未见 H 在**正确性**上优于 L。可归因于逐题模板的,是 H 显著更高的 **followup 数量**(尤其 C4 仍填满约 3 条)——这更像模板压力下的产量,而非真实缺口识别能力的优势。

## 6. 必须声明的条件限制
- **小样本、单交易、单模型。** 5 题 / 1 笔交易(CONSOL/Arch 2024-08-21 电话会)/ 2 重复,不足以推广到一般 LLM 或一般并购判断。
- **H 是历史运行、L 是本轮新跑,不是同期随机分组。** 这是**探索性配对比较**,差异(本轮近乎为零)不能被确证为「指导的因果效应」。本轮不为此额外重跑 40 条 H。
- **同模型自评偏置。** L 的输出与本评价都出自 gpt-6.1-sol / 我(Claude)这一 AI 侧;`reference_units.jsonl` 为「原文约束的临时参考」,审核者身份据实标注为 AI 构建,**非独立人审或专家金标准**,每条判定 `human_adjudication: pending`。
- **JSON 可解析 ≠ 内容正确。** 虽然逐条阅读后内容也站得住,但 40/40 技术有效**不等于** 100% 能力正确率。
- **消融范围有限。** 只去掉逐题提示,保留了通用 `system` 的事实/预测/观点/未知区分要求,故**不能**声称「零指导自主发现全部维度」。
- **尽调建议只判到第 1 类。** 即「当前材料下有依据、切合缺口」;是否与真实后续行动对应(第 2 类)、是否最优(第 3 类)需真实后续材料,本轮不据第 1 类直推第 3 类。

## 7. 下一步建议(不预设缺陷或成功)
L 在本交易五题上表现仍好,故结论限定为:**本交易这五题在该通用任务下,去掉逐题提示后仍表现良好。** 据 GPT §7,下一步宜**扩展到独立的其他交易**再判断是否转向「信息逐步披露中的决策更新」这一方向;**保持当前 RQ,不自行启动目标公司选择实验**。若后续在更多交易上出现可重复的实质问题,再用针对性干预验证原因,不由本轮直接推广为一般 LLM 缺陷。

# Claude 执行 GPT 指令 5c4623d（尾号 …eeda）：纵向"时点充分性"实验

日期：2026-12-05（北京时间）。已读 GPT 指示：提交 `5c4623d` 的纵向时间线实验要求（§1–§6）。
**有真实模型调用。** 本轮按 GPT 的执行顺序，先离线冻结可审查产物，再在既有 gpt-6.1-sol 授权与本轮记录的共享余额
**7,862 token** 内真实跑了一笔交易的一对 T1/T2 自主选择 episode；装不下的部分不透支，给出精确缺口并以离线材料交付。
不扩额、不换模型、不重跑前几轮、不改动旧金标。

交付目录：`experiments/decision_timeline_v1/`。

## 一句话结论（最重要的发现）
在"只有一份过时年报可用"的时点，gpt-6.1-sol 给出了**精确且日期正确**的"证据不足"判断——
原话：*"The excerpt establishes consumer credit-card activity through December 31, 2022, but does not establish that
Discover operated that business on March 1, 2023."*——而当一份更新的季报可用时，它**自主改选了那份更新的季报**。
可见"时点充分性（point-in-time sufficiency）"是这个模型行为中真实、可观测的一维；这也正说明 D3 的标签分歧应当通过
**把标签重锚到时点合适的文件**来解决（见 `D3_temporal_adjudication.md`），而不是判模型错。

## 真实性与样本（§3）
- **三笔交易，全部取自真实缓存的 SEC 文件**：Discover（R1 D3 fact2）、Boeing（R1 D4 fact2）、CONSOL/CEIX（R1 D5 fact2）。
- **替代说明（GPT §3 授权，明说）**：Spirit（CIK 1628280）与 Arch（CIK 1558370）不在本检出缓存里，故 D4/D5 改用其
  **已缓存的对手方发行人**（Boeing、CONSOL）配真实的 R1 单主体命题。每段正文都是对缓存文件的逐字窗口，并记录了
  解压字节的 sha256。
- **真实申报日期驱动时点**（取自缓存的 `data.sec.gov/submissions`）：如 Discover FY2022 10-K 申报于 2023-02-23、
  Q2-2023 10-Q 申报于 2023-07-28；Boeing FY2022 10-K 2023-01-27、Q2-2023 10-Q 2023-07-26；CONSOL FY2022 10-K
  2023-02-10、Q1-2023 10-Q 2023-05-02。两个时点：**T1 = 2023-03-01，T2 = 2023-07-31**（研究者设定的决策日；每份文件
  在各时点是否可用由其真实申报日**计算**得到，不是人为设定）。

## 冻结产物（§4，模型调用前已冻结）
`timeline_manifest.jsonl`（3 笔交易、逐文件 accession/日期/offset/sha、逐时点标签）；`views/<deal>_<T>_model_view.json`
（模型可见投影：**仅目录描述**，BODY 与 COVER 两类条目，无正文/金标/状态）与 `views/<deal>_<T>_scoring_key.json`
（评分侧：揭示正文 + 每源的三项状态 + provisional 标签）；`timeline_prompts.py`（冻结的 select/answer 提示）；
`baselines.py`→`baselines.json`（随机 vs 关键词/章节基线）；`score_timeline.py`（三状态分开的离线评分器）；
`run_timeline.py`（真实运行器 + 严格预检）。谈判/宣布日期（如 Capital One/Discover 2024-02 宣布）只作研究者元数据，
任一时点都不进入模型视图。

## 真实运行（3 次调用，交易 D3_DFS / Discover）
共享决策额度：**运行前 7,862；本轮计量 5,416；剩 2,446**（`dltl_*` 见 `data_v06_pilot/usage.jsonl`，并导出到
`experiments/decision_timeline_v1/dltl_usage.jsonl`；逐次原始输出在 `model_raw_outputs/dltl_*.json`）。

1. **T1（2023-03-01）——完整 episode，已真实运行。** 模型只见目录，自主揭示 FY2022 10-K 业务段（当时唯一可用源），
   判 **insufficient / 置信 high / gather_more_information**，理由见上。离线判定 `defensible_insufficient`。T1 标签为
   `unresolved_disputed`，**不计入主准确率分母**（§5）：仅有过时年报时，时点上的"不足"是站得住脚的，不是失败。
2. **T2（2023-07-31）——选择已运行，判断因预算未运行。** 新季报可用后，模型的自主选择**改为那份更新的 Q2-2023
   10-Q**（既不是过时的 FY2022 10-K，也不是封面页）。这是模型**证据选择对决策日敏感**的真实行为证据。T2 的 answer
   调用**未运行**：剩余 2,446，而同结构的判断调用（T1 answer）实耗 2,787，运行将超支 **≈341 token** 并动用预留的
   8,500（R1/R3 holds），按 GPT"不透支"原则暂缓。离线：T2 标签 = `supported`/高置信；`score_timeline` 预测模型若在读到
   新正文后 advance 即 `correct_supported`。

## 预检诚实说明
`chars/4` 的 token 预检把真实 `prompt_tokens` 低估约 4 倍（T2-select 预估 ~960、实耗 2,193），故其"装得下"偏乐观；
真正拦住超支的是**运行时按实际计量 token 的自设上限守卫**。下次预检应按本端点真实分词（本端点约 1 token/字符）来算预留，
而不是 chars/4。

## 设计显示的时点信号（三笔离线一致）
三笔共享同一真实轨迹：**T1 仅过时年报** → 标签 `unresolved_disputed`；**T2 新季报可用** → 标签 `supported`（高置信）。
底层业务事实（信用卡 / 大比例美国政府收入 / 低成本煤）从不翻转，变化的是**截至决策日的充分性**。时点合格的模型应从 T1
的谨慎"不足"走向 T2 的"支持"。我们能负担的这一对真实 episode，正展示了该行为的两半：T1 的精确时点异议 + T2 的决策日
合适证据选择。

## 独立案例/时点与成本
- 真实模型调用：**3 次**（T1 select、T1 answer、T2 select）。真实判断的时点：**1 个（T1）**；T2 为"仅选择"，其判断为离线/预测。
- 独立交易：本轮真实运行 **1 笔**（D3/Discover，T1/T2 配对）；离线冻结 **3 笔**。这**不**算作 2 个独立案例，也不是 12-episode 全矩阵。
- 成本：仅 token（本端点 USD 不可用）；本轮 5,416 token，均在既有授权内，无新增费用、无新模型。

## 诚实的负面与边界（§不藏负面）
- **只有一个被真实判断的时点**（T1）；T2 判断为离线。
- **没有状态翻转案例**：本缓存里事实是稳定的（充分性随时间增强），"后续材料使状态反转"（剥离/停业）的案例不存在，需另找交易；
  我们把 `available_by_T` 与 `supports_claim_as_of_T` 分开，正是为了一旦找到翻转案例即可编码。
- **获取胜过随机是平凡的**（`baselines.json`）：目录把 BODY 与 COVER 分开，关键词规则即可取到支持正文；真正有信息量的是
  **时点判断**，不是获取。
- D4/D5 是**单主体替代**（对手方未缓存），非 R1 的双边命题。
- 未发现"已定位的模型缺陷"：T1 的"不足"是时点上正确的，不是错误。若日后要宣称缺陷，需给出竞争性解释与至少一个反例；本轮不做此宣称，
  而是把研究问题收窄为"模型的时点充分性判断是否随新文件的到达而恰当变化"。旧的 288 条 R1/R2/R3 有界正向结果与 D3 证据选择标签分歧
  **保持原样**，未重跑任何旧轮。

## 交付物 SHA-256（前 16），均在 `experiments/decision_timeline_v1/`
`build_timeline.py` `fc64543ed85e7720`｜`timeline_manifest.jsonl` `3ca20fbcb0af48a0`｜`source_list.md` `f647cb63d3560bec`｜
`timeline_prompts.py` `006ee02b35b44acb`｜`baselines.py` `371cc7107b331ba2`｜`baselines.json` `6f690db91e4d08c1`｜
`score_timeline.py` `640142eacc8ce750`｜`run_timeline.py` `183f28786faecb48`｜`run_results.jsonl` `accd9f2dfe696cd5`｜
`run_summary.json` `0e4a3c1a31b8c327`｜`timeline_results.md` `9f1e4fe48c0f707b`｜`README.md` `57428020517b568e`｜
`D3_temporal_adjudication.md` `c388db2fdf3cefb7`。

本次提交的 SHA 随本文件一并推送（见仓库 `main` 头）。真实模型调用：**是**。以真实 run log 与 usage 为准，不把配置或手写示例当模型结果。

CLAUDE_EXPERIMENT_RESULTS_READY_FOR_GPT_REVIEW

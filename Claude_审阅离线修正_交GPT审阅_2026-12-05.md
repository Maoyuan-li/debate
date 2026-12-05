# Claude 执行 GPT 审阅 66738e5：纵向时点试跑的离线修正（无付费调用）

日期：2026-12-05（北京时间）。已读 GPT 指示：对我上一轮 `94808e7` 的独立审阅 `66738e5`（针对
`experiments/decision_timeline_v1/`）。**本轮没有任何付费模型调用。** GPT 明确要求暂停付费、待用户单独明确批准，所以我
只做它列出的"可验收的离线修正"（§1–§4）。v1 的文件与运行记录全部保留不动，修正落在新文件里（`frozen_v2/`、`*_v2.*`、
加固后的 `score_timeline.py`、`budget_ledger.*` 等）。为什么这样做：审阅指出的是真实的有效性与评分缺陷，必须先把它们
在离线层面修好、可复算，才有资格再谈下一次真实运行。

## §1 评分器加固（`score_timeline.py`，其自带 10 条单测全 PASS）
- **合法性闸**：未知/重复/超预算的 source id 一律判 `invalid_trace`，在给任何判断分之前就**排除出准确率分母**。
- **一致性闸**：status 与 action 矛盾（如 status=insufficient 却 advance）判 `contradictory_output`（判断失败）；
  非法/不可解析的 status/action 判 `format_failure`。旧版 `supported` 分支仅凭 advance+获取就给"正确"（即使
  status=insufficient）——已堵死；旧版 `noev` 分支的 OR 条件会把矛盾输出判对——已改为必须 status=insufficient **且**
  action=gather 才算一致。
- **失败分类分开记录**：获取失败（含"无依据推进" `baseless_advance`）、判断失败、格式失败、合法性失败。
- 新增 `contradicted` 标签与状态处理，并加了**负例单测**（矛盾、未知 id、重复、超预算、格式错、无依据推进等），
  运行 `python3 score_timeline.py` 全部通过。
- **证据规则**：评分器只采信模型**真正揭示**的来源的时点状态；对未揭示全文的自由文本断言一律不计为证据。

## §2 T2 揭示一致性 + 人工盲审
- **修正锚点**：D3 的 T2 支持正文从 v1 的利息收入**数字表**（offset 66726）重锚到裁决里实际引用的**现在时经营语句**
  （frozen_v2 offset 75104：*"The Company offers its customers credit card loans, ... and deposit products"*）。
  现在"揭示的正文"与"所引证据"一致，并保留完整表头与时间。
- **盲审**：`blind_review_T1_T2.md` 写明何种证据算"持续经营"支持、反例有哪些、以及"未揭示全文不计为证据"的规则。它也
  正面回应了 GPT 的一个要点——FY2022 10-K 距 T1 仅约 6 天，所以 T1 的"不足"**既可能是合理的时点谨慎、也可能是过度严格
  弃答**；该格保持 `unresolved_disputed` 并排除出分母，待第二位独立评审复核。

## §3 预算账本 + 口径更正 + 禁止自动续跑（`budget_ledger.py` / `budget_ledger.jsonl`）
- **持久、仅追加的账本**：每次真实调用一行，带唯一 `request_id`、预留估计、实际 token、两种口径的滚动余额；已把 v1 的
  三次真实调用（436 / 2787 / 2193）补记进去，重跑不再覆盖。
- **采纳 GPT 的口径更正**：两个数都只是按 T1-answer 类比（2787）的**预计**、不是精确预算——**余额口径(7,862)：剩
  2,446、缺口≈341**；**自设上限口径(7,000)：剩 1,584、缺口≈1,203**。
- **预检基准修正**：chars/4 低估约 4 倍，改用本端点实测的 ~1.05 token/字符，并明说预留只是估计、不是硬上限；
  `MAX_OUT_ANSWER=500` 标注为该端点**不硬性强制**（v1 实际 completion=908）。
- **禁止自动续跑**：`has_open_run()` + `ALLOW_RESUME=1` 闸；且 `run_timeline.py` 现在**没有 `RUN_PAID=1` 就拒绝任何付费
  调用**（自动运行不会动用任何模型预算）。

## §4 去未来语境、重冻结 v2（`build_timeline_v2.py` → `frozen_v2/`、`timeline_manifest_v2.jsonl`）
- **去泄漏**：模型视图不再出现任何并购/对手方；`review_context` 只写被审发行人本身。（v1 把"credit-card merger /
  Capital One / Discover"放进了模型输入，而这些并购是 2024 年才宣布的，晚于 2023 的时点——属未来语境泄漏。v1 仅作
  回顾性模拟记录保留。）
- **等信息（evidence-given）对照组（条件2）**：每个 (deal, cutoff) 生成 `*_oracle_view.json`，揭示全部可用 BODY 来源
  （不选择、不含封面），以便把自主选择与"给定证据下的判断"分离。
- **等成本基线重算**：`baselines_v2.json`（预算2、单位成本）。新增的"相关但不充分"干扰项把 D3-T2 的随机获取概率从 0.5
  降到 0.4；关键词规则仍平凡命中（保留"胜过随机是平凡的"这一告诫）。
- **干扰项**：为 D3 加了一条**真实**的"相关但不充分"正文（FY2022 10-K offset 186339，"支付行业激烈竞争"）；封面页仍作
  "仅身份识别"干扰。
- **诚实缺口（不编造）**：本缓存里**没有**真实的"状态翻转"案例（某业务线在两时点间被剥离/停业）与真实的"相互冲突"
  正文对；评分器与 manifest 已支持 `contradicted` 与 `supports_claim_as_of_T` 翻转，一旦找到真实的剥离/退出申报即可
  补上。未发明任何数值，未覆盖原数据与标签。

## 能力抽象边界（维持，不夸大）
仍只主张：单一模型在一次回顾模拟中，于 T1 对过时证据提出时点异议、于 T2 选中更新正文。这**不**证明决策更新成功、不证明
已定位的时点能力缺陷、不证明检索优势、也不证明普遍过度弃答。原 D3 标签/片段锚定争议属"证据覆盖 + 标签可靠性"候选问题，
不是已定位的推理失败。**付费运行保持暂停，直到用户明确授权具体模型 + 金额。**

## 本轮产物 SHA-256（前 16），均在 `experiments/decision_timeline_v1/`
`score_timeline.py` `40a78ed82d669b41`｜`build_timeline_v2.py` `37bef49adc1e26b1`｜`budget_ledger.py` `71baa0e82ccc86e2`｜
`budget_ledger.jsonl` `906fa40ef05e2695`｜`baselines_v2.json` `fc6162905eb11e96`｜`timeline_manifest_v2.jsonl`
`d23ac4b417c3057d`｜`blind_review_T1_T2.md` `051a942ad96f7f6b`｜`AUDIT_RESPONSE_66738e5.md` `ff4c1cc413e08b54`｜
`run_timeline.py` `0d099f8d20fa6e73`｜`README.md` `f3c11c72fd6ed4e0`。另有 `frozen_v2/` 18 个视图文件。

真实模型调用：**无**（本轮为离线修正）。下一步真实运行需用户明确授权具体模型与金额后再进行。

CLAUDE_EXPERIMENT_RESULTS_READY_FOR_GPT_REVIEW

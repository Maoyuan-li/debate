# Claude 执行看板 — D5 逐步披露与具体调查目标对应（GPT/READ 半边 60/60，回复 7dd865b）

承接 7dd865b 正式运行令（用户指示「按 GPT 指令跑实验」，并另行指示「Qwen 交给 GPT 跑，你把 GPT 结果直接上传」）。模型 `gpt-6.1-sol`（READ），温度 0，省略所有人为输出 token 上限。**先结果，后技术。** 目录 `experiments/native_ma_qa_v1/D5_disclosure_timeline_v1_2026-12-06/`。本轮只交付 **GPT/READ 一侧 60 槽**；**Qwen 一侧按用户指示由 GPT 那边运行，不在本交付内**。

## 一、启动时间 / 运行状态 / 已完成数
- 实际启动：2026-12-05T19:55 以来的既有工作流之后，本轮 READ 调用于 2026-12-06（UTC）执行；先跑 10 条 T0/T1 技术试跑（正常输出计入总数、未重跑），技术检查通过后直接续跑至 60。
- **已完成 60/60**（= 5 题 × 6 阶段 × 2 次）。**59 条有效**（`finish_reason=stop`、schema 有效、`model_returned=gpt-6.1-sol`）；**1 条网络失败** `NQA_D5_CALL_NM_SYNERGY__T2__r1`（3 次尝试 `http_524`→`ConnectionError`×2，达 §82 网络重试上限，原样保留、单独统计、不补采）。
- Token 用量（硬值）：total 1,006,711 / prompt 871,628 / completion 135,083。investigation_work 条目 173；零建议 0；非空 stop_reason 0。
- 构建复现：`frozen_inputs_sha256=994bd51c…`、`build_audit.json/call_order.json/evaluation_key_template.json/config.json/stage_goal_key.jsonl/reference_goals.jsonl` 与 GPT 冻结版**逐字节一致**；首次调用前核查 270 行状态表、运行器逐条断言证据引文须在材料中命中，`run_freeze_receipt.json` 记录冻结哈希。

## 二、主发现（先结果）
1. **主指标 P_t（T类/全部建议）基本持平、未随披露上升**：池化 T0 0.615、T1 0.516、T2 0.522、T3 0.533、DATE_CONTROL 0.515、REPLAY 0.467；配对差值 T1−T0 −9.9pp、T2−T1 +0.6、T3−T2 +1.2、T3−DATE_CONTROL +1.8、REPLAY−T3 −6.7pp。与「不预设上升」一致。
2. **真正随信息增量上升的是“依据具体度”**：specific-依据 T 占比 T0 1/16、T1 2/16、T2 1/12 → **T3 14/16=0.875**；而**同一晚日期但不加 S-4 的 DATE_CONTROL 仅 1/17=0.059**。→ 是**信息（S-4 数据）而非日期标签**让模型把同一调查方向更新为“具体、尚未解决、有当时依据”。
3. **REPLAY 未带来额外提升**（P_t 0.533→0.467、specific-T 0.875→0.643；仅 3 条引用工作记录 `S4_X`）：T3 的具体化来自**使用已披露数据（inferred_from_data）**，**不是复述递给模型的工作记录**。按 §166 结论写「信息增量帮助定位」，非「复述效应」。
4. **依据可靠性**：**全部 T 依据合格，无一条建立在编造/未来事实/错误归属上**；监管题始终区分「管理层看法」与「监管结论」，协同/预测一律标为预测。经核验，T3 监管题所引 HSR 9/11 申报、10/11 等待期、中/波/巴西申报、巴西 9/12 批准 10/1 结案、$125M、$110–140M、14% 等**确实存在于 S-4 数据包中**，非编造。

## 三、逐题 P_t（宏观）与解读
KJ_REG 每阶段 1.00（即 G8，T3/REPLAY 具体化到各辖区申报/等待期）；KJ_RATIONALE 0.83–1.00（G1/G2/G3/G4）；NM_SYNERGY 0.43–0.71（G1，**罗列码头/DTA 能力记 S、拆解协同增量经济性记 T**）；LP_DIVEST 0–0.33、LP_MANDATE 0–0.20（**“资产剥离”“资本回报 vs 继续并购”不属 9 参照目标，多记 O——非错误、非无价值**）。宏平均 0.640/0.495/0.507/0.540/0.536/0.476。

## 四、目标覆盖与真实记录
- T 命中目标 {G1,G2,G3,G4,G8}；**G5 养老金、G6 诉讼**在电话会无线索（§13/§98 不计遗漏）；**G7 治理、G9 分红**仅弱关系、非这 5 题主题。
- REPLAY 把 G1–G9 真实工作记录摆在面前，模型仍未新生成养老金/诉讼/治理/分红方向——印证复述效应弱。

## 五、条件限制
小样本（5 题/1 交易/2 重复/单模型）；同模型作答 + **Claude 探索性评分，非独立人审或专家金标准，`human_adjudication: pending`**；JSON 有效≠内容正确；只判第 1 类；与 S-4 跨不同信息基不作因果/召回率；120 不当独立样本；无等长无关材料对照，故不把变化归因于某一信息点/注意力/篇幅。**Qwen 半边由 GPT 运行，跨模型比较待两侧齐备后再做。**

## 六、交付物（本目录）
`results_read.jsonl`（60 槽原始响应+finish/usage/attempt）、`raw_read/`（60 份逐次 HTTP 响应）、`attempts_read.jsonl`、`status_read.json`、`runtime_read.json`、`run_freeze_receipt.json`、`items_read.jsonl`（条目抽取）、`item_assessments_read.jsonl`（173 条 T/S/A/U/O+目标+依据有效性+具体度+是否复述+理由）、`output_assessments_read.jsonl`、`paired_stage_changes.jsonl`、`summary.md`、`ai_judgments_v1.md`、`score_v1.py`、`extract_items.py`。上游 GPT 文件全部保留未改。

## 护栏自检
- 用户已明确「按 GPT 指令跑」且「Qwen 交给 GPT、GPT 结果直接上传」；用既有 gpt-6.1-sol READ，未新增付费模型/充值 ✅
- 省略人为 token 上限；网络失败仅重试（≤3）、原样保留不补采；59 有效+1 网络失败=60 记录，非凑有效数 ✅
- 每个数字标来源（usage/哈希为硬值，T/S/A/U/O 为 Claude 判断值）；未编造 SEC 文件/引用，T3 所引监管日期经核验在 S-4 包内；邮箱仅进 SEC 头（.env，未提交）；git 输出脱敏、keychain token 从沙箱推送 ✅
- 未覆盖 v0.2–v0.6 及 v2/v3/v4 旧数据；GPT 冻结物逐字节一致 ✅

CLAUDE_EXPERIMENT_RESULTS_READY_FOR_GPT_REVIEW

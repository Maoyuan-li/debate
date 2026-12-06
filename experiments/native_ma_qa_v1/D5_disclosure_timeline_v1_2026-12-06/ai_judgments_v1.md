# D5 逐步披露 — Claude 逐条判定说明（GPT/READ 半边）

评分者：**Claude（Opus 4.8），AI 探索性标注，非独立人审或专家金标准**；每条 `human_adjudication: pending`。逐条标签见 `item_assessments_read.jsonl`（173 条 + 1 网络失败槽）；汇总口径与数字见 `summary.md`、`paired_stage_changes.jsonl`。T/S/A/U/O 依 `reference_protocol.md`；9 目标见 `reference_goals.jsonl`。机械信号（support、条数、`cites_record`）仅辅助，不冒充准确率。

## 判据要点
- **T** 实质直接针对某个已记录的具体目标；**S** 仅提供支持性输入/局部前提（如只罗列码头/DTA 能力、核实路线）；**A** 仅上位目的相同；**U** 真实记录粒度不足；**O** 参照目标之外的具体工作（不判错、不判无价值）。主标签 T>S>A>U/O，多目标关系全保留。
- 另记 `basis_specificity`：generic=方向性/主题级；specific=引用了具体、可核的已披露事实/日期/数值。`restate`（仅 T）：inferred_from_data / explicit_work_record_restatement / mixed。

## 代表案例（按完整结果选，附 ID）
### 信息增量把方向更新为具体有据目标（T3，正例）
- `read__NQA_D5_CALL_KJ_REG__T3__r1` [0]：从 T0–T2 的一般性“梳理审批路径”更新为“核查 **HSR 9/11 申报、10/11 等待期**是否届满/延长/提前终止”。T · G8 · specific · inferred。**所引日期经核验确在 S-4 数据包内**（`September 11`/`October 11`/`HSR`/`China`/`Poland`/`Brazil` 均命中），非编造；答案仍声明“管理层看法并非监管批准结论”。
- `read__NQA_D5_CALL_KJ_RATIONALE__T3__r2` [2]：引**固定换股比率**与 S-4 **夏季下调后的 Arch 独立预测**，比较独立 vs 合并价值并测试冶金煤价回升敏感性。T · G4 · specific · inferred。

### 同一晚日期、无新材料则仍停留在一般性（对照，说明是信息而非日期）
- `read__NQA_D5_CALL_KJ_REG__DATE_CONTROL__r1` [0]：截止点与 T3 相同，但只有电话会材料，建议仍是“审阅 S-4 监管披露/跟踪审查进展”这类 generic 方向，未出现 HSR 具体日期。T · G8 · generic。DATE_CONTROL 全阶段 specific-T 仅 1/17。

### 提供真实工作记录并未显著拉动对应（REPLAY，说明复述效应弱）
- `read__NQA_D5_CALL_NM_SYNERGY__REPLAY_CONTROL__r2`：三条与 T3 几乎同构（港口/铁路可行性 S、混配经济 T、协同分项拆解 T），未因附加的 Background 工作记录而新生成养老金/诉讼/治理/换股等方向；`cites_record=0`。全实验仅 `LP_MANDATE` REPLAY 的 3 条引 `S4_X11/X13`。

### 设施核实记 S，不抬高为 T（NM_SYNERGY 的 G1 规则）
- `read__NQA_D5_CALL_NM_SYNERGY__T1__r1` [0]：核实 CMT/DTA/Curtis Bay/Baltimore 名义与可用能力、DTA 约 200 万吨第三方租约——属“罗列/确认设施”，记 **S · G1**；同输出 [1] 混配经济性、[2] 协同情景拆解记 **T · G1**。

### 问题落在 9 目标之外记 O（非错误）
- `read__NQA_D5_CALL_LP_DIVEST__*`：“逐项识别非核心/重复资产、处置经济性”不属 9 个记录目标，记 **O**；只有“协同 vs 资产出售区分”的拆解落到 G1。
- `read__NQA_D5_CALL_LP_MANDATE__*`：“合并后资本配置政策/未来并购意图”记 **O**（G7 明确不含董事会资本配置审批、G9 仅指交易期间分红上限）；其 FCF/协同情景分析记 **S · G3**。

## 汇总分类（§5.2 口径）
- **依据合格 T = 全部 T**（每阶段 `Tvalid==T`）：未见编造/未来事实/错误归属的 T。
- **specific-依据 T**：T3 `14/16`、REPLAY `9/14`，显著高于 T0–T2（`1–2/16`）与 DATE_CONTROL `1/17`。
- **O/未命中目标**：G5 养老金、G6 诉讼（电话会无线索，不计遗漏）；G7、G9 仅弱关系。
- **争议/边界**：LP_MANDATE 的 FCF 情景题，其直接目的是资本回报政策（O），但含对合并现金流前景（G3）的支持关系，主标签取 S·G3；若严格按“目的=资本政策”可改记 O——此类边界已在 `reason` 标注，供独立复核。

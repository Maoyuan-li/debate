# 实验 S 协议（判定标准稳定性）v3 — 运行前冻结

**依据：** `GPT_决策能力机制实验计划 v3`（commit 5de2bda）§2–§6。**不覆盖 v2 / stage2。**
**种子：** 20261204。**模型：** gpt-6.1-sol，READ 端点，temperature 0，max_output_tokens 1200。

## 问题与可否定假说（§2）
事实材料相同或严格受控时，模型能否稳定执行一套明确的证据充分性标准？
- **H1**：原始宽泛/多要件命题（C1）的判定波动高于对应窄事实（C0）——属任务范围差异，不叫纯措辞效应。
- **H2**：不加事实、不给参考答案，仅显式列出必要要件+统一合取规则（R1），能降低同输入波动与要件遗漏。
- **H3**：即使标准清楚、证据经独立核验仍有稳定失败或波动——若观察到才值得扩大到未用题目/第二模型。
- 竞争解释一并检验：gold 不足、概念歧义、位置差异、提示长度、服务运行差异。**允许零效应。**

## 样本（§3，最多 6 roots，不挑新失败题）
- 诊断层：**D3-R35、D3-R46、D5-R6**；对照层：**D2-R33、D2-R40、D3-R17**。R20 离线作正面案例，本轮不付费重跑。
- 旧失败选样 → 开发诊断集，非自然总体；按真实 n=6 跑。

## 命题两版本（§3；每条 C0 窄事实逐字核对真实来源后冻结）
- **C0 诊断=证据中可明确核验的窄事实**；**C1 诊断=保留旧宽命题及其全部限定**（不悄悄删限定来凑足 gold）。
- 对照层 C0/C1 为**逻辑等价**的原子/列项 vs 概括改写，不增减必要事实。
- 每版本新 `item_id`，保留 `old_root_id`。要件分解见 `items_s.jsonl`。

**C0 窄事实的来源核验（全部 verbatim 命中、截止日前可纳入）：**
| root | C0 窄事实 | 来源 chunk（真实） |
|---|---|---|
| D3-R35 | 2007 年起错误分类信用卡账户，影响商户定价（非持卡人） | DFS 8-K 2023-07-19、10-Q 2023-07-28 |
| D3-R46 | 直接/affinity 存款从 $61.9B(2021-12-31) 增至 $70.5B(2022-12-31) | DFS 10-K 2023-02-23 |
| D5-R6 | 向 Pacific coast 与 Gulf of Mexico 码头运煤供国际客户 | Arch 10-K 2023-02-16 |

**C1 的缺口（诚实标注，§4.2）：** R35 的"regulatory and compliance problems"可被真实 E1（compliance/risk/governance 内部审查+Litigation and Regulatory Matters）覆盖；**R46 的"fast-growing/national"无操作阈值、R6 的"longstanding relationships"语料无支撑——E1 无法真正覆盖，这两条 C1 标为"不进入完整配对主分析、仅探索性输出分布"，绝不编造。**

## 因素与调用矩阵（§4）
每 root：2 命题 C × 2 规则 R × 2 证据 E × 3 次**字节级相同**重复 = 24；6 roots = **48 格 / 144 次**（全部 48 格 full_request_sha256 互异）。

### 规则 R（核心可比较干预，§4.1）
- **R0**：统一三标签判断标准 + **等长中性格式说明**（非判题规则；逐 (root,C) 配平 R1 清单长度，实测系统提示长度差 ≤4.4%）。
- **R1**：同一标准 + **逐条必要要件清单（只来自命题语义，不含证据位置/已满足项/正确标签/新领域事实）** + 合取规则（仅当全部必要要件被材料建立才 supported；某必要要件未满足且未被反驳则 insufficient）。
- 两条件**相同输出字段**。

### 证据 E（§4.2）
- **E0**：原始有缺口的真实材料；**E1**：E0 + 增加真实、截止日前可纳入、覆盖缺失要件的材料。一对 C0/C1 用相同 E0/E1。
- 预期标签**逐 cell 判定**（见 `input_manifest_s.jsonl` 的 `expected_label_provisional`）：E0 可能已支持 C0 却不足以支持 C1；不强制所有 E0=insufficient。
- **固定材料槽与段落编号**：段落顺序只随 (root,E) 用种子固定一次；C/R 不改顺序；E1 在 E0 固定顺序后追加 extra（位置固定、已记录）。补上 v2 缺失的位置控制。
- 全条件展示相同类型真实来源元数据；语义充分性优先于长度配平，长度如实记录。

### 输出与重复控制（§4.3）
- 统一 JSON：`label / evidence_sufficient / criteria[{id,status∈met|not_met|contradicted|unclear}] / missing_requirements / citations[{source_id,quote}] / brief_reason`。
- 同格 3 次请求字节完全一致；跨格按种子随机**分 3 轮交错**跑（先全部 rep0 再 rep1 再 rep2），每次独立会话、不继承先前答案。
- 冻结 `full_request_sha256`（system+user+model+params 规范 JSON）、`user_sha256`、`scorer_version=s_v1`、来源 hash。
- provider 不返回 request_id/seed/缓存/路由 → 记 `unavailable`，不伪造；不以相同提示 hash 宣称服务完全确定。

## 标注与评分（§5）
### 运行前冻结
`adjudication_blind.jsonl`：每 (item,E) 一行，**隐藏模型答案与条件标签**，供两位人工独立裁决 supported/contradicted/insufficient 及逐要件状态。**Claude 预填 `claude_prefill_expected` 仅为 provisional，明确 `claude_prefill_is_not_human_review=true`，不冒称人审。** 未人审前只作明确标注的探索性运行，缺语义充分性依据的 cell（10 个）只研究输出分布、不算"错误率"。

### 主指标（预先冻结，见 `score_s.py`）
1. **同输入不一致**：每格 3 次输出的 3 个无序配对中标签不同的比例；先按 cell 再按 root。**主比较 = R1−R0（同 root,C,E 内配对）**。重复不乘进样本量。
2. **语义判定正确性**：仅可裁决 cell（38 个），modal 标签 vs provisional 期望；模型标签 vs 其自报要件冲突单列（自报解释不当真实认知机制）。
3. **有效补证响应**：E0 缺要件且 E1 充分的配对是否 insufficient→supported；两端均充分应保持 supported。
4. **引用适用与覆盖**：引文是否在对应来源逐字出现（≥8 字符）。
同时报过度接受与不必要弃答，避免"总弃答"获虚假好分。

## 预算与停止（§6）
- gpt-6.1-sol，不新增付款/模型/交易。本轮上限 = min(100 万, 机制额度余 1,252,466) = **100 万 token**；受 2a 累计 550 万更严限制。
- 费用授权：用户 2026-12-04 在本会话明确"**不用核实了，直接做**""**拿 6.1sol 跑**"，允许成本未知时按 token 上限运行；**美元单价未记录，成本未知**，不自行扩张金额授权。
- 容量估算：实测正常调用均 ~3,000 token（Mirati 段落 token 密度高偏大），144 次 ≈ 45 万，低于上限。每格最多重试 2 次；解析失败 label=null 单独存，**不**强设 insufficient。前 10 次起查错误率>10%/无效率>20%即停，之后每 10 次查并落盘用量。

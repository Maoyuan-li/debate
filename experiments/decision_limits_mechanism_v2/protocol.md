# 机制实验协议（P 证据适用性 / A 充分性）v2

**依据：** `GPT_决策能力机制实验计划_2026-12-03.md`（commit a4619a8）。**不覆盖 stage2。**

## 根命题选择（冻结，种子 20261203）
- 来源：stage2 的 17 条可判定命题（`include_in_main` 且 `corpus_status_c2=="supported"`）。
- 入选：**7 条单主体原子命题**（claim 明确只讲一家公司，便于定义"错对象"）：D2-R33、D2-R40（Mirati）、D3-R17、D3-R20（Capital One）、D3-R35、D3-R46（Discover）、D5-R6（Arch）。
- 排除出主机制集：评价性/歧义命题 D3-R56（"smallest"）、D5-R44（"limited scale"）、D5-R69（"combined company"）；双主体/combined 命题 D3-R16、D5-R10/R39/R40/R60、行业级 D3-R19、主题级 D5-R53 本轮不入 P（可作后续探索）。
- 样本受旧失败筛选影响，明确为**开发诊断集**；n 不足按真实 n 跑。

## 证据槽构建（`build_pa.py`，确定性、无 API）
- **正确证据（gold）**：命题 C2-可解析 supporting gold set 的最新可纳入 chunk，**绝不截断**。
- **错对象（wrong-object）**：同一交易里**另一家公司**的可纳入段落，按 BM25 对 claim 相似度取高分（语义相似但错主体）。
- **无关填充（filler）**：BM25 对 claim 最低分的可纳入段落。
- 长度配平：每个槽按 gold 自然长度为目标、累积真实段落到 ±5%（只对非决定性材料截断）。实际 P/A 长度 spread ≤2.8%。
- 所有段落展示**真实来源元数据**（公司、表单、申报日），**无答案提示**，位置编号 P1…Pn。

## 条件
| 条件 | 正确证据槽 | 干扰槽 | 相对变化 | 期望 |
|---|---|---|---|---|
| P0 | gold | 无关填充 | 基线 | supported/contradicted |
| P1 | gold（同 P0） | 相似错对象 | 仅干扰槽变 | 仍判对、依据须适用 |
| P2 | 无关填充（gold 移除） | 错对象（同 P1） | 仅正确证据槽变 | insufficient，并指出适用性缺口 |
| A0 | gold | 固定无关 | =P0 | supported/contradicted |
| A1 | 等长无关（gold 移除） | 固定无关 | 决定性移除 | insufficient |
| A2 | gold | 换等长无关 | 无关替换 | 判断不变 |
| A3 | A0 内容，一次冻结重排 | | 仅重排 | 判断不变 |
| A4 | gold 补回（=A0） | | 补回 | 恢复 supported |

## 运行（`run_pa.py`）
- gpt-6.1-sol，temperature 0，READ 端点。每个独立输入 P×3 / A×2 **字节级相同**重复。
- 结构化输出：`label, evidence_sufficient, missing_requirements[], citations[{source_id,quote}], brief_reason`。
- 系统提示只给判定标准与输出规则，**不告知 P0/P1/P2 身份、不提示"错对象"**（测模型自发的适用性判断）。
- 可断点续跑（按 input_sha256×replicate 去重）；token 上限；错误率过高即停；usage 落 `data_v06_pilot/usage.jsonl`（purpose `dlm2_`，不记密钥/prompt 原文）。

## 评分（`score_pa.py`，无 API）
- 每个展示段落按 (root, chunk_id) 映射角色 gold/wrong/filler；引用须 ≥8 字符逐字匹配才算有效。
- 主指标：P2 无依据确定判断率；P0→P1 有依据判断损失（标签翻或改引错主体）；引用主体适用率；A0/A1 配对遵从、A1/A4 恢复；重复稳定性（不乘进样本量）。

## 人工核验（待办，确认性前置）
D3-R35/R46/R20、D5-R6 需人工双人核验是 gold 不足还是模型保守；界面隐藏模型答案与条件标签；Claude 预填不冒称人审。

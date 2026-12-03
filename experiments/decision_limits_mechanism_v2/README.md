# decision_limits_mechanism_v2：机制实验（P 适用性 / A 充分性）

**日期：** 2026-12-04　**模型：** gpt-6.1-sol（单模型，READ 端点，temp 0）  
**依据：** `GPT_决策能力机制实验计划_2026-12-03.md`（commit a4619a8）。**不覆盖 stage2，旧计划与结果保留。**

## 状态
- 阶段0 离线复核：✅（`stage2_reconciliation.md`）。
- 实验 P + A：✅ 已跑，**探索性**（provisional gold，未经人工双人核验）。**105 次调用，0 报错，547,534 token。**
- 实验 B（主动检索）：本轮暂缓（GPT §6）。

## 主要发现（详见 `pa_tables.md`）
1. 模型**不被"相似错对象"材料带偏**：P2 无依据确定判断 **0/21**；移除决定性证据后 A1 **14/14** 弃答。干净原子命题（D2-R33/40、D3-R17）上 P/A 全条件理想。**正面反例。**
2. **过度弃答与 gold 不足纠缠**：D3-R35/R46/R20、D5-R6 即使给 gold 也弃答，多为 gold 偏薄/偏宽/仅覆盖部分要件——需人工核验才能分辨模型保守 vs gold 不足。
3. 温度 0 稳定（2/42 重复翻转）。

## 文件
| 文件 | 内容 |
|---|---|
| `stage2_reconciliation.md` | stage2 计费/记录/温度0 对账与纠错（253 计费≠215、2/62≠4/62） |
| `protocol.md` | P/A 设计、条件、选样、冻结、评分 |
| `items.jsonl` | 7 条根命题、主体/错对象、gold chunk、provisional 标注、各项 check |
| `evidence_groups.jsonl` | 每根命题的 正确证据 / 错对象 / 填充 段落（含真实来源元数据） |
| `input_manifest.jsonl` | 每 (root, condition) 的段落顺序、完整 prompt 原文、input_sha256 |
| `results/runlog_pa.jsonl` | 105 条逐次调用原始输出 |
| `results/per_call_scored_pa.jsonl` | 逐次评分（标签对错、引用角色与逐字匹配、是否引错对象） |
| `pa_tables.md` | 结果表与诚实解读 |
| `samples/*.txt` | P/A 完整输入样例（供人工核验） |
| `scripts/` | reconcile / repeatgroups / build_pa / run_pa / score_pa |

## 复现
```bash
# 1) 对账（无 API）
python3 experiments/decision_limits_mechanism_v2/scripts/reconcile.py
python3 experiments/decision_limits_mechanism_v2/scripts/repeatgroups.py
# 2) 构建并冻结 P/A 输入（无 API，种子 20261203）
python3 experiments/decision_limits_mechanism_v2/scripts/build_pa.py
# 3) 跑模型（gpt-6.1-sol，需 .env；可断点续跑；--dry-run 看计划）
python3 experiments/decision_limits_mechanism_v2/scripts/run_pa.py
# 4) 评分（无 API）
python3 experiments/decision_limits_mechanism_v2/scripts/score_pa.py
```

## 限制
- n=7 开发诊断根命题（旧失败筛选），非自然分布，不作总体准确率；gold 未经人工核验。
- 单模型；美元单价未记录（成本未知）。
- 只报 n/N、root 级配对、重复稳定性；不做显著性或总体缺陷宣称。外推需人工核验命题、独立样本、第二模型。

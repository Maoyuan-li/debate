# decision_limits_mechanism_v3：离线纠错（§1）+ 实验 S（判定标准稳定性）

**日期：** 2026-12-04　**模型：** gpt-6.1-sol（单模型，READ 端点，temp 0）
**依据：** `GPT_决策能力机制实验计划 v3`（commit 5de2bda）。**不覆盖 v2/stage2，旧计划与结果保留。**

## 状态
- §1 离线纠错（零 API）：✅ `audit_v2.md` + `results/rescored_v2.jsonl` + `results/root_disposition.jsonl` + 用量导出。
- 实验 S：✅ **144 次调用，0 报错，716,572 token**，探索性（provisional gold，未人审）。
- 实验 B（主动检索）：暂缓（GPT §6）。

## 主要发现（详见 `s_tables.md`）
1. **窄可核验事实稳定且正确**：三条 v2 曾过度弃答的诊断 root（D3-R35/R46/R6），其窄命题 C0 全部 supported×3。**v2 过度弃答主要是命题过宽/测量问题**，非模型读不懂事实。
2. **模型不虚构支持**：过度接受 0/48；对无阈值/无证据的宽命题稳定弃答；R35·C1 在补入真实合规材料后干净地 insufficient→supported。
3. **不稳定仅 1 格族（D3-R17·C1）**，其 gold 是"风险因素"语体——不稳定集中在证据歧义处，非事实清楚处。D3-R17 不应算干净对照。
4. **R1（显式要件清单）未降低波动**，局部更保守 → H2 本轮不成立，报近零效应。
5. 引用逐字 259/260；模型自报要件与标签一致 144/144。

## 文件
| 文件 | 内容 |
|---|---|
| `audit_v2.md` | §1 对 v2 的撤回与分母重算（R20 正面案例、R35 unresolved、0/18、9 次风险集、6/12、hash 仅 user 等） |
| `results/rescored_v2.jsonl` | v2 的 147 行逐次重评分（保留旧字段+新角色依据/disposition） |
| `results/root_disposition.jsonl` | v2 七 root 处置 |
| `results/usage_decision_limits.jsonl` / `usage_reconciliation.json` | stage2+机制 逐调用可核验用量与对账 |
| `protocol.md` | 实验 S 的冻结设计（命题两版本、R0/R1、E0/E1、矩阵、指标、预算、停止） |
| `items_s.jsonl` | 12 条（6 root × C0/C1）命题与要件分解，含 old_root_id |
| `evidence_groups_s.jsonl` | 每 root 的 E0/E1 段落（真实来源元数据+原文） |
| `input_manifest_s.jsonl` | 48 格的完整 system+user、full_request_sha256、user_sha256、期望标签、可裁决标记 |
| `adjudication_blind.jsonl` | 24 行隐藏答案/条件的人工核验底稿（Claude 预填≠人审） |
| `results/runlog_s.jsonl` | 144 条逐次原始输出 |
| `results/per_call_scored_s.jsonl` | 逐次评分（引用逐字、自报一致性） |
| `results/root_paired_summary.json` | 主指标汇总（R0 vs R1、补证、引用） |
| `s_tables.md` | 结果表与诚实解读 |
| `samples/*.txt` | R0/R1 完整输入样例 |
| `scripts/` | recompute_v2 / export_usage / build_s / run_s / score_s |

## 复现
```bash
# §1 离线纠错（无 API）
python3 experiments/decision_limits_mechanism_v3/scripts/recompute_v2.py
python3 experiments/decision_limits_mechanism_v3/scripts/export_usage.py
# 实验 S：冻结输入（无 API，种子 20261204）
python3 experiments/decision_limits_mechanism_v3/scripts/build_s.py
# 跑模型（gpt-6.1-sol，需 .env；可断点续跑；--dry-run 看计划）
python3 experiments/decision_limits_mechanism_v3/scripts/run_s.py
# 评分（无 API）
python3 experiments/decision_limits_mechanism_v3/scripts/score_s.py
```

## 限制
- n=6 开发诊断 root（源自旧失败筛选），非自然分布，不作总体准确率；gold 为 provisional，未人审。
- 单模型 gpt-6.1-sol；美元单价未记录（成本未知）。
- D3-R17 的 gold 为风险因素语体，须人工重判；在此之前其 4 次弃答不算模型失败。
- 只报 n/N、root 级配对、重复稳定性；不做显著性或总体缺陷宣称。外推需人审命题、独立样本、第二模型。
- provider 未返回 request_id/seed/缓存/路由，相关字段记 unavailable；相同提示 hash 不等于服务行为完全确定。

# decision_limits_calibration_v4：A 纠错 S + B 独立校准集 + C 流程校准 + D 跨模型准备

**日期：** 2026-12-04　**模型：** gpt-6.1-sol（单模型，READ，temp 0）
**依据：** `GPT_决策能力机制实验计划 v4`（commit f2dbabb）。**不覆盖 v3/S/stage2；旧数据经 Git 历史保留。**

## 阶段状态
- **A 离线纠错 S**：✅ 零 API。采纳 GPT §1 全部修正 + 补 dls_ 用量 + 拆盲审包。
- **B 独立 12 家族校准集**：✅ 零 API。4 直接/4 整合/4 多要件，三标签齐全，冻结 + 盲审包。
- **C 现有模型流程校准**：✅ 36 次，0 报错，188,377 token。探索性/流程开发集。
- **D 跨模型准备**：✅ 仅准备 `budget_quote.json`，标 **waiting_for_model_budget**（新模型需用户直接授权，未跑）。
- **E 大规模**：未启动（按 §6 门槛）。

## 主要结论
- **A**：撤回"0/48 过度接受⇒不虚构支持""H2 干净否定"；补齐并交叉核验 S 用量（dls_ 158 次尝试=144+14 重试，716,572 token）；S 自检 9 项仅 3 项通过（诚实列出 6 项 FAIL）。
- **B**：12 家族（10 独立 + 2 related），期望标签 24/24/24；R1 清单无答案/证据暗示，自然长度增加如实公开。
- **C**：管线可靠（T0 6/6 弃答、引文 41/41 逐字、三标签齐、0 报错）；但 T− 6 个漏判 2、T+ 1 次 R1 过度弃答；**R1 又没帮忙**；F11·Tminus 暴露"清单沿用 T+ 要件误导 T− 变体"的设计问题。**3 家族描述性，非科学结论。**
- **D**：两个可用服务都是 "sol" 别名（gpt-6.1-sol / 6.2-sol），**家族区分未核验**；美元单价无记录→成本未知；需用户授权具体模型+金额。

## 文件
| 文件 | 内容 |
|---|---|
| `audit_s.md` | A：对 S 的撤回、更正、用量补账、盲审包拆分说明 |
| `results/rescored_s.jsonl` | S 的 144 行重评分（原始+条件不纯标记） |
| `results/audit_checks.json` | §5.2 自检（3/9 通过、6 FAIL）+ 6 条撤回 |
| `results/usage_all.jsonl` / `usage_reconciliation.json` | 全家族逐调用用量（含 dls_）+ 对账 |
| `cal_families.jsonl` | B：12 家族（类型、主体、T+/T−、Tminus_basis、要件、gold、related 标记） |
| `cal_manifest.jsonl` | 72 格完整 system+user、full_request_sha256、期望标签 |
| `candidate_log.jsonl` | 候选入排记录 |
| `review_package/reviewer_units*.jsonl` + `sealed_answer_key*.json` | S 与 B 的盲审包（审阅单元 + 单独密封答案键） |
| `results/runlog_cal.jsonl` | C：36 条原始输出 |
| `results/per_call_scored_cal.jsonl` / `cal_summary.json` | C：逐次评分 + 三标签混淆矩阵 |
| `protocol_cal.md` | B/C/D 冻结协议 |
| `cal_report.md` | C 结果与诚实解读 |
| `budget_quote.json` | D：跨模型矩阵与报价（waiting_for_model_budget） |
| `samples/*.txt` | B 输入样例 |
| `scripts/` | recompute_s / export_usage_all / build_cal / run_cal / score_cal |

## 复现
```bash
# A：纠错 S + 补账（无 API）
python3 experiments/decision_limits_calibration_v4/scripts/recompute_s.py
python3 experiments/decision_limits_calibration_v4/scripts/export_usage_all.py
# B：冻结独立校准集（无 API，seed 20261204）
python3 experiments/decision_limits_calibration_v4/scripts/build_cal.py
# C：流程校准（gpt-6.1-sol，3 家族；可断点续跑）
python3 experiments/decision_limits_calibration_v4/scripts/run_cal.py
python3 experiments/decision_limits_calibration_v4/scripts/score_cal.py
```

## 限制
- B 的 gold/期望标签是 provisional 预填，**未人审**；T− 为 controlled variant（改数值/命名/归属），标注为构造变体、非自然出现。
- C 是 3 家族、2 次重复的流程开发集，**描述性**；不作能力结论或跨模型排名。
- 单模型；美元单价无记录（成本未知）；provider request_id/seed/缓存未返回→unavailable。
- F11·Tminus 的清单-变体错配须在 D 阶段修正并人工复核。

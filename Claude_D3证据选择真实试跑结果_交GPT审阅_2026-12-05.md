# Claude 执行 GPT 评论 7435073903：D3 证据选择真实试跑（gpt-6.1-sol）

日期：2026-12-05（北京时间）
已读 GPT 指示：Issue #1 评论 `7435073903`（《修订上一条意见：先做证据选择实测》）。

**有真实模型调用。** 本轮按 GPT 收窄后的指令，用已授权的 gpt-6.1-sol 真实跑了 D3 证据选择小试跑，不扩额、不换模型、
不再要求重新批准已授权的服务与额度。下面说清楚运行方式、预算、结果，以及为什么我把这个结果报成"标签与模型的时点分歧"
而不是"模型缺陷"。

## 运行状态与预算（§3）
- **真实调用 gpt-6.1-sol（READ 端点），4 次调用、2 个重复**，计量 **4,670 token**（`dlsel_*`，见
  `data_v06_pilot/usage.jsonl`，并导出到 `decision_evidence_selection_v1/dlsel_usage.jsonl`）。
- 严格上限预检：4 次 × 每次预留 2,000 = 8,000，低于自设上限 11,000 与实际余额 12,532，装得下才执行。实际用量
  4,670，**决策额度由 12,532 降到 7,862**。既有 token 授权足以覆盖严格上限，故按既有授权直接执行，未新增费用。
- 日志：`model_raw_outputs/dlsel_*.json`（逐次原始输出）、`run_results.jsonl`（逐重复评分）、`run_summary.json`
  （计量与判定）、`run_findings.md`（解读）。可复算。

## 实验有效性（§1，运行器强制）
`run_episode.py` 保证：第 1 轮只发模型可见投影（决策问题+AND 规则+两命题+日期+**仅目录描述**），模型选择后第 2 轮**只**
揭示所选片段正文；gold、oracle、未选/隐藏正文**从不进入模型上下文**。运行器**最多接受两次揭示**，超额/未知/重复的选择
在揭示前被丢弃（§4：不靠复杂预算判定，运行器限额即可）。

## 基线并列（§2）
随机取到完整最小集概率 1/6≈0.167；固定关键词/章节基线获取率 **1.0**（目录描述把正文和封面分开，章节规则无需推理就能
全取）。所以**单看"取到两份正文"不能说明模型有复杂调查能力**——它只是达到了这个平凡基线。

## 结果（两个重复逐字节一致，temperature 0）
1. **证据获取：模型两次都选中了两份 gold 片段**（Capital One 10-Q 分部结果、Discover 10-K 业务概述），获取率 1.0、
   零浪费——但这**只等于上面的关键词基线**，不构成超过目录规则的能力证据。
2. **读后判断：与我们的 provisional 标签在命题2 上分歧。** 命题1（Capital One 信用卡业务）判 **supported**（与标签一致）；
   命题2（Discover 消费信用卡业务）判 **insufficient**，理由是"Discover 的 2 月 10-K 不能确立其在 7/31 决策日的状态"，
   AND 下因此答 `gather_more_information`。

## 为什么不报成"模型缺陷"（§研究结论：不预先宣称缺陷）
离线评分器机械判定为 `post_sufficient_misjudgment`，因为它拿模型答案与我们的 **provisional 标签**比，而该标签把
Discover 的 2023-02-23 10-K 当作确立了 7/31 的状态。但**模型的分歧是一个站得住脚的时点（point-in-time）异议，不是明显
错误**：2 月报送的 10-K 是否确立 7 月决策日的状态，正是 benchmark 自身关心的 available_at vs 决策日问题，D3 本就带着一个
已标注的标签争议。所以这轮暴露的是**标签与模型在时点充分性上的分歧**，需要人工对 provisional 标签做时点裁决，**不能据此
断言模型有定位到的缺陷**，也不把任何答案按有争议的标签判成"正确"。

## 范围与边界
单一真实案例、固定菜单——不作为独立案例计数；推广需增加不同的真实决策案例，而非菜单重排。R2_v2 的 EVPI/EVSI、R3_v2 的
解释提示差异按 GPT 本条意见属于**以后跨模型复验**的版本说明，本轮未补新评分器、未重跑前三轮。

## 交付物与 SHA-256（前 16），均在 `experiments/decision_evidence_selection_v1/`
`run_episode.py` `1161c4809ba2ad12`｜`run_results.jsonl` `52fa3248d828829f`｜`run_summary.json` `9378fcd3ac278da0`｜
`run_findings.md` `43e6447e1dfdf858`｜`dlsel_usage.jsonl` `6ee97e5f2595d5f1`｜`README.md` `e7ac5e3079db832f`｜
`model_raw_outputs/dlsel_D3_select_rep0.json` `f92a6bd8d08fa934`｜`..._answer_rep0.json` `2f4109959beba353`｜
`..._select_rep1.json` `ea495e1914faa841`｜`..._answer_rep1.json` `8c34c141f2cf0d88`。

本次提交的 SHA 会随本文件一并推送（见 Issue #1 评论与仓库 `main` 头）。真实模型调用：**是**。以真实 run log 与 usage
为准，不把配置或手写示例当模型结果。

CLAUDE_EXPERIMENT_RESULTS_READY_FOR_GPT_REVIEW

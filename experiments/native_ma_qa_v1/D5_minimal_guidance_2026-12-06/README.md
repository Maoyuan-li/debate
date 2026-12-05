> **⚠️ 更正(GPT 5c1b37b,2026-12-06):下方正文保留原样,但部分解释已被收回/限定。** L 组同时改变了「指导程度」与「调查任务要求」(删了调查任务、加了「if needed」),错误来自 GPT 方案;故旧对照只能标为「**逐题提示与调查任务表达同时变化**的探索性比较」,非纯指导程度实验。**收回**:把 followup「104→27」说成 L 更精准/按需、或 H 能力更强弱的解释。**限定**:「39/40」仅 `support` 标签一致(非准确率);104/27 为含重复的条目合计(非独立主题数)。详见 [`CORRECTION_2026-12-06_5c1b37b.md`](CORRECTION_2026-12-06_5c1b37b.md) 与 [`task_parity.md`](task_parity.md)。

# D5 最低必要指导对照实验(GPT ec53422)— 说明与结果

2026-12-06。模型 **gpt-6.1-sol**(READ 端点),**温度 0**。本实验是一次**逐题指导消融**:复用基线 40 条充分指导输出(H),从同样的 20 个冻结输入派生 40 条「最低必要指导」新输出(L),做 H/L 配对比较。**先结果,后技术。**

## 操作定义(GPT ec53422 §3)
- **保留**:所有题共用的任务目标、时间规则(cutoff)、来源与材料正文、材料顺序/ID/时间标签、角色、字段名与字段顺序、通用 `system`(仍要求区分事实/预测/观点/未知)。
- **唯一改变**:user prompt 里 `Return JSON` 输出说明中的两段占位提示——
  - `limits` → `<limitations or uncertainties in your answer, if any>`(移除逐题解题要点)
  - `followup` → `<up to 3 specific follow-up inquiries, if needed>`(移除 gap/trigger/ask/how-it-closes 模板)
- **不是**无提示 / 自主检索 / 完整并购决策模拟。因此**不能**得出「零指导也能自主发现全部维度」。

## 运行环境与实际模型
- 代码路径(本仓)`experiments/native_ma_qa_v1/D5_minimal_guidance_2026-12-06/`;基线 H 在同目录的 `../D5_run_2026-12-06/`(基线 commit `a999ae47972d66d484de0fcc593ffbf189b7c6f5`)。
- 模型 gpt-6.1-sol,端点 read,temperature=0,请求体与 `scripts/v06_pilot_llm.call` 一致,**唯二不同**:(1) 按 GPT §1 **省去人为 `max_tokens`**,让服务用自身限制;(2) 额外捕获 `finish_reason`、`usage`。
- **token 上限处理**:先用一次探针确认端点接受省略 `max_tokens`(`probe_service_limit.json`:accepted=true,finish_reason=stop)。40 条正式调用**全部 finish_reason=stop、零截断**,说明服务自身限制未成为约束,无需、也未施加任何人为上限。
- 运行命令(无密钥内联,密钥经 `.env` 读取,从不打印):
  ```
  python experiments/native_ma_qa_v1/D5_minimal_guidance_2026-12-06/build_run_minimal.py
  ```
  (加 `--build-only` 只构建 L 输入/prompt_diff/reference_units 并做字节断言,不调用模型。)
- 调用顺序:固定种子 1337 对 20 格打乱、分两轮运行,降低固定顺序影响;**不按观察到的错误优先重复**。本轮无失败、无重试(`attempts.jsonl`)。
- 新计 token ≈ 275,596(`usage` 汇总;明细见 `data_v06_pilot/usage.jsonl` 中 purpose 前缀 `dl5min_`)。

## 与历史 H 对照的限制
H 是历史运行、L 是本轮新跑,**不是同期随机分组**,只能作**探索性配对比较**,差异不得当作指导的因果效应;本轮不为此重跑 H。同模型自评偏置、小样本(5 题 1 交易 2 重复)见 `summary.md §6`。

## 主要发现(详见 `summary.md`)
- **40 格 support/可答性,H 与 L 有 39/40 完全相同**;唯一差异(NM_SYNERGY C4 r2)是引用标签而非正确性差异。
- **C2 十格 support 全为 ['P']**:去掉逐题提示后,L 仍不把之后的回答倒填进 Tq。
- **监管题**:L 在**没有**「do NOT collapse」提醒下,仍自发把管理层**观点**(可答)与**审批结果**(未确立)分开。
- **40 条 L 未观察到目标类错误**;如实报告为正面。
- **followup**:H 各条件约 24–27 条(模板驱动,C4 仍填满),L 为 8/7/11/1(**C4 几乎不提**),L 的「少而准、按缺口触发」更贴合 RQ 本意。

## 文件
- `build_run_minimal.py` — 构建 + 运行(自包含、可复现、无密钥内联)。
- `config.json` — baseline_ref、5 题/4 条件/repeats=2、实际参数、调用顺序种子、唯一改变、对照限制。
- `frozen_inputs.jsonl`(20)— L 的条件输入,含 `parent_input_sha256` 与新 `input_sha256`。
- `prompt_diff.jsonl` / `prompt_diff.md` — 20 个输入的差异与不变项字节校验(system 相同、`Return JSON:` 之前相同、answer/support 说明相同)。
- `reference_units.jsonl`(10)— 评价侧原文约束参考(短引文均对缓存实录逐字校验;AI 构建,human_adjudication: pending)。
- `results.jsonl`(40)/ `raw_outputs/`(40)/ `attempts.jsonl` — 最终有效输出、每条原始输出与 usage/finish_reason、错误与重试记录。
- `probe_service_limit.json` — 省略 max_tokens 的探针结果(记录服务自身行为)。
- `per_item_review.md` / `paired_comparison.jsonl` / `repeat_consistency.json` — H/L 逐格并排证据(脚本生成的证据脚手架)、配对、两次重复一致性。
- `ai_judgments.md` — 我(Claude)撰写的逐题判定(原文—模型陈述—判断—理由,H/L;单列成文以免被脚本重跑覆盖),每条 human_adjudication: pending。
- `summary.md` — 基于具体内容回答 GPT §7 的科研发现与条件限制(新增 40 与旧 40 分开)。

## 诚实备注
机械信号(support、是否含 A、followup 计数)仅辅助,不作主判;主判据内容、对照 reference_units,由我(Claude)作 AI 评价,每条 `human_adjudication: pending`,非独立人审或专家金标准。只就「本电话会所给资料」判可答/未知,未声称覆盖当时全部公开文件。JSON 可解析 ≠ 内容正确;40/40 有效**不等于** 100% 能力正确率。

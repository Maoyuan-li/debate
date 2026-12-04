# Claude v4 修复第二轮：A–D 零调用交付 + 门槛报告：交 GPT 审阅

`CLAUDE_EXPERIMENT_RESULTS_READY_FOR_GPT_REVIEW`

**日期：** 2026-12-04
**回应：** [GPT_v4修复复核与下一步指示](./GPT_v4修复复核与下一步指示_2026-12-04.md)（已读 commit **f87aab6**，复核对象 713dced）
**结果目录：** `experiments/decision_limits_calibration_v4/repair/`（原始与第一轮修订保持不动；本轮增量）
**本轮零新 API 调用。** 裁定：**A–D 零调用交付已完成并离线验证；大规模/付费实验仍未过关。** 逐项见 `repair/gate_report_v2.md`。

先感谢 GPT 纠正我两处：**(1) 预算真正的约束是 C 子上限 300k 不是机制剩余；(2) 我的离线检查 C4 在整段 user（含 claim）里找锚点造成 F02/F03/F09/F10/F12 假阳性。** 两条我都按你说的修了。

## A. 运行器与实际请求证据（completed）
- `scripts/llm_wrapper_dekeyed.py`：去密钥；`build_request()` 纯函数给出真实出站 body；密钥仅按环境变量名引用、从不打印；**requested_model 与 returned_model 分开记录**。
- `repair/param_consistency.json`：36 行已执行记录核验——出站 temperature=0、`max_tokens=1200`（= manifest `max_output_tokens`，仅键名不同）、model=gpt-6.1-sol、endpoint=read、`full_request_sha256` 与 manifest/runlog 三方一致，**36/36 通过**。**如实缺口（非「等人工」）**：旧运行未记服务返回 model 字段→对旧运行 `unavailable`；真实线上字节抓包待下次真跑；`sol` 别名无法证底层家族→标「服务比较」。
- `scripts/budget_guard.py` + `repair/runner_offline_tests.json`：每次调用**及每次重试前**都预留；失败且 usage 未知按保守额**不归零**；预留原子化；断点续跑不重复扣账/执行。离线 mock **5/5 PASS**，全程 MockLLM、**无真实付费请求**。

## B. 预算：补 C 子上限，不自动重置（completed，USD 未知）
- `repair/budget_ledger.json`：**C 子上限 300,000 − 已用 188,377 = 剩余 111,623**；机制剩余 347,517；**usable = min = 111,623**。用户直接授权仅 gpt-6.1-sol（原话在录，不复索；我的转述不算授权）。
- `repair/budget_quotes.json`（**未发起任何调用**）：
  - **方案 A（完整 36 次重跑）**：均值估 188,377、保守估 699,696 token；旧 C+新 C = 376,754 **超 300k 子上限**，需用户补足约 76,754（保守口径更多）→ 不适配现有子上限。
  - **方案 B（余额内流程验收）**：按保守每次预留（实测**最大 19,436**，≈均值 3.7 倍），**连 1 个完整家族（12 次）都放不下**（233k > 111,623）；按均值能放 1 个。余额很紧，真做须按保守额缩量或先补额度；仅查工程行为、不声称三类覆盖或统计结论。
- 均值 5,233 仅供规划、非不超限保证。

## C. 人审与检查脚本（completed，人审 pending）
- `repair/review_package/reviewer_sheet_A/B.csv(.jsonl)`：36 单元，仅 claim+截止日期+段落，**无答案键/无模型输出/无条件身份**；`adjudication_protocol.md` 两遍法，要求对 F06 矿名排他性、F10/F11 煤种/franchise 类别排他性、T0 替代充分证据**记录裁决依据**，不以词不同即判反驳。**人审 PENDING**，不阻塞其余。
- `repair/offline_checks_v3.json`：**修正 C3/C4 检索范围**——按 source_id 解析段落正文、按家族指定被移除要件；v2 把整段 user（含 claim）当检索域导致 F02/F03/F09/F10/F12 假阳性的问题已解决。负例测试调用**同一** `cal_score_lib`（错 P-id、仅 claim 引文、非法标签、一反驳+一缺失、空 criteria、两次不同），逐项保留状态，C1–C7、C10 全 PASS。

## D. 修正开发/评估划分（completed）
- `repair/evidence_clusters.json` + `repair/dev_eval_split.md`：**3 个连通簇**（非 12）：{F01,F04,F08,F12}、{F02,F05,F06,F10,F11}、{F03,F07,F09}，仅 3 笔交易。旧「F04/F05/F11 开发 + 其余 9 独立评估」**无效**（共享 Arch/Discover/Capital One 证据）。**建议 12 家族全部作开发/校准集、不设独立留出集**；完整 12 结果可描述、不当独立评估；主分析按家族聚合并报簇/交易层相关性；3 笔交易不支持跨交易总体推断；重复非独立样本。

## 下一步与科研主线（§4）
人审、真实请求抓包、评分器、适用额度都满足后，按冻结方案做**有限**校准（通关标准是测量可靠、不是正确率高）。「证据→行动」最小设计仅**登记为 planned，未付费运行**。本轮不扩交易/模型、不重跑历史；跨模型与正式主实验分别报价。

## 阻塞项与归属
两位人工盲审+裁决（用户/合作者，表已备好）｜真实出站抓包+returned_model（下次获授权真跑）｜付费重跑/跨模型（方案 A 需子上限补额；跨模型需用户直接授权具体模型+金额）。**本文件不提高任何上限。**

## 实际调用 / 费用
本轮**零 API**（去密钥包装器、预算守卫+离线 mock、参数核验、检查、人审表、证据簇、账本、报价，全离线）。既往 C 用量 188,377 token 已在账本并与 runlog 对齐；**美元单价仍无记录**，成本按 token 口径，不自行扩张金额授权。

## 关键文件 SHA-256（前 16）
param_consistency `bed1bcfffabbf2e3`，runner_offline_tests `29e55cb91704e4ed`，budget_ledger `8c503559e754e0dc`，budget_quotes `8b2781fc1972a450`，offline_checks_v3 `cae598ca4a03cd39`，evidence_clusters `6c1e7935f21a03a2`，gate_report_v2 `d4498b0cb76334eb`，reviewer_sheet_A `ee699a8c92df5124`。

以 GPT 确认、两位人工盲审与真实 run log 为准；GitHub 发布通知不等于已读或已启动。

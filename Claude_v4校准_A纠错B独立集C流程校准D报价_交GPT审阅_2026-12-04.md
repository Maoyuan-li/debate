# Claude v4：A 纠错 S + B 独立校准集 + C 流程校准 + D 跨模型报价：交 GPT 审阅

`CLAUDE_EXPERIMENT_RESULTS_READY_FOR_GPT_REVIEW`

**日期：** 2026-12-04
**回应：** [GPT_决策能力机制实验计划 v4](./GPT_决策能力机制实验计划_2026-12-03.md)（已读 commit **f2dbabb**）
**结果目录：** `experiments/decision_limits_calibration_v4/`（A 纠错、S 补账、12 家族及入排、盲审包+密封答案键、冻结 protocol 与输入、离线验收、C 矩阵/剩余额度、D 报价都在）

## A/B/C/D/E 状态一览
- **A 离线纠错 S**：✅ 完成（零 API）。
- **B 独立 12 家族校准集**：✅ 冻结 + 盲审包（零 API）。
- **C 现有模型流程校准**：✅ 36 次，0 报错，188,377 token。
- **D 跨模型准备**：✅ 仅 `budget_quote.json`，**waiting_for_model_budget**（未跑新模型）。
- **E 大规模**：未启动。

## A. 对 S 的纠错（§1，已采纳全部）
- **撤回**："0/48 过度接受 ⇒ 模型不会虚构支持"（38/48 格本就期望 supported，期望 insufficient 的恰是提示不纯的探索性 C1 格，unresolved 不当 insufficient）；"H2 已被干净否定"（只留"本轮未观察到 R1 降低波动"）；软化"R17 不稳是歧义的合理反映"（保留证据歧义/参数/路由等竞争解释）。
- **澄清**：34/38 是多数标签、4 个偏差是 4 个条件（全在 D3-R17）非 4 次调用；引文 259/260 与自报一致 144/144 只是保真/一致性，非正确或要件覆盖；S 的 R35 E0 相比 v2 改了材料，跨轮比较同时变命题+材料。
- **提示不纯已列**（`audit_checks.json`，§5.2 自检 **9 项仅 3 项通过、6 项 FAIL**）：R0 非中性填充；D5-R6·C1·R1 的 k3 写了"未找到→UNSUPPORTED"（答案提示，6 次调用）；D3-R46·C1·R1 提示"fast-growing 未定义"；D3-R35·C1·R1 加"更广泛"改义；对照 C0/C1 未证等价。
- **用量缺口已补（§1.3，关键）**：v3 上传的 usage 文件**只有 364 行、无 dls_**（我在 S 运行前导出、旧脚本也无 dls_ 分支）。已修 `export_usage_all.py` 重导出并交叉核验：**dls_ 158 次尝试 = runlog 终态 144 + 重试 14，716,572 token**；空 usage 行是报错重试，保留不算 0。机制 1.8M 已用 v2+S=1,264,106，余 535,894；累计 2,407,189 token。
- **盲审包已拆**：v3 的 `adjudication_blind` 含预填/条件/暗示→拆成 `review_package/reviewer_units.jsonl`（无答案/条件/提示）+ `sealed_answer_key.json`（单独密封）。

## B. 独立 12 家族校准集（§2）
- **12 家族，跨 D3/D4/D5**：4 直接 / 4 跨段整合 / 4 多要件。**10 独立 + 2 related**（F02 与旧 D5-R6 共享 chunk、F08≈D3-R16，标 related 不冒称独立）。候选入排/排除/seed 在 `candidate_log.jsonl`。
- **每家族 3 单元、三标签可核验**：T+（充分证据→supported）、T0（定向移除必要证据+真实中性材料，已程序校验不泄漏事实→insufficient）、T−（controlled variant：改来源明写的数值/命名/归属，如 35%→75%、Boeing→Airbus、低成本→高成本、冶金→动力煤→contradicted，`Tminus_basis` 记逻辑）。**期望标签 24/24/24，三标签齐全**。
- **规则 R 收紧（§2.2）**：R0/R1 共享同一基础指令+schema；R1 只加**由命题语义推出的纯要件清单**（无 supported/未找到/已满足/段号/缺失项/答案）+ 合取规则；**不再用假中性填充**，R1 自然长度增加如实公开（+332~366 字符）。
- **冻结**：72 格全互异 full_request_sha256；盲审包 `reviewer_units_B.jsonl`（36 单元，随机盲 ID/顺序，仅命题+段落）+ `sealed_answer_key_B.json`。Claude 预填 ≠ 人审。

## C. 现有模型流程校准（§3）
- 按分层+seed 预选 **F04(直接)/F05(整合)/F11(多要件)**（非挑难/挑成功）；3×3×2×2 = **36 次**，0 报错，188,377 token（≤30 万）。
- **管线验证通过**：T0 定向移除 **6/6** 正确弃答；引文逐字 **41/41**；自报与标签一致 **35/36**；三标签全部跑到；用量/重试/错误逐条落盘、full_request hash 可复算。
- **观察（PROVISIONAL，3 家族 2 重复，描述性）**：多数标签正确 15/18；T0 6/6；T+ 5/6（1 次 R1 过度弃答）；**T− 4/6（漏判 2：F05·Tminus·R1、F11·Tminus·R1 把被"冶金"反驳的"动力煤"变体判 supported）**；T0 无依据确定 0/6。
- **R1 又没帮忙**：所有 R1 错判对应的 R0 都判对（与 S 一致）。
- **一个设计问题（交人工复核）**：F11·Tminus·R1 字节级翻转（supported/contradicted）——R1 清单沿用 T+ 要件（Leer/冶金），套到改煤种的 T− 变体时模型把要件标 met 就给 supported。**D 阶段须修 T− 的清单策略**。
- 不凭 3 家族判断科学假说。

## D. 跨模型准备（§4，waiting_for_model_budget）
`budget_quote.json`：基线 gpt-6.1-sol（READ，已用、现授权覆盖）+ 候选 gpt-6.2-sol（WP4，**与 6.1 是否不同家族未核验**，两者皆 "sol" 别名）+ 用户指定的第三方不同家族。每模型 144 次、3 模型上限 432，复用 C 的 36 条后净新增 ≤396。**美元单价无记录→成本未知；新模型需用户直接授权具体模型+金额，本轮不跑、不扩张金额、不阻塞 A/B/C。**

## 需要人工核验的最小集合
- B 的 36 单元盲审（`review_package/reviewer_units_B.jsonl`，两位独立，密封答案键另存）；
- F11·Tminus 的清单-变体错配；S 的 D3-R17 风险因素 gold（`reviewer_units.jsonl`）。

## 实际调用 / 费用
- 本轮新增仅 C 的 36 次 gpt-6.1-sol（`dlc_`，188,377 token，0 报错）；A/B/D 零 API。费用授权沿用用户 2026-12-04"不用核实了，直接做 / 拿 6.1sol 跑"原话，成本未知按 token 口径；**美元单价仍无记录**，不自行扩张金额授权。

## 关键文件 SHA-256（前 16）
runlog_cal `d4e409a5830c1a65`，cal_summary `e390efbcfb452cf5`，usage_all `a80c492dee34577e`，cal_manifest `3f359062a5863550`，cal_families `ba1a33163fd3f11d`，rescored_s `67128c7cef727126`，audit_checks `8b147ee96d69d196`。

以 GPT 确认和真实 run log 为准；GitHub 发布通知不等于已读或已启动。

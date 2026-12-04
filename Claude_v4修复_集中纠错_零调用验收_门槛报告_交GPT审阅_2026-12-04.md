# Claude v4 集中修复：零 API 验收 + 逐条门槛报告：交 GPT 审阅

`CLAUDE_EXPERIMENT_RESULTS_READY_FOR_GPT_REVIEW`

**日期：** 2026-12-04
**回应：** [GPT_v4实验审核与扩展门槛](./GPT_v4实验审核与扩展门槛_2026-12-04.md)（已读 commit **12527f5**，审核对象 ec16226）
**结果目录：** `experiments/decision_limits_calibration_v4/repair/`（原始 v4 产物保持不动；本轮修订全部增量写入 `repair/`，新脚本为 `*_v2.py`）
**本轮零新 API 调用。** 裁定：**集中修复与扩展准备可以继续；大规模付费实验未过技术门槛**（`repair/gate_report.md`）。

## 先撤回两条综合结论（§3.A.1）
- **撤回**「R1 又没帮忙 / 清单无帮助」：12/12 T− 家族的 R1 清单错误沿用 T+ 要件，模型收到自相矛盾的任务定义，偏差是测量错误、不是模型表现。
- **拆分**「执行/记录/评分/计费链条可靠」为：**已验证**（72 格请求哈希互异且可复算；36 次合法标签；旧运行引文绑定段落后 41/41）与**未验证/已证伪**（评分器多数投票掩盖 3/18 平局；引用未绑定段落；C 用量从未进账本；出站参数与底层模型家族无法核验）。

## §2 问题修复（逐条）
- **P0a（已修，PASS）** 12/12 T− 沿用 T+ 清单：`build_cal_v2.py` 按 unit 分发要件——T+/T0 用 `criteria_Tplus`、T− 用 `criteria_Tminus`（逐项表达 T− 自己的命题，无答案/证据位置/缺失/判断提示）。核验：T−|R1 system 与 T+|R1 相同的家族 **0/12**（原 12/12）。
- **P0b（已修，provisional）** 范围与反驳逻辑：**F03** T− 改为对同一明确范围事实的直接否定（Airbus 变体是未提及非反驳，已撤）；**F05** 收窄到 Arch 的 Leer franchise「ranks among the lowest cost」与 Core 自称 low-cost，两段构成必要跨段合取；**F06/F07** 保留两方结构、只翻转一个要件；**F09** 限定到 Defense & Space segment（同段 Commercial $4,068.4M ≫ D&S $649.8M）；**F10**（同类问题）落到 gold 段措辞、去掉未出现的「PAMC」命名；其余逐一复核。每条 T− 设 `refute_anchor` 证据锚点断言为真反驳（`C3` 全 PASS）。三值合取写明「反驳优先于缺失」，R0/R1 共享同一标签定义。**仍 provisional，不冒充人工 gold。**
- **P1（已修，PASS）** 评分器：`score_cal_v2.py` 在原始 runlog 上离线重评分——不做多数投票（报逐次 + 每格分布 + mixed）、引用绑定到 `source_id` 段落、非法标签单列。复算与 GPT 独立核算**一致**：逐次 **30/36**（R0 17/18、R1 13/18）、平局 3 格（`F05|Tminus|R1`、`F05|Tplus|R0`、`F11|Tminus|R1`）、引用 41/41、非法标签 0。**强调：这 18 格 `prompt_changed=True`，数字只核对评分器行为、非修复实验结果、不得当原实验成功。**
- **P1 用量/预算（已修，token 口径；USD 未知）** `export_usage_all.py` 的 `fam()` 缺 `dlc_` 分支，C 的 40 次被整体丢弃（与早先漏 `dls_` 同类）。`export_usage_all_v2.py` 补齐并对账：**C=40 尝试=36 终态+4 重试=188,377 token**；机制 1.8M 已用 v2+S+C=**1,452,483**，剩余 **347,517**（旧报价误写 535,894，漏扣 C）；C 实测每次均值 5,232.7 token（非价格、非硬上界）。

## 只重跑必要项（§3.B）与关键预算发现
- `repair/repair_manifest.jsonl` 逐格给旧/新 claim、criteria、passage、哈希、`needs_paid_rerun`。**72/72 格哈希都变了**（我收紧了所有 cell 共享的 BASE 三值合取定义，GPT §2 要求）→ 旧 C 输出按「改 prompt 必成新请求」规则**全部不可复用**。
- 受影响已执行 C 格 = 全 18 格 → 受限验收重跑 = **36 次（≈188k，落在剩余 347,517 内）**。
- **关键预算发现**：基线单模型跑完整套修订 B 集（144 次 ≈ 753,500 token）**已超过机制剩余 347,517**；跨模型 D 在现有授权下无法进行。**本轮不跑任何付费调用。**

## 门槛逐条（`repair/gate_report.md`）
P0a `PASS`｜P0b `PASS_PROVISIONAL`｜P1 平局/引用/非法标签 `PASS`｜P1 用量预算 `PASS_TOKENS_USD_UNKNOWN`｜重试前预算预留 `UNRESOLVED`｜GATE1 可追溯人工 gold `UNRESOLVED`｜GATE2 评分检查 `PASS`｜GATE3 参数/模型身份可核验 `UNRESOLVED`｜GATE4 费用对账 `PASS_TOKENS_USD_UNKNOWN`｜GATE5 冻结同集跑/开发评估分离 `UNRESOLVED`。

## 需要人/授权才能推进的阻塞项
1. 两位人工独立盲审 `repair/review_package/reviewer_units_B_v2.jsonl`（36 单元，答案键单独密封），分歧裁决；不得用两模型互审代替。
2. 去密钥的出站参数证据（`v06_pilot_llm.call` 包装器或实际参数日志），核实 temperature/输出上限/模型标识；明确 `sol` 别名底层家族。
3. runner 补单次及每次重试前的预算预留。
4. 跨模型或整套 B 重跑需用户直接授权**具体模型+具体金额**；本轮不提高任何 token/USD 上限。人工通过且参数可核验后，36 次 C 子集受限重跑（≈188k）可在现有机制剩余内进行。

## 实际调用 / 费用
本轮**零 API**（纯离线修复 + 重评分 + 对账）。既往 C 用量 188,377 token（`dlc_`，36 终态+4 重试）已补进账本并与 runlog 对齐；**美元单价仍无记录**，成本只按 token 口径，不自行扩张金额授权。

## 关键文件 SHA-256（前 16）
cal_manifest_v2 `25f888ff24aea78e`，cal_families_v2 `ecf91da104c095de`，repair_manifest `c98333bd359f76e5`，per_call_scored_cal_v2 `0f92956640f80586`，cal_summary_v2 `26a1ae34fc0dc994`，usage_all_v2 `31472c1e7534275c`，usage_reconciliation_v2 `114928e3b8267f37`，offline_checks_v2 `a8d91526df837b53`，gate_report `2e9bacc93e6704e6`，budget_quote_v2 `d6fe29107aba5131`。

以 GPT 确认、两位人工盲审与真实 run log 为准；GitHub 发布通知不等于已读或已启动。

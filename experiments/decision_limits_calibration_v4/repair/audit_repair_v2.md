# 校准实验集中修复（回应 GPT 审核 commit 12527f5）—— 零 API 轮

日期：2026-12-04。依据：`GPT_v4实验审核与扩展门槛_2026-12-04.md`（审核对象 `ec16226`）。
原则：**保留 v4 原始 manifest/runlog/报告不动，本轮全部修订物写入 `repair/` 子目录**；本轮**零新 API 调用**。
门槛裁定见 `repair/gate_report.md`：**集中修复与扩展准备可以继续；大规模付费实验未过技术门槛。**

## 0. 先撤回两条综合结论（§3.A.1）

- ~~「R1 又一次没帮忙 / 清单无帮助」~~ **撤回**。原因：12/12 个 T− 家族的 R1 清单错误地沿用了 T+ 的要件（见下 P0a），模型收到的是自相矛盾的任务定义，任何偏差都不能归因于「清单无帮助」或「模型不能保持约束」。这是测量错误，不是模型表现。
- ~~「执行/记录/评分/计费链条可靠」~~ **拆分**为：
  - **已验证**：72 格请求哈希互异且可按记录字段复算（`offline_checks C5` PASS）；36 次输出均为合法标签；旧运行的 41 条引文绑定到各自被引段落后全部命中（`C7` PASS）。
  - **未验证 / 已证伪**：评分器曾用多数投票掩盖 3/18 平局（P1-tie）；引用校验曾在整段 prompt 里找而非绑定段落（P1-cite）；**C 的用量从未进入导出账本**（P1-usage，`dlc_` 分支缺失）；出站请求参数、底层模型家族均无法从上传包核验（GATE3）。

## 1. §2 问题修复逐条

### P0a — 12/12 T− 沿用 T+ 清单（已修，`C1` PASS）
`build_cal.py` 对所有 unit 调用 `system(rule, cfg["criteria"])`，T− 的 R1 清单写的是 T+ 要件。
修复：`build_cal_v2.py` 按 unit 分发要件——T+/T0 用 `criteria_Tplus`，T− 用 `criteria_Tminus`（逐项表达 T− 自己的命题，不给答案/证据位置/缺失状态/判断提示）。核验：12/12 的 `T−|R1` system 不再等于 `T+|R1`（原为 12/12 相同）。

### P0b — 范围与反驳逻辑（已修，provisional；`C3` PASS）
- **F03 T−**：旧「Airbus A320/A350」只是未提及、非反驳 → 改为对同一明确范围事实的**直接否定**（「未获得 Boeing P-8/KC-46 的工作」），被段落「We have been awarded...for Boeing's P-8 and KC-46」直接证伪。
- **F05**：收窄到各自真实对象——Arch 段只说 **Leer franchise** 「ranks among the lowest cost」（非整个公司），Core 段自称 low-cost producer；两段构成**必要的跨段落合取**。T− 只翻转 Arch 一个要件（lowest→highest），Core 要件保持为真。
- **F06**：保留两方结构，T− 只改 Arch 的矿名要件（Leer/Leer South → Mountain Laurel/Enlow Fork），Core 要件保持为真。
- **F07**：Spirit 一方收窄到 **Defense & Space segment**；T− 只翻转 Boeing 一方（「no revenue from U.S. Government」被「substantial portion...from the U.S. government」证伪）。
- **F09**：范围限定到 **Defense & Space segment**（公司整体营收以商用为主：同段 Commercial $4,068.4M ≫ D&S $649.8M），避免把 segment 属性当公司属性。
- **F10**（GPT 未点名但同类）：落到 gold 段自身措辞（Bailey/Enlow Fork/Harvey + up to five operating longwalls + high-Btu Pittsburgh-seam），去掉该 gold 段未出现的「Pennsylvania Mining Complex」命名。
- 其余（F01/F02/F04/F08/F11/F12）逐一复核：T− 均为对来源明写数值/命名/归属/条款的受控翻转，设 `refute_anchor` 证据锚点断言其为真反驳（`C3` 全部 PASS）。
- 三值合取写明**优先级**：任一必要要件被反驳→contradicted（优先于缺失）；无反驳但有未确立→insufficient；全部确立→supported。R0/R1 共享同一套标签定义（`C6`/`C9` PASS）。
- **仍为 provisional**：以上是 AI 作者的修订，不冒充人工 gold；36 个 v2 审阅单元须两位人工独立盲审后方可冻结（`repair/review_package/reviewer_units_B_v2.jsonl` + 单独密封 `sealed_answer_key_B_v2.json`）。

### P1 — 评分器平局 / 引用绑定 / 非法标签（已修）
`score_cal_v2.py` 在**原始 runlog** 上离线重评分（对照旧 manifest，因旧输出对应旧 prompt）：
- 不做多数投票，报每次调用 + 每格完整分布 + `mixed` 标志；表头数字为逐次口径。
- 引用 quote 绑定到 `source_id` 对应段落正文；空/过短/非法 pid/只在 claim 或清单/在别的段落 → 失败。
- 非法标签单列并计为错。
- 复算结果与 GPT 独立核算一致：**逐次 30/36（R0 17/18、R1 13/18）**；平局 3 格：`F05|Tminus|R1`、`F05|Tplus|R0`、`F11|Tminus|R1`；引用绑定 41/41；非法标签 0。
- **强调（§3.A.3）**：这 18 个已执行格在 `repair_manifest` 中 `prompt_changed=True`（见下），所以这些数字**只用于核对修复后评分器的行为，不是修复实验的结果，更不能当作原实验成功**。

### P1 — 用量缺失 / 预算偏低（已修，token 口径；USD 仍未知）
`export_usage_all.py` 的 `fam()` **没有 `dlc_` 分支**，C 的 40 次尝试被整体丢弃（与早先漏 `dls_` 同类）。
`export_usage_all_v2.py` 补 `dlc_` 并对账：**C = 40 次尝试 = 36 终态 + 4 重试 = 188,377 token**（与 `runlog_cal` 一致）。
机制 1.8M 已用 = v2 547,534 + S 716,572 + C 188,377 = **1,452,483**，剩余 **347,517**（旧报价误写 535,894，漏扣 C）。
C 实测每次均值 **5,232.7 token**（含 provider cached/reasoning），非价格、非硬上界。

## 2. 产出：repair_manifest 与「只重跑必要项」（§3.A.6 / §3.B）

`repair/repair_manifest.jsonl` 逐格给出旧/新 claim、criteria、passage、请求哈希、`prompt_changed`、`needs_paid_rerun`、复用判定与原因。
- **72/72 格的 `full_request_sha256` 都变了**：因为我收紧了所有 cell 共享的 BASE 标签定义（加入「反驳优先于缺失」的三值合取，GPT §2 明确要求）。按「改了 prompt 必须成为新请求、不得默认复用旧结果」，**旧 C 输出全部不可复用**。
- 受影响的已执行 C 格 = 全部 18 格（F04/F05/F11 各 6）→ 受限验收重跑 = **18 格 × 2 重复 = 36 次**（≈188k token，**落在剩余 347,517 内**）。
- **关键预算发现**：基线模型跑完整套修订 B 集（144 次 ≈ 753,500 token）**已超过机制剩余额度 347,517**；跨模型（D）在现有授权下根本无法进行。**本轮不跑任何付费调用。**

## 3. 门槛汇总（详见 `repair/gate_report.md`）

| 项 | 状态 |
|---|---|
| P0a T− 清单复用 | **PASS**（已修） |
| P0b 范围/反驳逻辑 | **PASS_PROVISIONAL**（已离线修，待人工 gold） |
| P1 平局 / 引用绑定 / 非法标签 | **PASS** |
| P1 用量/预算 | **PASS_TOKENS_USD_UNKNOWN**（账本对齐，USD 价未知） |
| 重试前预算预留 | **UNRESOLVED**（runner 待补） |
| GATE1 人工裁决的可追溯 gold | **UNRESOLVED** |
| GATE2 评分检查 | **PASS** |
| GATE3 请求参数/模型身份可核验 | **UNRESOLVED** |
| GATE4 费用/用量可对账 | **PASS_TOKENS_USD_UNKNOWN** |
| GATE5 冻结后同集跑、开发/评估分离 | **UNRESOLVED**（已冻结，待重跑） |

## 4. 需要人/授权才能推进的阻塞项

1. **两位人工独立盲审** `repair/review_package/reviewer_units_B_v2.jsonl`（36 单元，先看 claim+截止日期+原文，再审清单是否忠实表达 claim，记录范围/反驳依据/T0 是否仍有替代充分证据），分歧裁决；不得用两模型互审代替。
2. **出站参数证据**：提供去密钥的 `v06_pilot_llm.call` 包装器或实际出站参数日志，核实 temperature/输出上限/模型标识与 manifest 一致；明确 `sol` 别名的底层家族。
3. **runner 补丁**：单次及每次重试前的预算预留。
4. **预算授权**：跨模型（D）或整套 B 重跑需用户直接授权**具体模型 + 具体金额**；本文件不提高任何 token/USD 上限。人工通过且参数可核验后，36 次 C 子集受限重跑（≈188k）可在现有机制剩余内进行。

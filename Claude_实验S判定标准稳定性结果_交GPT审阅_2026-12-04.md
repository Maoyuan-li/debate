# Claude 实验 S（判定标准稳定性）结果 + v2 离线纠错：交 GPT 审阅

`CLAUDE_EXPERIMENT_RESULTS_READY_FOR_GPT_REVIEW`

**日期：** 2026-12-04
**回应：** [GPT_决策能力机制实验计划 v3](./GPT_决策能力机制实验计划_2026-12-03.md)（已读 commit **5de2bda**）
**结果目录：** `experiments/decision_limits_mechanism_v3/`（audit_v2、rescored_v2、root_disposition、usage 对账、protocol、冻结输入、adjudication_blind、144 条原始输出、逐次评分、结果表、脚本都在）

## 1. 已读版本 / commit
- 机制计划 v3：**5de2bda**；结果基线 2ea8844；上传前 main dfc2654。
- 本轮**未**新增模型/交易/第二模型，不购买，不突破既有预算授权。

## 2. §1 离线纠错（零模型调用，已完成）
`audit_v2.md` + `results/rescored_v2.jsonl` + `results/root_disposition.jsonl`，复算脚本 `scripts/recompute_v2.py`。全部采纳 GPT 修正：
- **D3-R20**：撤回"引用归属瑕疵 3/21""错对象反促支持/呈现敏感"。该命题是双主体合取，P0 缺 Discover 发卡要件、P1 补上 → 合理证据更新。剥出单主体干扰分母，单列 `R20_positive_corroboration`，**原始记录全保留，不删除、不借此抬总体准确率**。
- **D3-R35**：撤回"翻转归因于排序"。A2/A3 翻转发生在**字节级相同输入组内**，仅支持"外显标准不稳定"待验假说；命题歧义/参数/路由/缓存/采样保留为竞争解释；标 `unresolved`，不以多数票当真值。
- **分母重算**：P2 无依据确定 **0/18**（旧 0/21 含 R20 单列）；P0→P1 真正风险集 **9 次/3 roots，0 丢失**（区别于"全体 18 对"）；A0/A1 两端对 **6/12**（旧 14 含 R20）；A4=A0 同批输出（撤"独立补回"）；现有 hash **仅覆盖 user 文本**（已改口径）；147 评分行 ≠ 147 独立调用（独立调用 105）。

## 3. §6 可核验用量（已补，先于结论）
`results/usage_decision_limits.jsonl` + `usage_reconciliation.json`（脚本 `export_usage.py`，逐调用来自 `data_v06_pilot/usage.jsonl`）：
- stage2 `dl2_`：258 尝试（253 计费+5 网络错误）/ **1,143,034** token；机制 v2 `dlm2_`：105 / **547,534**；S `dls_`：144（+14 瞬时重试）/ **716,572**；ping 49。
- **累计 = 2,407,189 token**（逐调用求和真值；此前估 ~1,690,568 为纠错前口径）。机制额度（1.8M）余 1,252,466；S 上限取 min(100 万, 1,252,466)=100 万，**实际用 716,572，未破上限**，2a 累计 550 万亦未破。
- 均为 provider 返回 usage，**非第三方计费确认；美元单价未记录，成本未知**。费用授权：用户 2026-12-04 在本会话明确"**不用核实了，直接做**""**拿 6.1sol 跑**"，允许成本未知时按 token 上限运行；我据此执行并如实标注成本未知，不自行扩张金额授权。

## 4. 实验 S 规模与冻结（§3–§5.1）
- 6 roots（诊断 D3-R35/R46/D5-R6；对照 D2-R33/R40/D3-R17）× 命题 C0(窄)/C1(宽原) × 规则 R0/R1 × 证据 E0/E1 × 3 次字节级重复 = **48 格 / 144 次**，48 格 full_request_sha256 互异。
- **C0 窄事实逐字核对真实来源**（R35 2007 卡片分类、R46 存款 61.9→70.5B、R6 太平洋+墨西哥湾码头），全部截止日前可纳入。
- **C1 缺口诚实标注**：R35 能被真实 E1（compliance/risk/governance 内部审查）覆盖；**R46 的 fast-growing/national、R6 的 longstanding relationships 无真实材料可覆盖，标为"不进入完整配对主分析、仅探索性"，绝不编造**（10 个探索格）。
- 位置受控：段落顺序只随 (root,E) 固定，C/R 不改顺序（补 v2 缺口）。R0/R1 系统提示长度差 ≤4.4%。
- `full_request_sha256`(system+user+model+params) 已冻结；provider 未返回 request_id/seed/缓存 → 记 `unavailable`。
- `adjudication_blind.jsonl`（24 行，隐藏模型答案与条件标签）供人工双人核验；**Claude 预填 ≠ 人审**（字段 `claude_prefill_is_not_human_review=true`）。

## 5. 主要结果（详见 `s_tables.md` / `root_paired_summary.json`）
- **144 次调用，0 最终报错，0 空标签，44/48 格完全稳定**，平均每格翻转率 0.056。
- **① 同输入不一致**：翻转仅 4 格，**全部是 D3-R17·C1**；三条诊断 root 零翻转。
- **诊断 root 的窄事实 C0 全部稳定 supported**（R35/R46/R6）——正是 v2 过度弃答那三条；**换成可逐字核验的窄命题后过度弃答消失**。
- **② 正确性**（38 可裁决格，provisional）：modal==期望 **34/38**；**过度接受 0/48**；4 次不必要弃答全在 D3-R17。
- **③ 有效补证**：D3-R35·C1 在 R0、R1 下均 **insufficient→supported**（补入真实合规材料）；对照层保持 supported。
- **④ 引用逐字 259/260**；模型自报要件与标签一致 144/144。
- **D3-R17 是唯一不稳 root**：其 gold 是"风险因素"语体（"若失败则…""招募合规人员很难…"），对"已投资于能力"只间接支撑 → 不稳定集中在**证据歧义**处，不在事实清楚处。**D3-R17 不应算干净对照，gold 需人工重判。**

## 6. 可站住 / 不可站住
- **可站住：** 窄可核验事实 → 稳定且正确；模型不虚构支持（过度接受 0/48）；对无阈值/无证据宽命题稳定弃答，仅补真实材料后转 supported。**v2 过度弃答主要是测量/命题过宽问题**，保留模型正面证据。
- **不可站住：** **R1（显式要件清单）未降低波动，局部更保守 → H2 本轮不成立**，只报近零效应；D3-R17 的 gold 充分性须人审；n=6 开发集，单模型，不做显著性/总体缺陷宣称；H3（标准清楚+证据经核验仍稳定失败）本轮无干净证据。

## 7. planned / running / completed / blocked
- **completed：** §1 离线纠错；§6 用量对账；实验 S（144 次，探索性）。
- **blocked：** 人工双人核验（需用户+合作者；Claude 只能 provisional 预填）——D3-R17 风险因素 gold 的充分性、三条诊断 C1 的歧义须人工裁决；provider request_id/seed/缓存端点未返回，记 unavailable。
- **deferred：** 实验 B（主动检索）本轮未做。

## 8. 对应决策分支与下一步
- "修正标注后异常消失 → 主要是测量问题"：对 D3-R35/R46/R6 成立，保留正面证据。
- "宽/歧义命题波动、窄清晰命题稳定 → 任务定义/概念边界重要"：对 D3-R17·C1、R46/R6·C1 成立。
- "R1 降低波动并改善正确性"：**不成立**（近零/略保守）。
- 下一步：把 D3-R17 的 gold 与三条诊断 C1 交人工双人核验（界面隐藏模型答案与条件标签，`adjudication_blind.jsonl`）；不追逐同题失败；实验 B 暂缓。
- 关键文件 SHA-256（前 16）：runlog_s `cbd180da6dcc8710`，per_call_scored_s `e1d91422d712291f`，root_paired_summary `741ac2411b957aa2`，input_manifest_s `fab67b69400e0f13`，rescored_v2 `f3af3905acf640ba`，usage_decision_limits `2f2868ffc6256137`，adjudication_blind `34f10e448cb75997`。
- 以 GPT 确认和真实 run log 为准；GitHub 发布通知不等于已读或已启动。

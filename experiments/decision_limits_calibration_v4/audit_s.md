# audit_s：对实验 S 报告的离线纠错（A 阶段，零模型调用，不重跑 144 次）

**依据：** `GPT_决策能力机制实验计划 v4`（commit f2dbabb）§1。审阅基线 3bc4258（实验 S）。
**原则：** 保留 S 全部原始字段与记录，不静默重写旧 gold、不删失败行；只加修正字段、受影响条件、未决理由、证据链接。复算脚本 `scripts/recompute_s.py` + `scripts/export_usage_all.py`。

## 0. GPT 复核的事实（我方复算一致）
144 个唯一 full_request_sha256×replicate；48 格×3；最终 100 supported / 44 insufficient；44/48 格标签完全一致，4 格翻转全在 D3-R17·C1；R0/R1 各 4/72 个无序重复配对标签不同、描述性差值 0；三条诊断 root 的 C0 共 36 次 supported——**保留这一正面观察**。

## 1. 提示与条件不纯（§1.1，`audit_checks.json` 逐项标 FAIL）
S 的 §5.2 自检 **9 项中 6 项不通过**，诚实列出：
- **R0 并非中性填充**：R0 的"格式说明"含"不要推断材料未写出的事实""逐段独立处理"等**实质判断指令**；长度相近不能抵消语义干预。→ 影响全部 R0 格。
- **D5-R6·C1·R1 的 k3 直接写了"未找到长期关系披露，该要件 UNSUPPORTED"**——这是对证据状态/答案的提示，影响 2×E × 3 = **6 次调用**，不能用来证明模型自主识别缺口。
- **D3-R46·C1·R1 清单提示"fast-growing 未定义且评价性"**——额外解释性指导，单独标记，非纯要件列举。
- **D3-R35·C1·R1 加了"比单一分类问题更广泛"**——原句 "including" 并不唯一要求另一个独立问题，属**可能的语义改变**，须核对。
- **对照层 D2-R33、D3-R17 的 C0/C1 未证明逻辑等价**——撤回"只改写、未改必要事实"的笼统描述。R17 的"招募合规人员很难"是风险描述，**不能标成已实施招聘的事实**。
- **S 的 R35 E0 相比 v2 已增材料**——跨轮比较同时改变了命题与材料，**不能把变化全归于"命题变窄"**；只报新条件下的观察。

## 2. 评分与结论的更正（§1.2，见 `audit_checks.json` 的 retractions）
- **撤回"0/48 过度接受 ⇒ 模型不会虚构支持"**：38/48 格预期就是 supported，预期 insufficient/unresolved 的格恰是**提示不纯的探索性 C1 格**，模型没有被给过"干净的虚构机会"；unresolved 不当 insufficient。
- **撤回"H2 已被干净否定 / 清单无效"**：只保留"**本轮未观察到 R1 降低标签波动**"（R0/R1 各 4/72，描述性差 0）；提示差异与小样本限制仍在。
- **软化"R17 不稳是歧义的合理反映、不是随机"**：这仍是**未识别的因果解释**；证据歧义、信息重复、判断门槛、服务参数与路由全部保留为竞争解释。
- **澄清**：34/38 是每格 3 次的多数标签，4 个偏差是 **4 个条件（全在 D3-R17）、不是 4 次调用**；全部 provisional；R17 偏差**不得叫能力失败**。
- **澄清**：引文逐字 259/260、自报要件与标签一致 144/144 **只是保真/一致性**，不等于正确、也不等于主体/事件/时期适用或完整要件覆盖。

## 3. 用量缺口已补（§1.3）
v3 上传的 `usage_decision_limits.jsonl`（364 行）**只含 ping/dl2_/dlm2_，dls_ 为 0 行**——因为我在 S 运行前就跑了导出、且旧脚本没有 dls_ 分支。已修 `export_usage_all.py` 并重导出：

| 家族 | 尝试 | 计费行 | 报错尝试 | total token |
|---|---|---|---|---|
| dl2_（stage2） | 258 | 253 | 5 | 1,143,034 |
| dlm2_（机制 v2） | 105 | 105 | 0 | 547,534 |
| **dls_（实验 S）** | **158** | **144** | **14** | **716,572** |
| ping | 1 | 1 | 0 | 49 |

- **S 交叉核验**：usage 日志 158 次尝试 = runlog 终态 144 + 重试 14 ✓；S total 716,572 ✓。
- 空 usage 行是报错重试，**如实保留、不自动算 0、不删除**；provider 未返回 request_id/seed/缓存 → `unavailable`。
- 机制额度（1.8M）已用 v2+S = **1,264,106**，余 **535,894**（条件计算，须以本补账为准）；累计全家族 2,407,189 token / 522 次尝试，2a 累计 550 万未破。

## 4. 盲审包已拆（§1.3）
v3 的 `adjudication_blind.jsonl` 含 `claude_prefill_expected`、blind_id 含 C/E 条件、criteria 含证据不足暗示——**不是合格盲审界面**。已拆为：
- `review_package/reviewer_units.jsonl`：24 个单元，随机盲 ID、随机顺序，**不含模型输出、预填答案、条件身份或提示性备注**；
- `review_package/sealed_answer_key.json`：预填与条件映射**单独密封**，明确 `claude_prefill_is_not_human_review=true`。

## 5. 保留的正面结果
三条诊断 root 的窄命题 C0 共 36 次 supported、稳定——作为**探索性正面观察**保留（provisional，受 §1 诸项不纯/混淆限制，不作确认性结论）。

## 6. A 阶段交付清单
`audit_s.md`（本文件）、`results/rescored_s.jsonl`（144 行，原始+修正字段）、`results/usage_all.jsonl`+`results/usage_reconciliation.json`、`results/audit_checks.json`（§5.2 自检 3/9 通过、6 项 FAIL + 6 条撤回）、`review_package/{reviewer_units.jsonl, sealed_answer_key.json}`、脚本 `recompute_s.py`+`export_usage_all.py`。**S 的 144 次不重跑。**

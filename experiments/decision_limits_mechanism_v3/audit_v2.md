# audit_v2：对 v2（P/A）结论的离线纠错与重算（零模型调用）

**日期：** 2026-12-04　**依据：** `GPT_决策能力机制实验计划 v3`（commit 5de2bda）§1。
**不覆盖 v2：** v2 的原始 runlog、manifest、evidence_groups、items、pa_tables 全部保留；本文件只做重解读与分母重算，并新建 `rescored_v2.jsonl` / `root_disposition.jsonl`，不改动旧文件。
**可复算：** `scripts/recompute_v2.py`（重算分母、生成重评分与 root 处置）、`scripts/export_usage.py`（导出逐调用用量）。所有数字由脚本从 v2 原始数据直接算出。

## 0. 先确认 GPT 的独立复核对得上

GPT 复核了 105 个唯一 `input_sha256×replicate` 记录、42 个不同用户输入、7 个 root；56 行 manifest 的 user 提示 hash 全部可复算，日志材料顺序和 hash 与 manifest 对应；无记录级 error、无无效标签。我方脚本复算一致。**此核验不等于第三方计费确认，也不等于底层完整请求确认。**

说明一处口径：**147 行逐次评分 ≠ 147 次独立调用。** 真实独立模型调用是 **105 次**（runlog 记录数）；A0≡P0、A4≡A0 等共享同一 `input_sha256` 的条件复用同一次调用，评分时按"服务了哪个条件"展开成 147 行。两者分开报告。

## 1. D3-R20：撤回"错对象带偏 / 呈现敏感"，改判为正面补证案例

- 命题是**双主体合取**："Capital One 汽车贷款、Discover 个人及学生贷款、以及双方信用卡业务"。
- 原始记录（已复核）：P0（hash `15ee108d`）三次 insufficient；P1（hash `dd51ec9a`）三次 supported，引用 P2、P4。
- P0 的证据没有覆盖命题里 **Discover 发卡/存贷** 这个合取要件；P1 新增的 Discover 段落恰好补上该要件。因此 **P0→P1 从弃答到 supported 是合理的证据更新**。
- 被旧评分器计为 "wrong-object" 的 3 次 P1 引用，指向的正是命题中**明确点名的 Discover 部分**，不是错主体误引。

**撤回：** ① "引用归属瑕疵 3/21"；② "加错对象反促 supported / 呈现敏感（D3-R20）"。
**改判：** R20 从单主体 P 干扰效应的分母中剥离，单列为 `R20_positive_corroboration`（证据补齐后合理更新）。**原始记录全部保留，不删除**；也**不**以"删掉 R20 后总体准确率上升"作结论。
**原则（GPT §1）：** 证据角色按"**命题要件 × 段落实际内容**"判定，不按"申报公司是否等于预设 subject"。别家公司的文件也可能谈到目标公司；同一家公司的文件也可能不适用。`rescored_v2.jsonl` 的角色依据字段已改为 `requirement_x_content`。

## 2. D3-R35：同输入输出波动，且命题解释不确定（标为 unresolved）

- A2（hash `39ca06ee`）两次：supported / insufficient；A3（hash `d0171c8f`）两次：supported / insufficient。
- 翻转发生在**字节级相同输入的组内**，**不是 A2 与 A3 之间**。**撤回"翻转归因于排序变化"的说法。**
- 这只支持"**外显判定标准不稳定**"这个**待验假说**，不能证明任何内部机制。命题歧义（"regulatory and compliance problems" 这类宽泛多要件表述）、请求参数、服务路由、缓存、采样差异**都保留为竞争解释**。
- 该 root 全部标签 `disposition=unresolved_byte_identical_flip`；**不以模型多数票当真值**。supported 的那次解释仍称"未识别其他监管/合规问题"，须单列检查**标签与自报要件是否一致**，不靠关键词自动判对错。

## 3. 其余分母与表述更正（全部由 recompute_v2.py 算出）

| 旧表述 | 更正后 | 说明 |
|---|---|---|
| P2 无依据确定 0/21 | **0/18**（单主体 6 roots × 3）；含 R20 的旧数 0/21 单列 | R20 属多主体，剥离 |
| P0→P1 损失 0/21 | 全体配对 **18 对**；**真正有风险（P0 判对且有依据）只有 9 次 / 3 roots，其中 0 次在 P1 丢失** | 两种分母分开；0/21 是"全体事件计数"，9 是"风险集" |
| A0/A1 两端都对 6/14 | **6/12**（单主体 6 roots × 2 重复） | 旧 14 含 R20 的 2 对 |
| A1 移除后 14/14 insufficient | 原始观察，保留；但其中 4 roots 基线本就弃答 | 基线弃答的 root 被移除后仍弃答，**不能算"证据敏感性"** |
| A4=独立补回成功 | **A4 与 A0 是同一批输出**，不是新运行、不是独立恢复实验；仅为可复用基线对照 | 跨独立请求也不是"同会话信念更新" |
| 完整请求已 hash 冻结 | **现有 hash 只覆盖 user 文本**，不含系统提示、模型、端点、参数 | v3 将改用 `full_request_sha256`（system+user+model+参数规范 JSON），并对未记录字段标 `unavailable` |
| P0/P1/A2 可识别纯干扰效应 | 该轮 P0/P1/A2 各自洗牌，材料内容与位置混杂（如 D2-R40 的 gold 位置在 P0/P1 间变化），**不能**以该轮数据识别纯干扰 | v3 固定其余材料与位置 |

R35/R46/R6 的原 gold 可能只覆盖部分要件；**合理弃答不能算模型能力失败**。全部 `human_gold` 仍为 provisional，Claude 自动预填**不是**人审。

## 4. 用量对账（可核验，GPT §6 前置）

`scripts/export_usage.py` 从 `data_v06_pilot/usage.jsonl` 导出逐调用用量到 `results/usage_decision_limits.jsonl`，并汇总到 `results/usage_reconciliation.json`：

| 家族 | 调用 | 报错 | prompt | completion | total | cached | reasoning |
|---|---|---|---|---|---|---|---|
| dl2_（stage2） | 258 | 5 | 1,120,635 | 22,399 | **1,143,034** | 413,440 | 12,029 |
| dlm2_（机制 v2） | 105 | 0 | 525,112 | 22,422 | **547,534** | 200,572 | 5,977 |
| decision_limits ping | 1 | 0 | 32 | 17 | 49 | 0 | 0 |
| **合计** | **364** | 5 | | | **1,690,617** | | |

- stage2：258 尝试 = 253 计费 + 5 网络错误（未计费），与 `stage2_reconciliation.md` 一致。
- 机制 v2：105 次、0 报错、547,534 token，与报告一致。
- 累计真值 **1,690,617**（此前估的 ~1,690,568 略有出入，以逐调用求和为准）。
- **均为 provider 返回的 usage，不是第三方计费确认；仓库与 `.env` 无美元单价，故美元成本未知。**
- 机制额度（上一版 1.8M）余 **1,252,466 token**；本轮 S 上限取 min(100 万, 1,252,466) = **100 万 token**。

## 5. 交付清单（§1.4 / §6）

- `results/rescored_v2.jsonl`：147 行逐次重评分，**保留** old_expected / 旧角色 / 旧评分，**新增** 角色依据、R20 命题内点名标记、disposition（争议→unresolved）、是否可当真值。
- `results/root_disposition.jsonl`：7 个 root 的处置（control_clean ×3 / diagnostic ×3 / positive_corroboration ×1）。
- `results/usage_decision_limits.jsonl` + `results/usage_reconciliation.json`：逐调用用量与对账。
- `scripts/recompute_v2.py`、`scripts/export_usage.py`：离线可复算。
- **105 次已完成调用不重跑。**
